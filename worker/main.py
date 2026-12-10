"""Worker: cek MAGMA berkala, simpan snapshot, kabari pelanggan SMS kalau ada perubahan.

Jalankan: python -m worker.main
"""

import logging

from apscheduler.schedulers.blocking import BlockingScheduler
from sqlalchemy import select

from app.atribusi import DISCLAIMER, NAMA_LEVEL, SUMBER
from app.config import Settings, get_settings
from app.db import Pelanggan, SessionLocal, TokenStoreDB, init_db, snapshot_terakhir
from app.magma import contoh_data
from app.magma.client import LoginDitahan, MagmaClient
from app.perubahan.deteksi import simpan_laporan
from app.sms.gateway import kirim_sms
from app.sms.perintah import pecah_sms

log = logging.getLogger("pulih.worker")


def ambil_laporan(settings: Settings, klien: MagmaClient | None) -> dict:
    if settings.mode_simulasi or klien is None:
        return contoh_data.laporan()
    return klien.laporan_terakhir(settings.gunung_kode)


def kabari_pelanggan(settings: Settings, jenis_perubahan: list[str]) -> None:
    with SessionLocal() as db:
        snap = snapshot_terakhir(db, settings.gunung_kode)
        nomor = db.scalars(select(Pelanggan.nomor).where(Pelanggan.aktif, Pelanggan.kode == settings.gunung_kode)).all()
    if snap is None or not nomor:
        return
    judul = "STATUS BERUBAH" if "status" in jenis_perubahan else "REKOMENDASI BERUBAH"
    teks = (
        f"{judul}. G. {snap.nama.upper()}: {NAMA_LEVEL[snap.status].upper()}. "
        f"Rekomendasi PVMBG: {snap.rekomendasi} {SUMBER}, laporan {snap.tanggal_laporan}. {DISCLAIMER}"
    )
    if settings.mode_simulasi:
        log.info("Mode simulasi: SMS ke %d pelanggan tidak dikirim", len(nomor))
        return
    kirim_sms(settings, list(nomor), pecah_sms(teks))


def tugas_cek_status(settings: Settings, klien: MagmaClient | None) -> None:
    try:
        laporan = ambil_laporan(settings, klien)
    except LoginDitahan as e:
        log.warning("%s", e)
        return
    except Exception:
        # Gagal ambil data: halaman tetap menampilkan data terakhir beserta jamnya
        log.exception("Gagal mengambil data MAGMA")
        return

    with SessionLocal() as db:
        perubahan = simpan_laporan(db, laporan)
    if perubahan:
        jenis = [p.jenis for p in perubahan]
        log.info("Perubahan terdeteksi: %s", jenis)
        kabari_pelanggan(settings, jenis)


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    settings = get_settings()
    init_db()

    klien = None
    if not settings.mode_simulasi:
        if not settings.magma_app_id or not settings.magma_secret_key:
            raise SystemExit("MAGMA_APP_ID dan MAGMA_SECRET_KEY belum diisi di .env (atau nyalakan MODE_SIMULASI)")
        klien = MagmaClient(settings.magma_app_id, settings.magma_secret_key, settings.magma_base_url, TokenStoreDB())

    # Aturan lomba: polling tidak boleh lebih cepat dari 3 detik
    interval = max(settings.interval_status_detik, 3)
    jadwal = BlockingScheduler(timezone="UTC")
    jadwal.add_job(tugas_cek_status, "interval", seconds=interval, args=[settings, klien], max_instances=1)
    tugas_cek_status(settings, klien)
    log.info("Worker jalan, cek status tiap %d detik", interval)
    jadwal.start()


if __name__ == "__main__":
    main()
