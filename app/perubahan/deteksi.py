"""Bandingkan laporan baru dengan snapshot terakhir, lalu catat perubahannya.

PULIH hanya mencatat bahwa teks resmi berubah. Tidak ada tafsiran atau prediksi.
"""

from difflib import SequenceMatcher

from sqlalchemy.orm import Session

from app.db import Perubahan, Snapshot, sekarang, snapshot_terakhir


def potong_kata(teks: str) -> list[str]:
    # Pisah per kata tapi pertahankan baris baru, supaya nomor poin rekomendasi tetap rapi
    return teks.replace("\n", " \n ").split(" ")


def diff_kata(sebelum: str, sesudah: str) -> list[tuple[str, str]]:
    """Hasil: daftar (jenis, teks) dengan jenis 'sama', 'tambah', atau 'hapus'."""
    a, b = potong_kata(sebelum), potong_kata(sesudah)
    hasil: list[tuple[str, str]] = []
    for op, i1, i2, j1, j2 in SequenceMatcher(a=a, b=b, autojunk=False).get_opcodes():
        if op == "equal":
            hasil.append(("sama", " ".join(a[i1:i2])))
        if op in ("delete", "replace"):
            hasil.append(("hapus", " ".join(a[i1:i2])))
        if op in ("insert", "replace"):
            hasil.append(("tambah", " ".join(b[j1:j2])))
    return hasil


def simpan_laporan(db: Session, laporan: dict) -> list[Perubahan]:
    """Simpan laporan sebagai snapshot baru. Kembalikan daftar perubahan (kosong kalau sama)."""
    gunung = laporan["gunung_api"]
    isi = laporan["laporan_terakhir"]
    lama = snapshot_terakhir(db, gunung["code"])

    if (
        lama is not None
        and lama.noticenumber == isi["noticenumber"]
        and lama.status == int(gunung["status"])
        and lama.rekomendasi == isi["rekomendasi"]
    ):
        # Laporan sama: cukup perbarui jam terima, tidak perlu baris baru
        lama.diterima_pada = sekarang()
        db.commit()
        return []

    baru = Snapshot(
        kode=gunung["code"],
        nama=gunung["nama"],
        status=int(gunung["status"]),
        noticenumber=isi["noticenumber"],
        tanggal_laporan=isi["tanggal"],
        rekomendasi=isi["rekomendasi"],
    )
    db.add(baru)

    perubahan: list[Perubahan] = []
    if lama is not None:
        if lama.status != baru.status:
            perubahan.append(
                Perubahan(kode=baru.kode, jenis="status", sebelum=str(lama.status), sesudah=str(baru.status))
            )
        if lama.rekomendasi.strip() != baru.rekomendasi.strip():
            perubahan.append(
                Perubahan(kode=baru.kode, jenis="rekomendasi", sebelum=lama.rekomendasi, sesudah=baru.rekomendasi)
            )
    db.add_all(perubahan)
    db.commit()
    return perubahan
