from datetime import timedelta
from pathlib import Path

from fastapi import APIRouter, Request
from fastapi.responses import FileResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy import select

from app.atribusi import DISCLAIMER, NAMA_LEVEL, NAMA_LEVEL_SINGKAT, SUMBER
from app.config import get_settings
from app.db import Pengumuman, Perubahan, SessionLocal, pastikan_utc, sekarang, snapshot_terakhir
from app.perubahan.deteksi import diff_kata
from app.waktu import jam_wib

AKAR = Path(__file__).resolve().parents[2]
templates = Jinja2Templates(directory=AKAR / "templates")
templates.env.filters["jam_wib"] = jam_wib

router = APIRouter()


@router.get("/")
def beranda() -> RedirectResponse:
    return RedirectResponse("/posko")


@router.get("/posko")
def halaman_posko(request: Request):
    settings = get_settings()
    with SessionLocal() as db:
        snap = snapshot_terakhir(db, settings.gunung_kode)
        perubahan = db.scalars(
            select(Perubahan).where(Perubahan.kode == settings.gunung_kode).order_by(Perubahan.id.desc()).limit(1)
        ).first()
        pengumuman = db.scalars(select(Pengumuman).order_by(Pengumuman.id.desc()).limit(3)).all()

    basi = snap is None or sekarang() - pastikan_utc(snap.diterima_pada) > timedelta(minutes=settings.data_basi_menit)
    diff = None
    if perubahan is not None and perubahan.jenis == "rekomendasi":
        diff = diff_kata(perubahan.sebelum, perubahan.sesudah)

    return templates.TemplateResponse(
        request,
        "posko.html",
        {
            "settings": settings,
            "snap": snap,
            "basi": basi,
            "perubahan": perubahan,
            "diff": diff,
            "pengumuman": pengumuman,
            "nama_level": NAMA_LEVEL,
            "nama_level_singkat": NAMA_LEVEL_SINGKAT,
            "sumber": SUMBER,
            "disclaimer": DISCLAIMER,
        },
    )


# Service worker harus dilayani dari akar situs supaya bisa menyimpan halaman /posko
@router.get("/sw.js")
def service_worker() -> FileResponse:
    return FileResponse(AKAR / "static" / "sw.js", media_type="application/javascript")


@router.get("/manifest.webmanifest")
def manifest() -> FileResponse:
    return FileResponse(AKAR / "static" / "manifest.webmanifest", media_type="application/manifest+json")


@router.get("/healthz")
def healthz() -> dict:
    return {"ok": True}
