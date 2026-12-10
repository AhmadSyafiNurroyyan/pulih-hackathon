from datetime import datetime
from zoneinfo import ZoneInfo

from app.db import pastikan_utc

WIB = ZoneInfo("Asia/Jakarta")
BULAN = ["Jan", "Feb", "Mar", "Apr", "Mei", "Jun", "Jul", "Agu", "Sep", "Okt", "Nov", "Des"]


def jam_wib(waktu: datetime) -> str:
    """Contoh: '10 Des, 14.20 WIB'."""
    lokal = pastikan_utc(waktu).astimezone(WIB)
    return f"{lokal.day} {BULAN[lokal.month - 1]}, {lokal:%H.%M} WIB"
