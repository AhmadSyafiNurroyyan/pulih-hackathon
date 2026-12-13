# Demo PULIH live MAGMA di mini PC Fedora

Panduan ini memakai Podman rootless dan Cloudflare Quick Tunnel tanpa biaya/domain, untuk demo hackathon dengan data
MAGMA live. Hostname Quick Tunnel bersifat sementara dan bisa berubah saat proses dibuat ulang; panduan ini bukan
rekomendasi untuk layanan kebencanaan production yang memerlukan hostname tetap dan jaminan ketersediaan. Untuk itu,
gunakan named tunnel dan domain yang dikelola sendiri.

> PULIH bukan kanal peringatan resmi PVMBG. Cocokkan informasi dan prosedur dengan pihak berwenang sebelum digunakan.

## 1. Prasyarat dan hardening host

Mini PC yang dipakai menjalankan Fedora, Podman, Caddy, serta aplikasi lain. Jangan menjalankan service `caddy` dari
Compose PULIH atau mengubah port 80/443 yang digunakan situs lama. PULIH tidak memerlukan port forwarding atau port
masuk baru; web dan PostgreSQL hanya berkomunikasi di network Compose.

Periksa service lama dan aturan firewall sebelum perubahan:

```sh
sudo systemctl status caddy atc-api --no-pager
sudo firewall-cmd --list-all --zone=FedoraServer
ss -lntp
```

Jadwalkan pembaruan Fedora dan reboot di maintenance window setelah backup service lama:

```sh
sudo dnf upgrade --refresh -y
```

Pertahankan sesi SSH saat mengeraskan SSH. Pastikan login key berhasil dari terminal kedua, baru nonaktifkan password
dan root login. Jalankan `sudo sshd -t`, periksa hasil efektif dengan `sudo sshd -T`, lalu reload `sshd`. Jangan
mengubah kebijakan firewall secara menyeluruh sebelum memastikan aturan yang dibutuhkan Caddy dan SSH.

Pasang provider Compose bila belum tersedia:

```sh
sudo dnf install -y podman-compose git openssl
podman compose version
podman info --format '{{.Host.Security.Rootless}}'
```

Provider Compose harus terdeteksi dan rootless sebaiknya bernilai `true`.

## 2. Konfigurasi production

Sebelum deploy, siapkan perubahan pada kode dan Compose:

- Set `SEED_DEMO=false` agar startup tidak membuat desa fiktif, pelanggan SMS, dan warga uji. Isi `DESA_SLUG`,
  `DESA_NAMA`, `DESA_KODE_GUNUNG`, dan `DESA_ZONA_WAKTU` untuk membuat profil desa nyata secara idempoten.
- Gunakan `docker-compose.prod.yml` dan `db-init/10-create-app-role.sh`. Akun bootstrap `pulih_admin` hanya dipakai
  PostgreSQL saat inisialisasi; web/worker memakai role `pulih_app` non-superuser.
- Compose meneruskan hanya variabel aplikasi yang dibutuhkan ke web/worker. Password bootstrap database tidak
  diteruskan ke web/worker; Quick Tunnel tidak memerlukan token.
- Jalankan test dan periksa konfigurasi sebelum deploy:

```sh
pytest -q
podman compose -p pulih-prod -f docker-compose.yml -f docker-compose.prod.yml -f docker-compose.quick.yml config
```

`compose config` dapat mencetak nilai interpolasi rahasia. Jangan membagikan output-nya.

Salin repo ke home user service (hindari `sudo git clone` agar file tetap bisa dipakai Podman rootless):

```sh
mkdir -p ~/apps
cd ~/apps
git clone https://github.com/RusdiansyahAlief19/pulih-hackathon.git pulih
cd ~/apps/pulih
```

Buat satu `.env` dengan izin `600`. Compose membaca file ini untuk interpolasi; `docker-compose.yml` hanya meneruskan
variabel aplikasi yang disebutkan secara eksplisit ke web/worker. Jadi `POSTGRES_ADMIN_PASSWORD` tidak masuk ke
environment aplikasi:

```dotenv
POSTGRES_PASSWORD=<password acak untuk role pulih_app>
POSTGRES_ADMIN_PASSWORD=<password bootstrap yang berbeda>
```

Isi juga konfigurasi aplikasi di `.env` yang sama: MAGMA live (`MAGMA_MODE=live`, `MAGMA_BASE_URL`, `MAGMA_APP_ID`,
`MAGMA_SECRET_KEY`), `FERNET_KEY`, `SECRET_KEY`, `ADMIN_EMAIL`, `ADMIN_PASSWORD`, `SESSION_HTTPS_ONLY=true`,
`WORKER_EMBEDDED=false`, `SEED_DEMO=false`, profil desa (`DESA_*`), dan `PUBLIC_BASE_URL` dari Quick Tunnel.
Gunakan secret unik. Jangan ganti `FERNET_KEY` setelah token MAGMA tersimpan. `MAGMA_BASE_URL` harus alamat server API
HTTPS dari dokumentasi resmi, bukan URL dokumentasi Postman.

