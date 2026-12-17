# PROJECT PLAN — Sistem Informasi Inventory AA & EL Shop

**Status:** Kode tahap 1–7 sudah disiapkan; aplikasi belum dijalankan atau diuji. Tahap 8 menunggu uji/presentasi oleh pengguna.  
**Terakhir diperiksa:** 17 Desember 2026  
**Acuan utama:** `../File Laporan/LAPORAN FINAL PROJECT RPL AA EL SHOP.docx`

## 1. Tujuan dan batas proyek

Membangun aplikasi inventory berbasis web untuk AA & EL Shop, berjalan lokal melalui `localhost`. Implementasi mengikuti kebutuhan fungsional dan diagram UML pada laporan RPL. Pengembangan UI/UX sebagai artefak terpisah tidak termasuk prioritas proyek; halaman aplikasi dibuat sebagai bagian dari implementasi.

### Termasuk dalam lingkup

- Autentikasi dan pembatasan hak akses Admin/Pemilik.
- Pengelolaan barang dan supplier.
- Pencatatan barang masuk dan barang keluar serta pembaruan stok.
- Dashboard dan monitoring stok serta riwayat transaksi.
- Pengajuan pembelian oleh Admin dan keputusan setuju/tolak oleh Pemilik.
- Laporan inventory dengan filter periode dan fungsi cetak melalui browser.
- Pengelolaan akun pengguna oleh Admin.
- Docker Desktop, SQLite lokal, Git dan GitHub.

### Di luar lingkup

- Deployment ke internet atau layanan cloud.
- Peran selain Admin dan Pemilik.
- Penjualan/POS, pembayaran, akuntansi, pemesanan langsung ke supplier, multi-cabang, barcode, dan integrasi eksternal.
- Penambahan stok otomatis ketika pengajuan pembelian disetujui. Stok bertambah hanya melalui transaksi Barang Masuk.
- Penghapusan fisik barang/supplier yang sudah direferensikan transaksi.
- Mockup UI/UX terpisah dari aplikasi.

## 2. Aktor dan hak akses

| Fungsi | Admin | Pemilik |
|---|---|---|
| Login, logout, dashboard | Akses | Akses |
| Data barang dan supplier | Tambah, ubah, lihat, nonaktifkan | Lihat |
| Barang masuk/keluar | Catat transaksi dan lihat riwayat | Lihat riwayat |
| Monitoring stok | Lihat | Lihat |
| Pengajuan pembelian | Buat dan lihat | Lihat |
| Keputusan pengajuan | Tidak berwenang | Setujui/tolak pengajuan berstatus Menunggu |
| Laporan | Lihat dan cetak | Lihat dan cetak |
| Akun pengguna | Kelola akun Admin/Pemilik | Tidak berwenang |

Pemeriksaan peran harus dilakukan pada backend untuk setiap route/fungsi terlindungi. Menyembunyikan menu pada tampilan saja tidak cukup. Supplier merupakan data referensi, bukan aktor aplikasi.

## 3. Baseline use case

Kebutuhan KF-01–KF-11 di BAB III dipetakan ke sepuluh use case berikut. Pembaruan stok merupakan bagian dari transaksi masuk/keluar (include), sedangkan cetak merupakan pilihan pada laporan (extend), bukan menu transaksi terpisah.

