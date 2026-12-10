from fastapi.testclient import TestClient

from app.lokasi.jarak import jarak_km
from app.magma import contoh_data
from app.main import app
from app.perubahan.deteksi import simpan_laporan


def test_halaman_posko_menampilkan_atribusi(db):
    simpan_laporan(db, contoh_data.laporan())
    with TestClient(app) as klien:
        resp = klien.get("/posko")
    assert resp.status_code == 200
    assert "MAGMA Indonesia, PVMBG" in resp.text
    assert "bukan kanal peringatan resmi" in resp.text
    assert "SIMULASI" in resp.text


def test_halaman_tidak_pernah_menyebut_aman(db):
    simpan_laporan(db, contoh_data.laporan())
    with TestClient(app) as klien:
        teks = klien.get("/posko").text.lower()
    assert "sudah aman" not in teks
    assert "boleh pulang" not in teks


def test_service_worker_dilayani_dari_akar():
    with TestClient(app) as klien:
        resp = klien.get("/sw.js")
    assert resp.status_code == 200
    assert "javascript" in resp.headers["content-type"]


def test_webhook_menolak_tanpa_tanda_tangan():
    with TestClient(app) as klien:
        resp = klien.post("/sms/webhook", json={"event": "sms:received"})
    assert resp.status_code == 401


def test_jarak_puncak_semeru_ke_titik_contoh():
    # Titik sekitar 3,8 km dari puncak, hanya untuk memastikan rumus benar
    assert 3.5 < jarak_km(-8.108, 112.92, -8.140, 112.932) < 4.0
