PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS users (
    id_user INTEGER PRIMARY KEY AUTOINCREMENT,
    nama TEXT NOT NULL,
    username TEXT NOT NULL COLLATE NOCASE UNIQUE,
    password_hash TEXT NOT NULL,
    role TEXT NOT NULL CHECK (role IN ('Admin', 'Pemilik')),
    aktif INTEGER NOT NULL DEFAULT 1 CHECK (aktif IN (0, 1))
);
CREATE TABLE IF NOT EXISTS barang (
    id_barang INTEGER PRIMARY KEY AUTOINCREMENT,
    kode TEXT NOT NULL COLLATE NOCASE UNIQUE,
    nama TEXT NOT NULL,
    kategori TEXT NOT NULL,
    satuan TEXT NOT NULL,
    harga_beli NUMERIC NOT NULL DEFAULT 0 CHECK (harga_beli >= 0),
    harga_jual NUMERIC NOT NULL DEFAULT 0 CHECK (harga_jual >= 0),
    stok INTEGER NOT NULL DEFAULT 0 CHECK (stok >= 0),
    stok_minimum INTEGER NOT NULL DEFAULT 0 CHECK (stok_minimum >= 0),
    aktif INTEGER NOT NULL DEFAULT 1 CHECK (aktif IN (0, 1))
);
CREATE TABLE IF NOT EXISTS supplier (
    id_supplier INTEGER PRIMARY KEY AUTOINCREMENT,
    nama TEXT NOT NULL,
    kontak TEXT NOT NULL DEFAULT '',
    alamat TEXT NOT NULL DEFAULT '',
    aktif INTEGER NOT NULL DEFAULT 1 CHECK (aktif IN (0, 1))
);
CREATE TABLE IF NOT EXISTS barang_masuk (
    id_barang_masuk INTEGER PRIMARY KEY AUTOINCREMENT,
    tanggal TEXT NOT NULL,
    barang_id INTEGER NOT NULL REFERENCES barang(id_barang) ON DELETE RESTRICT,
    supplier_id INTEGER NOT NULL REFERENCES supplier(id_supplier) ON DELETE RESTRICT,
    jumlah INTEGER NOT NULL CHECK (jumlah > 0),
    user_id INTEGER NOT NULL REFERENCES users(id_user) ON DELETE RESTRICT,
    harga_beli NUMERIC CHECK (harga_beli IS NULL OR harga_beli >= 0),
    catatan TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS barang_keluar (
    id_barang_keluar INTEGER PRIMARY KEY AUTOINCREMENT,
    tanggal TEXT NOT NULL,
    barang_id INTEGER NOT NULL REFERENCES barang(id_barang) ON DELETE RESTRICT,
    jumlah INTEGER NOT NULL CHECK (jumlah > 0),
    user_id INTEGER NOT NULL REFERENCES users(id_user) ON DELETE RESTRICT,
    tujuan TEXT,
    catatan TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS pengajuan_pembelian (
    id_pengajuan INTEGER PRIMARY KEY AUTOINCREMENT,
    tanggal TEXT NOT NULL,
    pengaju_id INTEGER NOT NULL REFERENCES users(id_user) ON DELETE RESTRICT,
    status TEXT NOT NULL DEFAULT 'Menunggu' CHECK (status IN ('Menunggu', 'Disetujui', 'Ditolak')),
    pemutus_id INTEGER REFERENCES users(id_user) ON DELETE RESTRICT,
    waktu_keputusan TEXT,
    catatan TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS detail_pengajuan (
    id_detail INTEGER PRIMARY KEY AUTOINCREMENT,
    pengajuan_id INTEGER NOT NULL REFERENCES pengajuan_pembelian(id_pengajuan) ON DELETE CASCADE,
    barang_id INTEGER NOT NULL REFERENCES barang(id_barang) ON DELETE RESTRICT,
    jumlah INTEGER NOT NULL CHECK (jumlah > 0),
    UNIQUE (pengajuan_id, barang_id)
);
CREATE INDEX IF NOT EXISTS idx_barang_masuk_tanggal ON barang_masuk(tanggal);
CREATE INDEX IF NOT EXISTS idx_barang_keluar_tanggal ON barang_keluar(tanggal);
CREATE INDEX IF NOT EXISTS idx_pengajuan_status_tanggal ON pengajuan_pembelian(status, tanggal);
CREATE INDEX IF NOT EXISTS idx_detail_barang ON detail_pengajuan(barang_id);
