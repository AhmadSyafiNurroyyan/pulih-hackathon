from app.magma import contoh_data
from app.perubahan.deteksi import diff_kata, simpan_laporan


def test_laporan_pertama_tanpa_perubahan(db):
    assert simpan_laporan(db, contoh_data.laporan()) == []


def test_laporan_sama_tidak_dicatat(db):
    simpan_laporan(db, contoh_data.laporan())
    assert simpan_laporan(db, contoh_data.laporan()) == []


def test_status_dan_rekomendasi_berubah(db):
    simpan_laporan(db, contoh_data.laporan(status=3))
    hasil = simpan_laporan(
        db, contoh_data.laporan(status=2, rekomendasi=contoh_data.REKOMENDASI_B, noticenumber="202612101200")
    )
    assert sorted(p.jenis for p in hasil) == ["rekomendasi", "status"]


def test_diff_menyorot_angka_yang_berubah():
    diff = diff_kata("sejauh 13 km dari puncak", "sejauh 8 km dari puncak")
    assert ("hapus", "13") in diff
    assert ("tambah", "8") in diff
