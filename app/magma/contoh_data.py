"""Data contoh untuk mode simulasi dan test. Bentuknya mengikuti respons /v2/volcano/var/{kode}.

Teks rekomendasi ini contoh, bukan data resmi. Halaman selalu menampilkan banner SIMULASI saat dipakai.
"""

REKOMENDASI_A = (
    "1. Tidak melakukan aktivitas apapun di sektor tenggara di sepanjang Besuk Kobokan, "
    "sejauh 13 km dari puncak (pusat erupsi).\n"
    "2. Tidak beraktivitas dalam radius 5 Km dari kawah/puncak Gunung Api Semeru karena rawan "
    "terhadap bahaya lontaran batu (pijar)."
)

REKOMENDASI_B = (
    "1. Tidak melakukan aktivitas apapun di sektor tenggara di sepanjang Besuk Kobokan, "
    "sejauh 8 km dari puncak (pusat erupsi).\n"
    "2. Tidak beraktivitas dalam radius 3 Km dari kawah/puncak Gunung Api Semeru karena rawan "
    "terhadap bahaya lontaran batu (pijar).\n"
    "3. Mewaspadai potensi lahar di sepanjang aliran sungai yang berhulu di puncak."
)


def laporan(status: int = 3, rekomendasi: str = REKOMENDASI_A, noticenumber: str = "202612100600") -> dict:
    return {
        "gunung_api": {
            "code": "SMR",
            "nama": "Semeru",
            "status": status,
            "koordinat": {"latitude": -8.108, "longitude": 112.92},
        },
        "laporan_terakhir": {
            "noticenumber": noticenumber,
            "tanggal": "2026-12-10",
            "rekomendasi": rekomendasi,
        },
    }
