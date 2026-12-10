"""Logika bot SMS: baca perintah warga, susun balasan.

Perintah: INFO <KODE>, POSKO, DAFTAR <KODE>, BERHENTI.
Teks rekomendasi resmi tidak pernah diringkas. Kalau panjang, dipecah jadi beberapa SMS bernomor.
"""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.atribusi import DISCLAIMER, NAMA_LEVEL, SUMBER
from app.config import Settings
from app.db import Pelanggan, Pengumuman, Snapshot, sekarang, snapshot_terakhir
from app.waktu import jam_wib

# Satu SMS gabungan (concatenated) memuat 153 karakter GSM-7
PANJANG_BAGIAN = 153


def pecah_sms(teks: str, panjang: int = PANJANG_BAGIAN) -> list[str]:
    """Pecah teks per kata menjadi beberapa SMS berlabel 'PULIH 1/3 | ...'."""
    kata = teks.split()
    jumlah = 1
    while True:
        prefix_maks = len(f"PULIH {jumlah}/{jumlah} | ")
        bagian: list[str] = []
        sekarang_ = ""
        for k in kata:
            calon = f"{sekarang_} {k}".strip()
            if len(calon) + prefix_maks > panjang and sekarang_:
                bagian.append(sekarang_)
                sekarang_ = k
            else:
                sekarang_ = calon
        if sekarang_:
            bagian.append(sekarang_)
        if len(bagian) <= jumlah:
            break
        jumlah = len(bagian)
    total = len(bagian)
    return [f"PULIH {i}/{total} | {isi}" for i, isi in enumerate(bagian, start=1)]


def teks_status(snap: Snapshot) -> str:
    return (
        f"G. {snap.nama.upper()}: {NAMA_LEVEL[snap.status].upper()}. "
        f"Rekomendasi PVMBG: {snap.rekomendasi} "
        f"{SUMBER}, laporan {snap.tanggal_laporan}, diterima PULIH {jam_wib(snap.diterima_pada)}. "
        f"{DISCLAIMER}"
    )


BANTUAN = (
    "Perintah PULIH: INFO SMR (status gunung), POSKO (pengumuman posko), "
    "DAFTAR SMR (kabar otomatis saat berubah), BERHENTI (stop kabar otomatis)."
)


def proses_sms(db: Session, nomor: str, teks: str, settings: Settings) -> list[str]:
    kata = teks.strip().upper().split()
    if not kata:
        return pecah_sms(BANTUAN)

    perintah = kata[0]
    kode = kata[1] if len(kata) > 1 else settings.gunung_kode

    if perintah == "INFO":
        snap = snapshot_terakhir(db, kode)
        if snap is None:
            return pecah_sms(f"Belum ada data untuk kode {kode}. {BANTUAN}")
        return pecah_sms(teks_status(snap))

    if perintah == "POSKO":
        daftar = db.scalars(select(Pengumuman).order_by(Pengumuman.id.desc()).limit(3)).all()
        aktif = [p for p in daftar if p.berlaku_sampai is None or p.berlaku_sampai > sekarang()]
        if not aktif:
            return pecah_sms(f"{settings.nama_posko}: belum ada pengumuman posko. Ikuti arahan petugas.")
        isi = " ".join(f"[{p.kategori}] {p.judul}: {p.isi} (Sumber: {p.sumber})" for p in aktif)
        return pecah_sms(f"{settings.nama_posko}: {isi}")

    if perintah == "DAFTAR":
        pelanggan = db.scalars(select(Pelanggan).where(Pelanggan.nomor == nomor)).first()
        if pelanggan is None:
            pelanggan = Pelanggan(nomor=nomor, kode=kode)
            db.add(pelanggan)
        pelanggan.kode = kode
        pelanggan.aktif = True
        db.commit()
        return pecah_sms(
            f"Terdaftar. PULIH akan mengirim SMS saat status atau rekomendasi G. {kode} berubah. "
            "Balas BERHENTI untuk berhenti."
        )

    if perintah == "BERHENTI":
        pelanggan = db.scalars(select(Pelanggan).where(Pelanggan.nomor == nomor)).first()
        if pelanggan is not None:
            pelanggan.aktif = False
            db.commit()
        return pecah_sms("Anda tidak akan menerima kabar otomatis lagi. Kirim DAFTAR SMR untuk daftar lagi.")

    return pecah_sms(BANTUAN)