| Use case | Cakupan implementasi | Dasar |
|---|---|---|
| UC-01 Autentikasi | Login, validasi akun aktif, arahkan ke dashboard menurut peran, logout dan akhiri sesi | KF-01, KF-11 |
| UC-02 Kelola Barang | CRUD terbatas; kode unik; nonaktifkan sebagai penghapusan terkendali; Pemilik hanya baca | KF-02 |
| UC-03 Kelola Supplier | Kelola dan lihat data; nonaktifkan data yang telah dipakai, tanpa menghapus riwayat | KF-03 |
| UC-04 Barang Masuk | Validasi barang/supplier/jumlah; simpan transaksi dan tambah stok dalam satu transaksi database | KF-04 |
| UC-05 Barang Keluar | Validasi barang aktif dan jumlah tersedia; simpan transaksi dan kurangi stok secara atomik; cegah stok negatif | KF-05 |
| UC-06 Monitoring | Dashboard, ringkasan stok, status terhadap stok minimum, dan riwayat baca-saja | KF-06 |
| UC-07 Pengajuan Pembelian | Admin membuat pengajuan berisi satu atau lebih detail; status awal Menunggu; Pemilik melihat; pengajuan final hanya baca | KF-07 |
| UC-08 Verifikasi Pembelian | Pemilik memutus pengajuan Menunggu; simpan pemutus, waktu, keputusan, catatan; cegah keputusan ulang | KF-08 |
| UC-09 Laporan | Pilih jenis/periode, validasi rentang tanggal, tampilkan hasil dan panggil print browser | KF-09 |
| UC-10 Kelola Akun | Admin membuat, mengubah, reset password, dan menonaktifkan akun; username unik | KF-10 |

## 4. Arsitektur dan teknologi

Alur utama: **Browser → Flask → validasi dan aturan bisnis → SQLite → respons HTML**. Aplikasi dijalankan lokal dengan Docker Desktop dan file SQLite pada volume persisten. Kode dikelola dengan Git dan GitHub.

| Area | Teknologi | Tanggung jawab |
|---|---|---|
| Bahasa/backend | Python, Flask | Route, sesi, otorisasi, validasi, aturan proses |
| Database | SQLite | Penyimpanan relasional lokal dan transaksi stok |
| Tampilan | HTML, CSS, Bootstrap | Template halaman dan form sesuai peran |
| Runtime lokal | Docker Desktop, browser, localhost | Menjalankan aplikasi tanpa deployment eksternal |
| Version control | Git, GitHub | Riwayat perubahan dan kolaborasi kode |

Struktur awal yang disarankan tetap sederhana:

```text
app/
  __init__.py
  db.py
  auth.py
  users.py
  inventory.py
  procurement.py
  reports.py
  schema.sql
  templates/
  static/
instance/
tests/
Dockerfile
requirements.txt
README.md
```

File database ditempatkan di `instance/` dan dipasang sebagai volume Docker. Kredensial awal Admin dibuat melalui proses bootstrap satu kali yang aman (misalnya perintah CLI atau variabel lingkungan); jangan menanam password tetap di source code.

## 5. Model data implementasi

Gunakan Class Diagram/ERD BAB IV sebagai acuan struktur; `Laporan` adalah layanan/query, bukan tabel transaksi.

| Tabel | Kolom inti dan aturan |
|---|---|
| `users` | `id_user` PK, nama, `username` unik, `password_hash`, `role` (Admin/Pemilik), `aktif` |
| `barang` | `id_barang` PK, kode unik, nama, kategori, satuan, `harga_beli`, `harga_jual`, stok, stok minimum, aktif |
| `supplier` | `id_supplier` PK, nama, kontak, alamat, aktif |
| `barang_masuk` | ID PK, tanggal, barang FK, supplier FK, jumlah positif, user pencatat FK, harga beli transaksi opsional, catatan |
| `barang_keluar` | ID PK, tanggal, barang FK, jumlah positif, user pencatat FK, tujuan opsional, catatan |
| `pengajuan_pembelian` | ID PK, tanggal, pengaju FK, status, pemutus FK nullable, waktu keputusan nullable, catatan |
| `detail_pengajuan` | ID PK, pengajuan FK, barang FK, jumlah positif |

Relasi yang harus dipertahankan:

- Satu User dapat mencatat banyak transaksi masuk/keluar dan membuat banyak pengajuan; satu keputusan memiliki paling banyak satu pemutus.
- Satu Supplier terkait dengan banyak transaksi masuk; satu transaksi masuk menunjuk satu Supplier.
- Satu Barang dapat muncul pada banyak transaksi masuk/keluar dan detail pengajuan.
- Satu Pengajuan memiliki minimal satu DetailPengajuan; setiap detail menunjuk satu Barang.
- Aktif/nonaktif memakai status pada master. Jangan menghapus fisik record yang telah direferensikan.
- Pengajuan berstatus `Menunggu`, `Disetujui`, atau `Ditolak`. Keputusan hanya boleh dibuat satu kali dari status Menunggu.
- Semua tabel transaksi memakai foreign key; aktifkan pemeriksaan foreign key SQLite.

