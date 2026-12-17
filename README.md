# Sistem Informasi Inventory AA & EL Shop

Aplikasi inventory web lokal untuk mencatat barang, supplier, barang masuk/keluar, memantau stok, mengelola pengajuan pembelian, dan menyusun laporan. Aplikasi menyediakan dua peran: **Admin** untuk kegiatan operasional dan **Pemilik** untuk pengawasan serta keputusan pengajuan.

Aplikasi berjalan pada `localhost` menggunakan Flask dan SQLite. Tampilan dibuat dengan HTML, CSS, dan Bootstrap yang disimpan lokal. Proyek ini belum melalui uji Black Box/presentasi; jalankan dan periksa skenario pada laporan sebagai tahap berikutnya.

## Fitur singkat

- Login/logout dan hak akses Admin/Pemilik.
- Kelola data barang dan supplier; barang/master yang dinonaktifkan tetap tersimpan untuk menjaga riwayat.
- Catat barang masuk dan keluar dengan pembaruan stok dalam transaksi database.
- Monitoring stok dibandingkan dengan stok minimum.
- Pengajuan pembelian oleh Admin dan persetujuan/penolakan oleh Pemilik.
- Laporan stok, barang masuk, barang keluar, dan status pengajuan dengan filter tanggal serta fungsi cetak browser.
- Kelola akun Admin/Pemilik oleh Admin.

Persetujuan pengajuan tidak menambah stok. Stok bertambah saat penerimaan barang dicatat pada menu **Barang Masuk**.

## Teknologi

- Python 3.12
- Flask
- SQLite
- HTML, CSS, Bootstrap 5.3.8
- Docker Desktop dan Docker Compose
- Git dan GitHub

Bootstrap 5.3.8 CSS disertakan di `app/static/vendor/`, sehingga halaman tidak bergantung pada CDN saat aplikasi berjalan.

## Persiapan lokal di Windows

Perintah berikut dijalankan dari folder proyek melalui PowerShell.

```powershell
cd "C:\Users\Lenovo\OneDrive\Documents\Codex\Proyek UAS RPL\Sistem Informasi Inventory AA & EL Shop"
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
Copy-Item .env.example .env
```

Buka `.env`, isi `SECRET_KEY` dengan nilai acak yang panjang. Nilai dapat dibuat dengan:

```powershell
python -c "import secrets; print(secrets.token_hex(32))"
```

Salin hasil perintah ke `.env`, kemudian siapkan database dan akun Admin pertama:

```powershell
flask --app app init-db
flask --app app bootstrap-admin
```

Perintah bootstrap meminta nama, username, dan kata sandi Admin secara interaktif. Tidak ada username atau kata sandi bawaan. Setelah akun dibuat, jalankan aplikasi:

```powershell
python run.py
```

Buka <http://127.0.0.1:5000/> di browser. Hentikan server dengan `Ctrl+C`.

Jika PowerShell menolak aktivasi virtual environment, jalankan sesi terminal dengan kebijakan yang mengizinkan skrip aktivasi atau gunakan Command Prompt:

```bat
.venv\Scripts\activate.bat
```

## Menjalankan dengan Docker Desktop

Pastikan Docker Desktop berjalan dan perintah `docker compose` tersedia. Dari folder proyek:

```powershell
Copy-Item .env.example .env
```

Isi `SECRET_KEY` di `.env` seperti pada langkah lokal. Bangun dan jalankan aplikasi:

```powershell
docker compose up --build -d
```

Buat akun Admin pertama pada database yang sama:

```powershell
docker compose run --rm -it web flask --app app bootstrap-admin
```

Buka <http://127.0.0.1:5000/>. Perintah Docker yang berguna:

```powershell
docker compose logs -f web
docker compose down
```

Database disimpan di `instance/inventory.sqlite3` dan dipasang sebagai volume Docker, sehingga data tetap ada setelah container dihentikan atau dibuat ulang. Folder `instance/` tidak dimasukkan ke Git.

Untuk menggunakan port host lain, ubah `PORT` pada `.env` (contoh `PORT=5001`), lalu akses port tersebut di browser. Port container tetap 5000.

## Inisialisasi dan data awal

- Tabel dibuat otomatis ketika aplikasi dimulai; `flask --app app init-db` dapat digunakan untuk memastikan skema tersedia.
- Buat satu akun Admin awal melalui `bootstrap-admin`. Admin selanjutnya dapat membuat akun Pemilik dan Admin dari menu **Kelola User**.
- Tambahkan supplier dan barang sesuai data usaha yang sebenarnya. Stok awal diisi pada saat barang dibuat berdasarkan pendataan fisik.
- Barang masuk memerlukan barang aktif dan supplier aktif. Barang keluar memerlukan stok yang cukup.
- Password disimpan sebagai hash. Jangan memasukkan data fiktif usaha ke laporan atau presentasi.

## Lokasi penting

```text
app/                  Kode Flask, skema SQLite, template, dan aset web
instance/             File database lokal (tidak untuk commit ke Git)
run.py                Titik masuk server lokal
Dockerfile            Image aplikasi

docker-compose.yml     Layanan lokal dan volume database
PROJECT_PLAN.md       Rencana pengerjaan dan batas sistem
```

## Troubleshooting

| Gejala | Penanganan |
|---|---|
| `flask` tidak dikenali | Pastikan `.venv` aktif dan dependensi terpasang; gunakan `python -m flask --app app init-db` sebagai pengganti. |
| Login selalu ditolak dan belum ada akun | Jalankan `flask --app app bootstrap-admin` (lokal) atau perintah `docker compose run` di atas. Tidak ada akun bawaan. |
| `SECRET_KEY` belum diatur | Isi `.env` dengan nilai acak. Kunci sementara memungkinkan sesi berjalan, tetapi sesi akan berubah saat aplikasi dimulai ulang. |
| Port 5000 sudah digunakan | Atur `PORT=5001` di `.env`, mulai ulang aplikasi, lalu buka `http://127.0.0.1:5001/`. |
| Pesan token/CSRF tidak valid | Muat ulang halaman dan kirim formulir kembali; sesi yang lama mungkin telah kedaluwarsa. |
| Kode barang atau username sudah dipakai | Gunakan nilai unik; pencocokan kode/username tidak membedakan huruf besar dan kecil. |
| Docker tidak dapat dihubungi | Buka Docker Desktop dan tunggu status siap, lalu ulangi perintah `docker compose`. |
| Database tidak terlihat setelah container dibuat ulang | Pastikan folder `instance/` berada di folder proyek dan volume tidak diubah; periksa log dengan `docker compose logs -f web`. |
| SQLite terkunci | Hentikan instance aplikasi/container duplikat dan gunakan satu instance lokal. Jangan menghapus file database saat masih dipakai. |

## Cadangan database

Hentikan aplikasi/container sebelum menyalin `instance/inventory.sqlite3` untuk cadangan. Simpan salinan di lokasi terpisah yang tidak disinkronkan ke repositori kode. Sebelum mengganti atau menginisialisasi ulang database yang berisi data, buat cadangan terlebih dahulu.

## Batasan tahap ini

Aplikasi disiapkan untuk dijalankan lokal. Data awal usaha, konfigurasi lingkungan, dan hasil uji Black Box/presentasi masih harus diisi/dilakukan. Bagian pengujian, screenshot implementasi, evaluasi, kesimpulan, dan saran laporan dilengkapi setelah Anda mencoba aplikasi.
