"""Konfigurasi aplikasi. Semua nilai rahasia dibaca dari environment / .env (aturan 2.5)."""

import re
from functools import lru_cache
from typing import Literal
from urllib.parse import urlparse

from cryptography.fernet import Fernet
from pydantic import field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    # "contoh" = pakai contoh respons dari dokumentasi Postman (untuk pengembangan, diberi banner).
    # "live"   = panggil API MAGMA sungguhan dari server.
    magma_mode: Literal["contoh", "live"] = "contoh"
    magma_base_url: str = "https://vsi.esdm.go.id/data"
    magma_app_id: str = ""
    magma_secret_key: str = ""

    # Kunci Fernet untuk mengenkripsi token MAGMA di database.
    fernet_key: str = ""

    # Aturan 3.4: polling minimal 3 detik. Kita pakai 60 detik.
    poll_seconds: int = 60
    # Lewat batas ini, data diberi label "DATA LAMA" (aturan 8.4).
    stale_seconds: int = 600

    secret_key: str = "ganti-di-env"  # noqa: S105 - placeholder; nilai asli dari .env
    session_https_only: bool = False
    database_url: str = "sqlite:///./sigap.db"

    admin_email: str = ""
    admin_password: str = ""

    # Webhook SMS masuk dari gateway SMSGate harus membawa header X-Sigap-Token ini.
    sms_webhook_token: str = ""
    # Gateway SMSGate (mode lokal/privat). Kosong = mode kering: SMS hanya dicatat, tidak dikirim.
    smsgate_url: str = ""
    smsgate_user: str = ""
    smsgate_password: str = ""

    # Batas kecepatan SMS keluar. Bawaan Android 30 SMS / 30 menit per aplikasi; naikkan lewat adb lalu atur di sini.
    sms_per_menit: int = 30
    # ntfy (alternatif open source untuk notifikasi petugas). Kosong = tidak dipakai.
    ntfy_url: str = ""

    # Menit tunggu balasan warga sebelum daftar "belum membalas" dikirim ke ketua RT sebagai tugas jemput.
    absen_menit: int = 15
    # Batas waktu bawaan tugas petugas (menit). Pengingat di separuh waktu, eskalasi saat habis.
    tugas_menit: int = 30

    # true = worker berjalan di dalam proses web (praktis untuk lokal). Produksi: kontainer worker terpisah.
    worker_embedded: bool = False
    seed_demo: bool = True

    desa_slug: str = ""
    desa_nama: str = ""
    desa_kode_gunung: str = ""
    desa_zona_waktu: str = "Asia/Jakarta"

    # Nama layer KRB di GeoServer MAGMA (diberikan PVMBG lewat kanal resmi). Kosong = lapisan KRB tidak ditampilkan.
    krb_wms_layer: str = ""

    public_base_url: str = "http://localhost:8000"

    # Kartu Rumah Saya: endpoint my-location MAGMA publik (tanpa token). true = tetap dicoba langsung
    # walaupun MAGMA_MODE=contoh. false = pakai contoh respons dokumentasi (untuk tes tanpa internet).
    lokasi_publik_live: bool = True

    # Diisi otomatis oleh Render: dipakai sebagai alamat publik kalau PUBLIC_BASE_URL tidak diatur.
    render_external_url: str = ""

    @field_validator("database_url")
    @classmethod
    def _driver_postgres(cls, v: str) -> str:
        """Alamat dari Neon dan sejenisnya berawalan postgresql://. Pakai driver psycopg 3 yang terpasang."""
        for awalan in ("postgres://", "postgresql://"):
            if v.startswith(awalan):
                return "postgresql+psycopg://" + v[len(awalan) :]
        return v

    @model_validator(mode="after")
    def _alamat_render(self):
        if self.render_external_url and self.public_base_url == "http://localhost:8000":
            self.public_base_url = self.render_external_url
        return self

    @model_validator(mode="after")
    def _production_siap(self):
        if self.seed_demo:
            return self

        wajib = {
            "ADMIN_EMAIL": self.admin_email,
            "ADMIN_PASSWORD": self.admin_password,
            "SECRET_KEY": self.secret_key,
            "FERNET_KEY": self.fernet_key,
            "DESA_SLUG": self.desa_slug,
            "DESA_NAMA": self.desa_nama,
            "DESA_KODE_GUNUNG": self.desa_kode_gunung,
        }
        kosong = [nama for nama, nilai in wajib.items() if not nilai.strip()]
        if kosong:
            raise ValueError(f"Konfigurasi production belum lengkap: {', '.join(kosong)}")
        if self.magma_mode != "live" or not self.magma_app_id or not self.magma_secret_key:
            raise ValueError("Production memerlukan MAGMA_MODE=live, MAGMA_APP_ID, dan MAGMA_SECRET_KEY")
        if not self.session_https_only:
            raise ValueError("SESSION_HTTPS_ONLY harus true di production")
        magma = urlparse(self.magma_base_url)
        if magma.scheme != "https" or not magma.netloc:
            raise ValueError("MAGMA_BASE_URL harus URL HTTPS yang valid di production")
        alamat = urlparse(self.public_base_url)
        if alamat.scheme != "https" or not alamat.netloc:
            raise ValueError("PUBLIC_BASE_URL harus URL HTTPS yang valid di production")
        if len(self.secret_key) < 32 or len(self.admin_password) < 12:
            raise ValueError("SECRET_KEY minimal 32 karakter dan ADMIN_PASSWORD minimal 12 karakter")
        if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", self.desa_slug):
            raise ValueError("DESA_SLUG hanya boleh berisi huruf kecil, angka, dan tanda hubung")
        if not re.fullmatch(r"[A-Z]{2,5}", self.desa_kode_gunung):
            raise ValueError("DESA_KODE_GUNUNG harus berupa kode MAGMA huruf kapital")
        try:
            Fernet(self.fernet_key.encode("ascii"))
        except (UnicodeEncodeError, ValueError) as e:
            raise ValueError("FERNET_KEY tidak valid") from e
        return self

    @field_validator("poll_seconds")
    @classmethod
    def _poll_min_3(cls, v: int) -> int:
        if v < 3:
            raise ValueError("poll_seconds minimal 3 detik (Ketentuan Teknis 3.4)")
        return v


@lru_cache
def get_settings() -> Settings:
    return Settings()
