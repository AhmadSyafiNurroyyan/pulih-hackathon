import hashlib
import hmac
import time

from app.config import get_settings
from app.db import Pelanggan
from app.magma import contoh_data
from app.perubahan.deteksi import simpan_laporan
from app.sms.gateway import tanda_tangan_valid
from app.sms.perintah import PANJANG_BAGIAN, pecah_sms, proses_sms


def test_pecah_sms_bernomor_dan_tidak_melebihi_batas():
    bagian = pecah_sms("kata " * 120)
    assert len(bagian) > 1
    assert bagian[0].startswith(f"PULIH 1/{len(bagian)} | ")
    assert all(len(b) <= PANJANG_BAGIAN for b in bagian)


def test_pecah_sms_tidak_menghilangkan_kata():
    teks = contoh_data.REKOMENDASI_B
    gabungan = " ".join(b.split(" | ", 1)[1] for b in pecah_sms(teks))
    assert gabungan.split() == teks.split()


def test_info_berisi_rekomendasi_utuh_dan_atribusi(db):
    simpan_laporan(db, contoh_data.laporan())
    balasan = " ".join(b.split(" | ", 1)[1] for b in proses_sms(db, "+628123", "info smr", get_settings()))
    assert "LEVEL III (SIAGA)" in balasan
    assert " ".join(contoh_data.REKOMENDASI_A.split()) in balasan
    assert "MAGMA Indonesia, PVMBG" in balasan
    assert "bukan kanal peringatan resmi" in balasan


def test_daftar_lalu_berhenti(db):
    proses_sms(db, "+628123", "DAFTAR SMR", get_settings())
    assert db.query(Pelanggan).one().aktif
    proses_sms(db, "+628123", "BERHENTI", get_settings())
    assert not db.query(Pelanggan).one().aktif


def test_perintah_tidak_dikenal_dibalas_bantuan(db):
    balasan = proses_sms(db, "+628123", "halo", get_settings())
    assert "INFO SMR" in balasan[0]


def test_tanda_tangan_webhook():
    body = b'{"event":"sms:received"}'
    ts = str(int(time.time()))
    sig = hmac.new(b"kunci", body + ts.encode(), hashlib.sha256).hexdigest()
    assert tanda_tangan_valid(body, ts, sig, "kunci")
    assert not tanda_tangan_valid(body, ts, sig, "kunci-lain")
    assert not tanda_tangan_valid(body, str(int(time.time()) - 3600), sig, "kunci")