### Aturan stok dan data

1. Barang keluar tidak boleh membuat stok kurang dari nol.
2. Simpan transaksi dan pembaruan stok secara atomik; jika salah satunya gagal, batalkan keduanya.
3. Pengajuan/keputusan pembelian tidak mengubah stok. Barang diterima melalui UC-04.
4. Stok minimum dibaca dari data setiap barang; nilai aktual diisi dari data usaha, bukan ditebak.
5. Stok awal dicatat saat pendataan awal barang berdasarkan kondisi fisik. Perlu dipastikan apakah pencatatan saldo awal cukup atau harus memiliki jejak transaksi pembuka sebelum data nyata dimasukkan.
6. `harga_beli` pada master Barang dibedakan dari harga beli transaksi masuk yang opsional (snapshot), sesuai Class Diagram. `tujuan` barang keluar juga opsional.
7. Password hanya disimpan sebagai hash. Password tidak ditampilkan dalam daftar akun maupun laporan.

## 6. Tahapan pengerjaan

### Tahap 1 — Inisialisasi proyek

- [x] Buat virtual environment lokal `.venv` dan pasang dependensi dari `requirements.txt`.
- [x] Buat factory Flask, konfigurasi lokal, `README.md`, `requirements.txt`, dan struktur folder.
- [x] Siapkan Dockerfile dan volume untuk SQLite.
- [x] Inisialisasi Git lokal. Remote GitHub belum dikonfigurasi; repositori lokal sudah siap.
- **Belum diverifikasi:** pengguna perlu menjalankan aplikasi dan memastikan database tetap ada setelah container dijalankan ulang.

### Tahap 2 — Database dan bootstrap Admin

- [x] Buat tujuh tabel inti dan kunci/indeks sesuai model data.
- [x] Aktifkan `PRAGMA foreign_keys=ON` pada koneksi SQLite.
- [x] Buat proses bootstrap Admin tanpa kredensial hard-coded.
- **Belum diverifikasi:** jalankan inisialisasi skema dan proses bootstrap pada lingkungan pengguna.

### Tahap 3 — Autentikasi dan pembatasan akses

- [x] Implementasikan login/logout, sesi, hash password, dan penolakan akun nonaktif.
- [x] Terapkan pemeriksaan peran pada route Admin, Pemilik, dan fungsi bersama.
- [x] Implementasikan kelola/reset/nonaktifkan akun oleh Admin.
- **Belum diverifikasi:** periksa skenario hak akses pada browser sebelum presentasi.

### Tahap 4 — Data barang dan supplier

- [x] Implementasikan daftar, detail, tambah, ubah, nonaktifkan barang.
- [x] Implementasikan daftar, detail, tambah, ubah, nonaktifkan supplier.
- [x] Tambahkan validasi kode/username unik, data wajib, status aktif, dan relasi historis.
- **Belum diverifikasi:** periksa form dan riwayat menggunakan data uji.

### Tahap 5 — Transaksi dan monitoring stok

- [x] Implementasikan Barang Masuk dengan referensi valid, jumlah positif, dan pembaruan stok.
- [x] Implementasikan Barang Keluar dengan pemeriksaan stok dan jumlah positif.
- [x] Gunakan transaksi database untuk rollback jika penyimpanan/pembaruan gagal.
- [x] Implementasikan dashboard/monitoring stok minimum dan riwayat untuk kedua role.
- **Belum diverifikasi:** jalankan uji transaksi dan rollback sebelum menyatakan saldo benar.

### Tahap 6 — Pengajuan dan verifikasi pembelian

- [x] Implementasikan pengajuan satu/lebih detail dengan status awal Menunggu.
- [x] Implementasikan keputusan Pemilik beserta waktu, identitas, dan catatan.
- [x] Batasi pengajuan final menjadi baca-saja dan tolak keputusan ulang.
- **Belum diverifikasi:** periksa keputusan satu kali dan saldo sebelum/sesudah.

