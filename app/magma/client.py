"""Klien API MAGMA v2.

Aturan yang dijaga di sini:
- login paling banyak 1x per jam, token disimpan dan dipakai ulang sampai kedaluwarsa;
- secret key hanya dibaca dari environment dan tidak pernah dicatat di log;
- semua panggilan dilakukan dari server, bukan dari browser.
"""

from datetime import datetime, timedelta, timezone
from typing import Protocol

import httpx

JEDA_LOGIN = timedelta(hours=1)


class LoginDitahan(Exception):
    """Login sudah dicoba kurang dari satu jam yang lalu."""


class TokenStore(Protocol):
    def baca(self) -> tuple[str, str, datetime | None]: ...

    def simpan(self, token: str, expired_at: str, login_terakhir: datetime | None) -> None: ...


def token_kedaluwarsa(expired_at: str, sekarang: datetime | None = None) -> bool:
    # Token berlaku sampai akhir hari expired_at, yaitu 00:00 UTC hari berikutnya
    if not expired_at:
        return True
    try:
        tanggal = datetime.strptime(expired_at[:10], "%Y-%m-%d").replace(tzinfo=timezone.utc)
    except ValueError:
        return True
    sekarang = sekarang or datetime.now(timezone.utc)
    return sekarang >= tanggal + timedelta(days=1)


class MagmaClient:
    def __init__(
        self,
        app_id: str,
        secret_key: str,
        base_url: str,
        store: TokenStore,
        http: httpx.Client | None = None,
    ):
        self._app_id = app_id
        self._secret_key = secret_key
        self._base_url = base_url.rstrip("/")
        self._store = store
        self._http = http or httpx.Client(timeout=15)

    def _login(self) -> str:
        _, _, terakhir = self._store.baca()
        now = datetime.now(timezone.utc)
        if terakhir and now - terakhir < JEDA_LOGIN:
            raise LoginDitahan("Login MAGMA baru boleh dicoba lagi satu jam setelah percobaan terakhir")

        # Percobaan dicatat sebelum request, supaya login gagal pun tidak diulang terus
        self._store.simpan("", "", now)
        resp = self._http.post(
            f"{self._base_url}/login/stakeholder",
            params={"app_id": self._app_id, "secret_key": self._secret_key},
        )
        resp.raise_for_status()
        data = resp.json()
        self._store.simpan(data["token"], data.get("expired_at", ""), now)
        return data["token"]

    def _token(self) -> str:
        token, expired_at, _ = self._store.baca()
        if token and not token_kedaluwarsa(expired_at):
            return token
        return self._login()

    def get(self, path: str, **params) -> dict | list:
        url = f"{self._base_url}/v2/{path.lstrip('/')}"
        resp = self._http.get(url, params=params, headers={"Authorization": f"Bearer {self._token()}"})
        if resp.status_code == 401:
            # Token dicabut: kosongkan, lalu login ulang sekali (tetap tunduk pada batas 1x/jam)
            _, _, terakhir = self._store.baca()
            self._store.simpan("", "", terakhir)
            resp = self._http.get(url, params=params, headers={"Authorization": f"Bearer {self._login()}"})
        resp.raise_for_status()
        return resp.json()

    def laporan_terakhir(self, kode: str) -> dict:
        """Laporan VAR terbaru satu gunung, berisi status dan teks rekomendasi resmi."""
        data = self.get(f"volcano/var/{kode}")
        return data["data"][0]
