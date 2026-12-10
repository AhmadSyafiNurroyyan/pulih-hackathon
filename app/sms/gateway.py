"""Kirim SMS lewat SMS Gateway for Android (capcom6, Apache-2.0).

Dokumentasi: https://docs.sms-gate.app
Mode cloud memakai https://api.sms-gate.app/3rdparty/v1. Server relay-nya juga open source,
jadi bisa di-host sendiri kalau diminta panitia (cukup ganti SMS_GATEWAY_URL).
"""

import hashlib
import hmac
import time

import httpx

from app.config import Settings


def kirim_sms(settings: Settings, nomor: list[str], bagian: list[str], http: httpx.Client | None = None) -> None:
    if not nomor or not bagian:
        return
    klien = http or httpx.Client(timeout=15)
    for teks in bagian:
        resp = klien.post(
            f"{settings.sms_gateway_url.rstrip('/')}/message",
            auth=(settings.sms_gateway_user, settings.sms_gateway_password),
            json={"textMessage": {"text": teks}, "phoneNumbers": nomor},
        )
        resp.raise_for_status()


def tanda_tangan_valid(body: bytes, timestamp: str, signature: str, kunci: str, toleransi_detik: int = 300) -> bool:
    """Webhook ditandatangani HMAC-SHA256 atas body mentah + X-Timestamp."""
    if not kunci or not timestamp or not signature:
        return False
    try:
        if abs(time.time() - int(timestamp)) > toleransi_detik:
            return False
    except ValueError:
        return False
    hitung = hmac.new(kunci.encode(), body + timestamp.encode(), hashlib.sha256).hexdigest()
    return hmac.compare_digest(hitung, signature)
