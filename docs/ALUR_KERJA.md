# Alur kerja tim PULIH

## Baseline: apa yang sudah jalan di repo ini

Baseline adalah titik awal yang **sudah jalan dari ujung ke ujung**, walaupun masih sederhana. Semua fitur berikutnya ditempel ke sini, bukan dibangun dari nol.

| Bagian | Sudah ada | Belum (tugas berikutnya) |
| --- | --- | --- |
| Klien MAGMA | Login 1x/jam, token disimpan dan dipakai ulang, ambil laporan VAR | VEN (letusan), Kabar Resmi (press release) |
| Worker | Cek status tiap 60 detik, simpan snapshot, deteksi perubahan status/rekomendasi | Jadwal endpoint lain |
| Perubahan | Diff per kata (tambah/hapus) | Halaman riwayat Pantau Perubahan |
| Bot SMS | `INFO`, `POSKO`, `DAFTAR`, `BERHENTI`, pecah SMS bernomor, verifikasi webhook | Uji dengan HP Android asli |
| SMS otomatis | Worker mengirim ke pelanggan aktif saat ada perubahan | Uji kirim massal, batas pengiriman |
| Halaman Posko | Status, rekomendasi utuh, perubahan terakhir, pengumuman, atribusi, banner simulasi | Desain final dari design.md |
| Offline (PWA) | Service worker simpan halaman, pita offline, manifest | Panduan pasang aplikasi |
| Lokasi | Fungsi jarak (haversine) | `my-location`, Kartu Rumah Saya, peta WMS KRB |
| Panel petugas | Tabel `pengumuman` di database | Login, form tulis pengumuman, Lembar Posko |
| CI | ruff, pytest, pip-audit, gitleaks | — |
| Deploy | Dockerfile, docker-compose, Caddy (HTTPS) | VPS + domain |

## Pipeline: dari kode sampai demo

```
branch fitur ──push──> Pull Request ──CI otomatis──> review 1 orang ──merge──> main ──deploy──> server demo
                         (ruff, pytest,
                          pip-audit, gitleaks)
```

1. **Ambil `main` terbaru**: `git checkout main && git pull`
2. **Buat branch per fitur**: `git checkout -b sms/balas-posko` (awali dengan nama area: `web/`, `sms/`, `magma/`, `deploy/`)
3. **Kerjakan, commit kecil-kecil**: satu commit satu langkah yang masuk akal.
4. **Cek di laptop** sebelum push: `ruff check . && ruff format . && pytest -q`
5. **Push dan buka Pull Request** ke `main`. Isi template PR.
6. **CI harus hijau**. Kalau merah, perbaiki dulu.
7. **Review minimal 1 orang** (pemilik folder otomatis diminta lewat CODEOWNERS). Reviewer mencoba langkah "Cara mengecek".
8. **Merge** (squash). Hapus branch.
9. **Deploy** ke server: Anca menjalankan `git pull && docker compose up -d --build`.

## Aturan

- `main` selalu bisa didemokan. Jangan push langsung ke `main` (pasang branch protection di GitHub).
- **Tidak ada kredensial di kode, sekali pun.** `.env` asli hanya dipegang Royan dan dipasang di server oleh Anca. Anggota lain pakai `MODE_SIMULASI=true`.
- Teks ke warga selalu memuat sumber + jam + disclaimer. Sistem tidak pernah menyimpulkan "aman".
- Pakai AI boleh, catat di `docs/AI_USAGE.md`.

## Pengaturan GitHub (sekali saja, oleh Zulfan)

1. Buat repo **privat** `pulih`, push isi folder ini.
2. Undang Anca dan Royan sebagai collaborator.
3. Ganti `@username-...` di `.github/CODEOWNERS`.
4. Settings → Branches → aturan untuk `main`: wajib PR, wajib 1 approval, wajib status check `cek` lulus.
5. Sebelum dikumpulkan, ubah repo jadi publik (kalau panitia minta) setelah memastikan gitleaks bersih.
