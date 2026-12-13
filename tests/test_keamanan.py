"""Uji keamanan aplikasi sendiri: akses tanpa login, SQL injection, XSS, kewenangan petugas, header, galat."""

import re
from datetime import datetime, timezone

import pytest
from fastapi.routing import APIRoute
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.aktivasi import jalankan_aktivasi
from app.config import Settings
from app.db import Base
from app.keamanan import admin_wajib
from app.magma.client import PESAN_GALAT_PUBLIK, MagmaError
from app.models import Desa, Petugas, Tugas
from app.seed import seed
from app.sms import tangani_sms

T0 = datetime(2026, 12, 11, 12, 0, tzinfo=timezone.utc)
SERANGAN_SQL = "' OR '1'='1' --"
SKRIP = "<script>alert('pulih')</script>"


def _tamu():
    from app.main import app

    return TestClient(app)


def _semua_rute() -> list[APIRoute]:
    from app.web import admin, admin_aktivasi, admin_pulih, admin_setup, publik, pusat_kendali, sms_masuk

    modul = (admin, admin_aktivasi, admin_pulih, admin_setup, publik, pusat_kendali, sms_masuk)
    return [r for m in modul for r in m.router.routes if isinstance(r, APIRoute)]


def _pakai_admin_wajib(route: APIRoute) -> bool:
    antre = list(route.dependant.dependencies)
    while antre:
        d = antre.pop()
        if d.call is admin_wajib:
            return True
        antre.extend(d.dependencies)
    return False


def _csrf(html: str) -> str:
    return re.search(r'name="csrf" value="([^"]+)"', html).group(1)


def test_setiap_rute_admin_memeriksa_login_di_backend():
    terbuka = {"/admin/login", "/admin/logout"}
    rute = [r for r in _semua_rute() if r.path.startswith("/admin")]
    assert len(rute) > 20
    for r in rute:
        if r.path not in terbuka:
            assert _pakai_admin_wajib(r), f"{r.path} tidak memeriksa login"


def test_tamu_tidak_bisa_membuka_atau_mengubah_data_admin(client):
    diuji = 0
    with _tamu() as tamu:
        for r in _semua_rute():
            if not _pakai_admin_wajib(r):
                continue
            diuji += 1
            url = re.sub(r"\{slug\}", "desa-contoh", r.path)
            url = re.sub(r"\{[^}]+\}", "1", url)
            for metode in r.methods & {"GET", "POST"}:
                resp = tamu.request(metode, url, follow_redirects=False)
                assert resp.status_code == 303 and resp.headers["location"] == "/admin/login", (metode, url)
    assert diuji > 20


def test_login_menolak_sql_injection(client):
    with _tamu() as tamu:
        csrf = _csrf(tamu.get("/admin/login").text)
        r = tamu.post(
            "/admin/login",
            data={"email": SERANGAN_SQL, "password": SERANGAN_SQL, "csrf": csrf},
            follow_redirects=False,
        )
        assert r.status_code == 400 and "Email atau kata sandi salah" in r.text
        assert tamu.get("/admin/desa/desa-contoh", follow_redirects=False).status_code == 303


def test_login_dibatasi_setelah_lima_kali_gagal(client):
    with _tamu() as tamu:
        data = {"email": "penebak@contoh.id", "password": "salah-terus"}
        for _ in range(5):
            data["csrf"] = _csrf(tamu.get("/admin/login").text)
            tamu.post("/admin/login", data=data)
        data["csrf"] = _csrf(tamu.get("/admin/login").text)
        assert "Terlalu banyak percobaan" in tamu.post("/admin/login", data=data).text


def test_pengumuman_berisi_skrip_tampil_sebagai_teks(client):
    from tests.test_web_dan_sms import _login

    csrf = _login(client)
    r = client.post(
        "/admin/desa/desa-contoh/pengumuman",
        data={
            "csrf": csrf,
            "kategori": "umum",
            "isi": f"Uji keamanan {SKRIP}",
            "sumber": "Uji otomatis",
            "petugas": "Tim uji",
            "simulasi": "1",
        },
        follow_redirects=False,
    )
    assert r.status_code == 303
    halaman = client.get("/admin/desa/desa-contoh/pengumuman").text
    assert SKRIP not in halaman
    assert "&lt;script&gt;" in halaman


def test_respons_memuat_header_keamanan(client):
    h = client.get("/d/desa-contoh").headers
    assert h["x-content-type-options"] == "nosniff"
    assert h["x-frame-options"] == "DENY"
    assert "referrer-policy" in h


def test_webhook_sms_tanpa_token_ditolak(client):
    assert client.post("/sms/masuk", json={"from": "+6281200000000", "text": "INFO"}).status_code == 401


def test_cookie_sesi_httponly_dan_samesite(client):
    with _tamu() as tamu:
        r = tamu.get("/admin/login")
        cookie = r.headers["set-cookie"].lower()
        assert "httponly" in cookie and "samesite=lax" in cookie


@pytest.fixture
def s():
    return Settings(magma_mode="contoh", absen_menit=15, tugas_menit=30, sms_per_menit=30, stale_seconds=10**9)


@pytest.fixture
def db_baru(s):
    eng = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(eng)
    with sessionmaker(bind=eng, expire_on_commit=False)() as d:
        seed(d, s)
        yield d


def test_petugas_tidak_bisa_mengubah_tugas_milik_petugas_lain(db_baru, s):
    jalankan_aktivasi(
        db_baru,
        s,
        db_baru.scalar(select(Desa)),
        level=3,
        label="Level III (Siaga)",
        level_sebelum=2,
        nama_gunung="Semeru",
        berlaku=None,
        simulasi=True,
        oleh="admin@contoh.id",
        now=T0,
    )
    milik_rt01 = db_baru.scalar(select(Tugas).join(Petugas).where(Petugas.jabatan == "Ketua RT01"))
    rt04 = db_baru.scalar(select(Petugas).where(Petugas.jabatan == "Ketua RT04"))
    balasan = tangani_sms(db_baru, s, None, rt04.nomor, f"1 T{milik_rt01.id}", T0)
    assert "tidak ditemukan" in balasan
    assert milik_rt01.status == "terkirim"


def test_galat_magma_tidak_bocor_ke_halaman_publik(db_baru):
    from app.pasca import buat_ringkasan

    class KlienGagal:
        def status_gunung(self, kode):
            raise MagmaError("Login MAGMA gagal (401). Pesan server: detail-internal")

        def __getattr__(self, nama):
            return lambda *a, **k: []

    r = buat_ringkasan(db_baru, KlienGagal(), db_baru.scalar(select(Desa)))
    assert r.galat == PESAN_GALAT_PUBLIK
    assert "detail-internal" not in (r.galat or "")
