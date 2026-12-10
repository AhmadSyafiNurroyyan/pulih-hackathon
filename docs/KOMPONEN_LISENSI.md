# Komponen dan lisensi

Aturan lomba: komponen wajib open source, dan daftar komponen beserta lisensinya wajib dicantumkan.

| Komponen | Fungsi | Lisensi |
| --- | --- | --- |
| Python | Bahasa | PSF License |
| FastAPI | Web framework | MIT |
| Starlette | Dasar FastAPI | BSD-3-Clause |
| Uvicorn | Server ASGI | BSD-3-Clause |
| Jinja2 | Template HTML | BSD-3-Clause |
| HTTPX | Klien HTTP ke MAGMA dan SMS gateway | BSD-3-Clause |
| APScheduler 3 | Jadwal worker | MIT |
| SQLAlchemy | Akses database | MIT |
| psycopg 3 | Driver PostgreSQL | LGPL-3.0 |
| pydantic-settings | Baca konfigurasi dari environment | MIT |
| tzdata | Data zona waktu (WIB) | Apache-2.0 |
| PostgreSQL | Database | PostgreSQL License |
| Caddy | HTTPS otomatis, reverse proxy | Apache-2.0 |
| SMS Gateway for Android (capcom6) | Kirim/terima SMS lewat HP Android | Apache-2.0 |
| Inter (font) | Tipografi | SIL OFL 1.1 |
| Lucide (ikon, menyusul) | Ikon | ISC |
| Leaflet (menyusul) | Peta | BSD-2-Clause |
| OpenStreetMap (menyusul) | Peta dasar | ODbL |
| pytest, ruff, pip-audit | Test, lint, scan kerentanan | MIT / MIT / Apache-2.0 |
| gitleaks | Scan rahasia | MIT |

Catatan SMS: demo memakai server relay publik `api.sms-gate.app`. Kode server relay itu juga open source (Apache-2.0) dan bisa di-host sendiri dengan mengganti `SMS_GATEWAY_URL`.

Data: MAGMA Indonesia, PVMBG (Badan Geologi). Logo PVMBG, Badan Geologi, dan ESDM tidak dipakai.
