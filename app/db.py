from datetime import datetime, timezone

from sqlalchemy import Boolean, DateTime, Integer, String, Text, create_engine, select
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column, sessionmaker

from app.config import get_settings


def sekarang() -> datetime:
    return datetime.now(timezone.utc)


def pastikan_utc(waktu: datetime | None) -> datetime | None:
    # SQLite mengembalikan datetime tanpa zona; semua waktu kita simpan dalam UTC
    if waktu is not None and waktu.tzinfo is None:
        return waktu.replace(tzinfo=timezone.utc)
    return waktu


class Base(DeclarativeBase):
    pass


class TokenMagma(Base):
    __tablename__ = "token_magma"

    id: Mapped[int] = mapped_column(primary_key=True)
    token: Mapped[str] = mapped_column(Text, default="")
    expired_at: Mapped[str] = mapped_column(String(32), default="")
    login_terakhir: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class Snapshot(Base):
    """Salinan laporan MAGMA terakhir yang diterima, apa adanya."""

    __tablename__ = "snapshot"

    id: Mapped[int] = mapped_column(primary_key=True)
    kode: Mapped[str] = mapped_column(String(8), index=True)
    nama: Mapped[str] = mapped_column(String(80))
    status: Mapped[int] = mapped_column(Integer)
    noticenumber: Mapped[str] = mapped_column(String(32))
    tanggal_laporan: Mapped[str] = mapped_column(String(16))
    rekomendasi: Mapped[str] = mapped_column(Text)
    diterima_pada: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=sekarang)


class Perubahan(Base):
    __tablename__ = "perubahan"

    id: Mapped[int] = mapped_column(primary_key=True)
    kode: Mapped[str] = mapped_column(String(8), index=True)
    jenis: Mapped[str] = mapped_column(String(16))  # "status" atau "rekomendasi"
    sebelum: Mapped[str] = mapped_column(Text)
    sesudah: Mapped[str] = mapped_column(Text)
    terdeteksi_pada: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=sekarang)


class Pelanggan(Base):
    __tablename__ = "pelanggan"

    id: Mapped[int] = mapped_column(primary_key=True)
    nomor: Mapped[str] = mapped_column(String(20), unique=True)
    kode: Mapped[str] = mapped_column(String(8))
    aktif: Mapped[bool] = mapped_column(Boolean, default=True)
    didaftarkan_pada: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=sekarang)


class Pengumuman(Base):
    __tablename__ = "pengumuman"

    id: Mapped[int] = mapped_column(primary_key=True)
    kategori: Mapped[str] = mapped_column(String(20))
    judul: Mapped[str] = mapped_column(String(60))
    isi: Mapped[str] = mapped_column(Text)
    sumber: Mapped[str] = mapped_column(String(200))
    desa: Mapped[str | None] = mapped_column(String(80), nullable=True)
    petugas: Mapped[str] = mapped_column(String(80))
    dibuat_pada: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=sekarang)
    berlaku_sampai: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


engine = create_engine(get_settings().database_url)
SessionLocal = sessionmaker(engine, expire_on_commit=False)


def init_db() -> None:
    Base.metadata.create_all(engine)


def snapshot_terakhir(db: Session, kode: str) -> Snapshot | None:
    return db.scalars(select(Snapshot).where(Snapshot.kode == kode).order_by(Snapshot.id.desc()).limit(1)).first()


class TokenStoreDB:
    """Tempat menyimpan token MAGMA supaya dipakai ulang, bukan login setiap request."""

    def __init__(self, session_factory=SessionLocal):
        self._session_factory = session_factory

    def baca(self) -> tuple[str, str, datetime | None]:
        with self._session_factory() as db:
            baris = db.get(TokenMagma, 1)
            if baris is None:
                return "", "", None
            return baris.token, baris.expired_at, pastikan_utc(baris.login_terakhir)

    def simpan(self, token: str, expired_at: str, login_terakhir: datetime | None) -> None:
        with self._session_factory() as db:
            baris = db.get(TokenMagma, 1) or TokenMagma(id=1)
            baris.token = token
            baris.expired_at = expired_at
            baris.login_terakhir = login_terakhir
            db.add(baris)
            db.commit()
