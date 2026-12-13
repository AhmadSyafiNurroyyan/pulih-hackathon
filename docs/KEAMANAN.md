# Keamanan PULIH

Dokumen ini menjelaskan arsitektur keamanan, model ancaman, hak akses, dan hasil pengujian keamanan PULIH.
Kebijakan pelaporan kerentanan ada di [SECURITY.md](../SECURITY.md).

## Arsitektur

```
Warga (HP/browser) ──HTTPS──> Cloudflare Tunnel ──> PULIH (FastAPI) ──> PostgreSQL (jaringan internal Docker)
Warga (SMS biasa) ──> HP Android SMSGate ──webhook + HMAC──> PULIH
PULIH (worker) ──HTTPS + Bearer token──> API MAGMA (vsi.esdm.go.id)
Petugas posko ──HTTPS + login──> Panel petugas
```

- Hanya PULIH yang menghubungi API MAGMA. App ID, Secret Key, dan token tidak pernah dikirim ke browser.
- Token MAGMA disimpan terenkripsi (Fernet) di database. Login MAGMA paling banyak 1 kali per jam per kredensial,
  termasuk yang gagal.
- Database tidak membuka port ke luar. Server hanya bisa dicapai lewat tunnel, tanpa port forwarding.

## Model ancaman

| Ancaman | Dampak | Pengendalian |
| --- | --- | --- |
| Kredensial MAGMA bocor dari repo | Akun lomba disalahgunakan | `.env` di `.gitignore`, gitleaks di CI, secret scanning dan push protection GitHub |
| Kredensial bocor lewat browser | Sama | Semua panggilan MAGMA dari backend, token terenkripsi, galat disensor |
| Pengumuman palsu oleh orang luar | Warga salah bertindak | Login admin (Argon2id), CSRF, batas percobaan login, log audit |
| Status gunung tidak sesuai MAGMA | Warga salah bertindak | Status dan rekomendasi disalin apa adanya, sumber dan jam tampil, label DATA LAMA |
| SMS webhook dipalsukan | Pendaftaran atau jawaban tugas palsu | Token atau tanda tangan HMAC SMSGate dengan jendela waktu 5 menit |
| Petugas menandai tugas orang lain | Laporan lapangan salah | Jawaban tugas dicocokkan dengan nomor HP petugas pemilik tugas |
| XSS lewat isi pengumuman | Sesi petugas dicuri | Autoescape Jinja2, header keamanan, cookie HttpOnly |
| SQL injection | Data bocor atau rusak | Semua query lewat SQLAlchemy ORM berparameter |
| Rincian galat server bocor | Membantu penyerang | Halaman publik hanya menampilkan pesan umum, rincian di log server |
| Banjir permintaan ke MAGMA | Melanggar batas API | Cache per jenis data, polling 60 detik (minimal 3 detik dijaga di konfigurasi) |

## Matriks hak akses

PULIH punya satu peran yang login (admin posko). Petugas lapangan tidak login ke web: mereka menerima tugas
dan menjawab lewat SMS, dan dikenali dari nomor HP yang didaftarkan admin.

| Aksi | Warga / publik | Petugas (SMS) | Admin posko |
| --- | --- | --- | --- |
| Lihat Halaman Posko, Pantau Perubahan, Lembar Posko | Ya | Ya | Ya |
| Perintah SMS `INFO`, `POSKO`, `DAFTAR`, `BERHENTI` | Ya | Ya | Ya |
| Jawab tugas (`1 T12`) | Tidak | Hanya tugas miliknya | Tandai dari panel |
| Terbitkan atau cabut pengumuman | Tidak | Tidak | Ya |
| Ubah data desa, dusun, RT, petugas | Tidak | Tidak | Ya |
| Jalankan simulasi | Tidak | Tidak | Ya (SMS hanya ke nomor uji) |
| Lihat Pusat Kendali dan log kejadian | Tidak | Tidak | Ya |

