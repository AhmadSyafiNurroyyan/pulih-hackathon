from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Semua pengaturan dibaca dari environment / file .env, tidak pernah ditulis di kode."""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # Kredensial MAGMA: hanya ada di .env server, jangan di repo atau di browser
    magma_app_id: str = ""
    magma_secret_key: str = ""
    magma_base_url: str = "https://vsi.esdm.go.id/data/api"

    gunung_kode: str = "SMR"
    nama_posko: str = "Posko Desa Contoh"

    database_url: str = "sqlite:///./pulih.db"

    # Mode simulasi untuk demo: worker memakai data contoh, bukan MAGMA
    mode_simulasi: bool = False

    interval_status_detik: int = 60
    data_basi_menit: int = 30

    sms_gateway_url: str = "https://api.sms-gate.app/3rdparty/v1"
    sms_gateway_user: str = ""
    sms_gateway_password: str = ""
    sms_webhook_signing_key: str = ""
    nomor_sms_pulih: str = "08xx-xxxx-xxxx"


@lru_cache
def get_settings() -> Settings:
    return Settings()
