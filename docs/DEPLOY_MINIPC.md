# Menjalankan PULIH di server sendiri (mini PC)

Panduan untuk mini PC Linux (Ubuntu/Debian) dengan Docker. Server dibuka ke internet lewat Cloudflare Tunnel,
jadi tidak perlu IP publik, port forwarding, atau membuka port di router.

## 1. Siapkan mesin

```sh
sudo apt update && sudo apt full-upgrade -y
sudo apt install -y unattended-upgrades ufw git
sudo dpkg-reconfigure -plow unattended-upgrades   # pembaruan keamanan otomatis

# Firewall: tolak semua koneksi masuk, kecuali SSH dari jaringan lokal
sudo ufw default deny incoming
sudo ufw default allow outgoing
sudo ufw allow from 192.168.0.0/16 to any port 22 proto tcp
sudo ufw enable
```

SSH: pakai kunci, matikan login kata sandi dan login root di `/etc/ssh/sshd_config`
(`PasswordAuthentication no`, `PermitRootLogin no`), lalu `sudo systemctl restart ssh`.
Pastikan login dengan kunci sudah berhasil sebelum menutup sesi.

Pasang Docker sesuai panduan resmi: https://docs.docker.com/engine/install/

## 2. Ambil kode dan isi rahasia

```sh
sudo git clone https://github.com/RusdiansyahAlief19/pulih-hackathon.git /opt/pulih
cd /opt/pulih
cp .env.example .env
chmod 600 .env
```

Isi `.env` (kirim nilainya lewat jalur pribadi, jangan lewat grup chat):

- `MAGMA_MODE=live`, `MAGMA_APP_ID`, `MAGMA_SECRET_KEY`, `FERNET_KEY`, `SECRET_KEY`
- `ADMIN_EMAIL`, `ADMIN_PASSWORD` (disarankan minimal 12 karakter, acak)
- `POSTGRES_PASSWORD`: acak, mis. hasil `openssl rand -base64 32`
- `SESSION_HTTPS_ONLY=true`, `PUBLIC_BASE_URL=https://domain-anda`
- `TUNNEL_TOKEN`: dari langkah 3

Hanya jalankan PULIH di satu tempat. Login MAGMA dibatasi 1 kali per jam per kredensial.

## 3. Buat Cloudflare Tunnel

Butuh domain yang DNS-nya dikelola Cloudflare.

1. Cloudflare dashboard → Zero Trust → Networks → Tunnels → Create a tunnel → Cloudflared.
2. Salin token, isi ke `TUNNEL_TOKEN` di `.env`.
3. Public hostname: domain Anda → service `http://web:8000`.

## 4. Jalankan

```sh
docker compose -f docker-compose.yml -f docker-compose.tunnel.yml up -d --build web worker db cloudflared
docker compose ps
curl -s https://domain-anda/sehat
```

Semua kontainer memakai `restart: unless-stopped`, jadi ikut menyala lagi setelah mini PC restart.
Database tidak membuka port apa pun ke luar.

## 5. Cadangan dan pemulihan

```sh
# cadangan harian jam 02.00, simpan 14 terakhir
(crontab -l 2>/dev/null; echo "0 2 * * * cd /opt/pulih && sh scripts/backup_db.sh") | crontab -

# pulihkan dari cadangan
gunzip -c backups/pulih-YYYYMMDD-HHMM.sql.gz | docker compose exec -T db psql -U sigap sigap
```

Uji pemulihan sekali sebelum penjurian: matikan mini PC, nyalakan lagi, lalu buka `/sehat` dan Halaman Posko.

## 6. Pemantauan

Daftarkan `https://domain-anda/sehat` ke layanan pemantau uptime gratis (mis. UptimeRobot) agar tim
mendapat kabar saat server mati. Log aplikasi dan log audit login: `docker compose logs -f web`.
