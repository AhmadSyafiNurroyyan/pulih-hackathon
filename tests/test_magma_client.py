from datetime import datetime, timedelta, timezone

import httpx
import pytest

from app.magma.client import LoginDitahan, MagmaClient, token_kedaluwarsa


class StoreMemori:
    def __init__(self, token="", expired_at="", login_terakhir=None):
        self.data = (token, expired_at, login_terakhir)

    def baca(self):
        return self.data

    def simpan(self, token, expired_at, login_terakhir):
        self.data = (token, expired_at, login_terakhir)


def klien_dengan(handler, store):
    http = httpx.Client(transport=httpx.MockTransport(handler))
    return MagmaClient("app", "rahasia", "https://contoh.test/data/api", store, http=http)


def test_token_berlaku_sampai_akhir_hari():
    jam_7_wib_hari_itu = datetime(2026, 12, 10, 0, 0, tzinfo=timezone.utc) - timedelta(minutes=1)
    assert not token_kedaluwarsa("2026-12-09 00:00:00", jam_7_wib_hari_itu)
    assert token_kedaluwarsa("2026-12-09 00:00:00", datetime(2026, 12, 10, 0, 1, tzinfo=timezone.utc))
    assert token_kedaluwarsa("")


def test_login_sekali_lalu_token_dipakai_ulang():
    jumlah_login = 0

    def handler(req: httpx.Request):
        nonlocal jumlah_login
        if req.url.path.endswith("/login/stakeholder"):
            jumlah_login += 1
            return httpx.Response(200, json={"token": "abc", "type": "Bearer", "expired_at": "2099-01-01 00:00:00"})
        assert req.headers["Authorization"] == "Bearer abc"
        return httpx.Response(200, json={"data": [{"ok": 1}]})

    klien = klien_dengan(handler, StoreMemori())
    klien.laporan_terakhir("SMR")
    klien.laporan_terakhir("SMR")
    assert jumlah_login == 1


def test_login_ditahan_kalau_belum_satu_jam():
    store = StoreMemori(login_terakhir=datetime.now(timezone.utc) - timedelta(minutes=10))
    klien = klien_dengan(lambda req: httpx.Response(500), store)
    with pytest.raises(LoginDitahan):
        klien.laporan_terakhir("SMR")