Production config memvalidasi bahwa MAGMA live, HTTPS, admin, kunci enkripsi, dan profil desa terisi. Field yang kosong
akan mencegah aplikasi startup.

## 3. Cloudflare Quick Tunnel

Quick Tunnel tidak memerlukan akun/domain, `TUNNEL_TOKEN`, atau port forwarding. Compose menjalankan tunnel terpisah
dengan origin internal:

```text
http://web:8000
```

Hostname acak `https://....trycloudflare.com` muncul di log `cloudflared` setelah container dinyalakan. Catat URL itu
dan isi `PUBLIC_BASE_URL` di `.env` dengan URL tersebut. Login aplikasi tetap melindungi `/admin/*`, tetapi Quick
Tunnel tidak menyediakan hostname stabil maupun Access policy pada domain milik sendiri. Jangan gunakan nomor pribadi,
data warga sungguhan, atau fitur simulasi untuk mengirim pesan nyata melalui demo.

## 4. Deploy bertahap

Pakai nama project yang sama pada semua perintah agar volume dan network stabil. Mulai tunnel sendiri untuk memperoleh
hostname; origin belum tersedia sampai aplikasi dinyalakan, jadi permintaan ke URL pada tahap ini dapat gagal:

```sh
pc() {
  podman compose -p pulih-prod \
    -f docker-compose.yml \
    -f docker-compose.prod.yml \
    -f docker-compose.quick.yml "$@"
}
pc up -d cloudflared
pc logs --tail=30 cloudflared
```

Isi `PUBLIC_BASE_URL` di `.env` dengan hostname `trycloudflare.com` dari log. Jangan mengirim log yang memuat nilai
rahasia; URL tunnel sendiri boleh dibagikan kepada juri. Lalu periksa konfigurasi dan nyalakan database/web:

```sh
pc config
pc up -d --build db web
pc ps
```

Tunnel sudah aktif tetapi origin baru bisa melayani request setelah `web` berjalan. Mulai dengan `db` dan `web` saja;
worker belum dijalankan. Periksa role database:

```sh
pc exec -T db psql -U pulih_admin -d sigap \
  -c "SELECT rolname, rolsuper FROM pg_roles WHERE rolname IN ('pulih_admin','pulih_app');"
```

Harapkan `pulih_admin=true` dan `pulih_app=false`. Init script hanya berjalan pada volume database baru. Bila pernah
ada volume percobaan, jangan menghapusnya dengan `down -v`; gunakan nama project baru untuk volume production atau
lakukan migrasi terencana setelah backup.

Periksa MAGMA satu kali sebelum worker berjalan. Script checker tidak disalin ke image, jadi salin sementara:

```sh
WEB_CID=$(pc ps -q web)
podman cp scripts/cek_magma.py "$WEB_CID:/tmp/cek_magma.py"
pc exec -T web env PYTHONPATH=/app python /tmp/cek_magma.py KODE_GUNUNG
```

Ganti `KODE_GUNUNG` dengan kode dari `.env`. Bandingkan hasil dengan MAGMA resmi. Login dibatasi satu kali per jam per
kredensial, termasuk kegagalan; jangan mengulang login sebelum batas waktunya.

Setelah checker lolos, hidupkan worker:

```sh
pc up -d worker
pc ps
pc logs --tail=100 web worker cloudflared
```

Uji `https://<hostname-trycloudflare>/sehat`, halaman publik desa, login admin, dan log. Root `/` otomatis mengarah ke
`/d/<DESA_SLUG>` (fallback `/d/desa-contoh` hanya untuk development). Isi dusun, RT, zona KRB dari sumber
resmi, petugas, dan warga yang memang perlu disimpan melalui panel admin. Fitur demo otomatis hanya untuk simulasi;
jangan jalankan untuk operasi warga. Poll MAGMA pertama hanya menetapkan baseline, bukan membuat aktivasi.

## 5. Start otomatis, backup, dan recovery

Untuk Podman rootless, aktifkan linger:

```sh
sudo loginctl enable-linger admin
mkdir -p ~/.config/systemd/user
cp deploy/pulih-prod.service ~/.config/systemd/user/pulih-prod.service
systemctl --user daemon-reload
systemctl --user enable --now pulih-prod.service
systemctl --user status pulih-prod.service
```

Unit memanggil Compose saat boot dan menghentikan service tanpa menghapus volume. Quick Tunnel dapat memperoleh
hostname baru setelah restart/reboot; periksa log `cloudflared`, lalu perbarui `PUBLIC_BASE_URL` dan bagikan URL baru
sebelum demo. Jangan gunakan `down -v`.

Backup awal database dan jadwalkan harian:

```sh
sh scripts/backup_db.sh
(crontab -l 2>/dev/null; echo "0 2 * * * cd $HOME/apps/pulih && sh scripts/backup_db.sh") | crontab -
```

Salin backup terenkripsi ke perangkat lain dan uji restore ke database uji. Jangan memakai backup yang hanya tersimpan
di mini PC sebagai satu-satunya salinan. Untuk menjalankan skrip dengan Docker, set `CONTAINER_RUNTIME=docker`;
default-nya Podman.
