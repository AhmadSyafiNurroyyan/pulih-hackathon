from fastapi import APIRouter, BackgroundTasks, HTTPException, Request

from app.config import get_settings
from app.db import SessionLocal
from app.sms.gateway import kirim_sms, tanda_tangan_valid
from app.sms.perintah import proses_sms

router = APIRouter()


@router.post("/sms/webhook")
async def sms_masuk(request: Request, tugas: BackgroundTasks) -> dict:
    settings = get_settings()
    body = await request.body()
    if not tanda_tangan_valid(
        body,
        request.headers.get("X-Timestamp", ""),
        request.headers.get("X-Signature", ""),
        settings.sms_webhook_signing_key,
    ):
        raise HTTPException(status_code=401, detail="Tanda tangan webhook tidak valid")

    data = await request.json()
    if data.get("event") != "sms:received":
        return {"ok": True}

    payload = data.get("payload", {})
    nomor = str(payload.get("sender", ""))[:20]
    teks = str(payload.get("message", ""))[:480]
    if not nomor:
        raise HTTPException(status_code=422, detail="Nomor pengirim kosong")

    with SessionLocal() as db:
        balasan = proses_sms(db, nomor, teks, settings)

    # Balasan dikirim di belakang supaya webhook cepat menjawab
    tugas.add_task(kirim_sms, settings, [nomor], balasan)
    return {"ok": True}
