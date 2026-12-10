# PULIH

Layanan informasi resmi gunung api untuk pengungsi, **saat erupsi dan sesudahnya**. PULIH mengambil status dan rekomendasi resmi dari **API MAGMA Indonesia (PVMBG)**, lalu menyalurkannya lewat empat jalur yang tetap jalan ketika internet putus:

1. **Halaman Posko** (web PWA) yang tersimpan di HP dan bisa dibuka offline
2. **Notifikasi** saat status atau rekomendasi berubah
3. **Bot SMS** untuk HP biasa: `INFO SMR`, `POSKO`, `DAFTAR SMR`, `BERHENTI`
4. **Lembar Posko** cetak A4 untuk papan pengumuman

> Sumber data: MAGMA Indonesia, PVMBG. **PULIH bukan kanal peringatan resmi PVMBG.**
> PULIH tidak mengubah, menafsirkan, atau memprediksi status gunung api, dan tidak pernah menyatakan suatu wilayah "aman".

Dibuat untuk MAGMA API Hack 2026 oleh Zulfan, Anca, dan Royan.

## Masalah

<!-- Zulfan: isi dari bagian Latar Belakang di dokumen rancangan -->

## Cara kerja singkat

```
API MAGMA ──(worker, cek tiap 1 menit)──> database ──> Halaman Posko (web/PWA)
                                              │──> SMS otomatis ke pelanggan
                                              └──> Lembar Posko
Warga ──SMS──> HP Android (SMS Gateway) ──webhook──> server ──balasan──> HP Android ──SMS──> warga
```

- Browser warga **tidak pernah** memanggil MAGMA. Semua lewat server, kredensial ada di `.env`.
- Token MAGMA disimpan dan dipakai ulang. Login paling banyak 1x per jam.
- Setiap data yang tampil memuat jam terima. Kalau data sudah lama atau HP offline, muncul pita peringatan.

## Pemanfaatan API MAGMA

| Endpoint | Dipakai untuk |
| --- | --- |
| `POST /login/stakeholder` | Ambil token, maksimal 1x per jam |
| `GET /v2/volcano/var/{kode}` | Status + teks rekomendasi resmi terbaru (tiap 1 menit) |
| _lainnya menyusul_ | VEN, Kabar Resmi, `my-location`, WMS KRB |

## Teknologi

Python 3.12, FastAPI, Jinja2, APScheduler, SQLAlchemy + PostgreSQL, PWA (service worker), SMS Gateway for Android, Caddy, Docker Compose. Daftar lengkap dan lisensinya: [`docs/KOMPONEN_LISENSI.md`](docs/KOMPONEN_LISENSI.md).

## Menjalankan di laptop (mode simulasi, tanpa kredensial)

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate    Mac/Linux: source .venv/bin/activate
pip install -r requirements-dev.txt
cp .env.example .env              # biarkan MODE_SIMULASI=true

python -m worker.main             # terminal 1: worker mengisi data contoh
uvicorn app.main:app --reload     # terminal 2: buka http://localhost:8000/posko
python -m worker.simulasi         # opsional: picu perubahan rekomendasi untuk demo
```

Cek kualitas sebelum push:

```bash
ruff check . && ruff format --check . && pytest -q && pip-audit -r requirements.txt
```

## Menjalankan di server (Docker)

```bash
cp .env.example .env    # isi kredensial asli, DOMAIN, POSTGRES_PASSWORD, MODE_SIMULASI=false
docker compose up -d --build
```

Caddy otomatis memasang HTTPS untuk `DOMAIN`.

## Struktur folder

| Folder | Isi | Pemilik |
| --- | --- | --- |
| `app/magma/`, `app/perubahan/`, `worker/`, `app/db.py` | Klien MAGMA, snapshot, deteksi perubahan, jadwal | Royan |
| `app/sms/`, `app/lokasi/`, `deploy/` | Bot SMS, webhook, jarak/KRB, deploy | Anca |
| `app/web/`, `templates/`, `static/` | Halaman, PWA, tampilan | Zulfan |
| `tests/` | Test semua bagian | semua |

Alur kerja tim, CI, dan aturan branch: [`docs/ALUR_KERJA.md`](docs/ALUR_KERJA.md).

## Keamanan

- Kredensial hanya di `.env` server. `.env` ada di `.gitignore` dan dicek gitleaks di CI.
- Webhook SMS diverifikasi tanda tangan HMAC-SHA256.
- Hasil scan dependensi (pip-audit) dan rahasia (gitleaks) ada di setiap run CI.

## Penggunaan AI

Lihat [`docs/AI_USAGE.md`](docs/AI_USAGE.md).

## Lisensi

MIT. Lihat [`LICENSE`](LICENSE).