### Tahap 7 — Laporan dan tampilan aplikasi

- [x] Buat halaman login dan dashboard Admin/Pemilik.
- [x] Buat halaman data, transaksi, monitoring, pengajuan, laporan, dan akun dengan hak akses.
- [x] Implementasikan laporan stok, transaksi, pengajuan, filter tanggal, dan cetak browser.
- **Belum diverifikasi:** periksa tampilan, hak akses, filter, dan cetak melalui browser.

### Tahap 8 — Uji Black Box dan persiapan presentasi

- [ ] Jalankan skenario uji di bagian 7; isi hasil aktual, status, dan bukti.
- [ ] Perbaiki kegagalan dan uji ulang.
- [ ] Rekam screenshot aplikasi yang benar-benar berjalan untuk melengkapi BAB VI.
- [ ] Perbarui kesimpulan/saran BAB VIII berdasarkan implementasi dan pengujian aktual.
- **Selesai bila:** status pengujian didukung bukti; fitur belum diuji tetap ditandai belum diuji.

## 7. Skenario uji penerimaan

| ID | Skenario demo | Keluaran yang diharapkan |
|---|---|---|
| T-01 | Login Admin/Pemilik, login salah, Pemilik mencoba transaksi, Admin mengelola akun | Dashboard sesuai role; akses tidak berwenang ditolak; akun/username divalidasi |
| T-02 | Admin mengelola barang/supplier dan mencatat barang masuk/keluar; Pemilik melihat data | Master tersimpan; stok berubah sesuai transaksi; stok keluar berlebih ditolak; Pemilik hanya baca |
| T-03 | Admin membuat pengajuan; Pemilik menyetujui atau menolak | Status dan keputusan tercatat; keputusan tidak dapat diulang; stok tidak berubah |
| T-04 | Kedua role melihat monitoring dan laporan berfilter lalu mencetak | Informasi mengikuti data/periode yang dipilih dan dapat dicetak |

Kolom hasil aktual dan status baru diisi setelah aplikasi selesai diuji atau didemonstrasikan.

## 8. Asumsi dan hal yang perlu dikonfirmasi

Hal berikut tidak menghalangi pembuatan kerangka dan alur inti. Konfirmasikan sebelum memasukkan data nyata atau menetapkan hasil laporan akhir:

- Data barang, supplier, saldo awal, harga, dan stok minimum diisi dari kondisi AA & EL Shop yang sebenarnya.
- Field harga beli pada transaksi masuk dan tujuan barang keluar bersifat opsional, sesuai tanda opsional pada Class Diagram.
- Tipe penyimpanan harga (Rupiah bilangan bulat atau desimal) ditetapkan sebelum skema final dibuat dan dicatat konsisten.
- Jenis laporan minimum yang akan didemonstrasikan: ringkasan stok dan riwayat masuk/keluar; rincian tambahan dikonfirmasi dari kebutuhan presentasi.
- Cara bootstrap akun Admin pertama disepakati dan tidak memakai password bawaan tetap.
- Port localhost dan lokasi volume database disesuaikan dengan lingkungan Docker Desktop yang digunakan.
- Tidak ada fitur koreksi stok, retur, pemesanan langsung, atau audit log cetak di luar alur yang disetujui dalam laporan.

## 9. Risiko dan cara mengendalikan

| Risiko | Pengendalian |
|---|---|
| Perbedaan hak akses pada menu dan route | Role-check backend untuk setiap tindakan terlindungi; uji akses Pemilik secara langsung |
| Saldo stok tidak cocok dengan transaksi | Perbarui transaksi dan stok secara atomik; validasi dan uji rollback |
| Riwayat rusak akibat penghapusan master | Nonaktifkan record; gunakan foreign key dan hindari cascade delete transaksi |
| Status pengajuan diputus berulang | Transisi status hanya dari Menunggu; simpan pemutus/waktu; tolak keputusan kedua |
| Data nyata belum lengkap | Gunakan data uji anonim selama pengembangan; jangan mengarang data observasi atau usaha |
| Database hilang saat container dibuat ulang | Simpan file SQLite di volume persisten dan dokumentasikan lokasi backup |
