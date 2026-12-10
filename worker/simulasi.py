"""Untuk demo: masukkan laporan contoh yang berbeda supaya Pantau Perubahan dan notifikasi terpicu.

Jalankan: python -m worker.simulasi
Hanya boleh dipakai saat MODE_SIMULASI=true.
"""

from app.config import get_settings
from app.db import SessionLocal, init_db
from app.magma import contoh_data
from app.perubahan.deteksi import simpan_laporan


def main() -> None:
    if not get_settings().mode_simulasi:
        raise SystemExit("Nyalakan MODE_SIMULASI=true dulu. Simulasi tidak boleh tercampur dengan data asli.")
    init_db()
    with SessionLocal() as db:
        simpan_laporan(db, contoh_data.laporan())
        hasil = simpan_laporan(
            db, contoh_data.laporan(rekomendasi=contoh_data.REKOMENDASI_B, noticenumber="202612101200")
        )
    print(f"Perubahan tercatat: {[p.jenis for p in hasil]}")


if __name__ == "__main__":
    main()