Setiap rute di bawah `/admin` memeriksa login di backend (`admin_wajib`), dan tes otomatis memastikannya.

## Kepatuhan API MAGMA

| Ketentuan | Penerapan |
| --- | --- |
| App ID dan Secret Key hanya di server | Variabel lingkungan, tidak ada di kode atau browser |
| Login tidak lebih dari 1x per jam | Dijaga di `app/magma/client.py`, termasuk login gagal |
| Polling tidak kurang dari 3 detik | `POLL_SECONDS` divalidasi, bawaan 60 detik |
| Cache | VEN dan status 5 menit, VAR 15 menit, rilis pers 30 menit |
| Waktu pembaruan ditampilkan | Jam data dan label DATA LAMA di setiap tampilan |
| Hanya endpoint resmi | `MAGMA_BASE_URL` harus `https://`, alamat bawaan `vsi.esdm.go.id/data` |

## Penilaian keamanan

Dijalankan setiap push dan pull request (workflow `Security gate`), serta tiap Senin:

| Pemeriksaan | Hasil terakhir |
| --- | --- |
| gitleaks (seluruh riwayat) | Tidak ada rahasia |
| pip-audit | Tidak ada kerentanan yang diketahui ([hasil](pip-audit.txt)) |
| bandit (tingkat sedang ke atas) | Lolos |
| CodeQL Python dan JavaScript | Temuan ditinjau di tab Security |

Uji manual otomatis di `tests/test_keamanan.py`:

- semua rute admin menolak tamu, baik GET maupun POST;
- login dengan SQL injection ditolak dan tidak membuat sesi;
- login dibatasi setelah 5 kali gagal dalam 15 menit;
- pengumuman berisi `<script>` tampil sebagai teks;
- petugas tidak bisa menjawab tugas milik petugas lain;
- webhook SMS tanpa token ditolak;
- cookie sesi HttpOnly dan SameSite, header keamanan ada;
- rincian galat MAGMA tidak tampil di halaman publik.

### Temuan CodeQL yang ditinjau

- `py/url-redirection` di panel admin: tujuan redirect selalu diawali `/admin/desa/`, jadi tidak bisa diarahkan
  ke situs luar. Ditandai salah alarm.
- `py/stack-trace-exposure` di halaman publik: diperbaiki, halaman publik kini hanya menampilkan pesan umum.
  Di panel admin, pesan galat MAGMA yang sudah disensor tetap ditampilkan untuk diagnosis petugas.

## Log audit

- Login berhasil, gagal, diblokir, dan logout dicatat dengan waktu, email, dan IP (logger `sigap.audit`).
- Perubahan kondisi dusun, pengumuman, simulasi, dan tugas dicatat di log kejadian desa (panel petugas).
- Kata sandi, token, dan Secret Key tidak pernah dicatat.
- `GET /sehat` dipakai untuk pemantauan uptime.

## Yang sengaja tidak diterapkan

| Butir | Alasan |
| --- | --- |
| RBAC banyak peran | Hanya ada satu peran yang login. Petugas memakai SMS dan dibatasi per nomor HP |
| Semgrep | CodeQL dan bandit sudah mencakup analisis statis Python dan JavaScript |
| OWASP ZAP | Diganti tes otomatis di atas. Bisa dijalankan sebelum rilis jangka panjang |

## Penanganan insiden

1. Kredensial bocor: cabut di sumbernya (minta kredensial baru ke panitia, ganti `SECRET_KEY`, `FERNET_KEY`,
   kata sandi admin), lalu restart layanan.
2. Pengumuman palsu: cabut dari panel petugas, periksa log audit login, ganti kata sandi admin.
3. Server diserang atau mati: matikan tunnel, pulihkan dari cadangan database (lihat [DEPLOY_MINIPC.md](DEPLOY_MINIPC.md)).
4. Catat kejadian, penyebab, dan perbaikannya di issue privat atau laporan tim.
