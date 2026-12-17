from datetime import date, datetime, timedelta, timezone
from flask import Blueprint, flash, render_template, request
from .auth import login_required
from .db import get_db

reports_bp = Blueprint('reports', __name__)
JAKARTA_TZ = timezone(timedelta(hours=7))
REPORT_TYPES = {
    'stok': 'Ringkasan Stok Saat Ini',
    'barang_masuk': 'Riwayat Barang Masuk',
    'barang_keluar': 'Riwayat Barang Keluar',
    'pengajuan': 'Status Pengajuan Pembelian',
}


def _period():
    today = datetime.now(JAKARTA_TZ).date()
    start_default = today.replace(day=1).isoformat()
    start = request.args.get('mulai', start_default)
    end = request.args.get('sampai', today.isoformat())
    try:
        start_date = date.fromisoformat(start)
        end_date = date.fromisoformat(end)
    except ValueError:
        raise ValueError('Tanggal laporan tidak valid.')
    if start_date > end_date:
        raise ValueError('Tanggal mulai tidak boleh melewati tanggal akhir.')
    return start_date.isoformat(), end_date.isoformat()


@reports_bp.get('/laporan')
@login_required
def report_view():
    kind = request.args.get('jenis', 'stok')
    if kind not in REPORT_TYPES:
        kind = 'stok'
        flash('Jenis laporan tidak dikenal; ringkasan stok ditampilkan.', 'warning')
    try:
        start, end = _period()
    except ValueError as exc:
        flash(str(exc), 'danger')
        today = datetime.now(JAKARTA_TZ).date()
        start = today.replace(day=1).isoformat()
        end = today.isoformat()
    db = get_db()
    headers = []
    rows = []
    if kind == 'stok':
        headers = ['Kode', 'Nama Barang', 'Kategori', 'Stok', 'Stok Minimum', 'Kondisi']
        data = db.execute(
            '''SELECT kode,nama,kategori,stok,stok_minimum,
                      CASE WHEN stok<=stok_minimum THEN 'Perlu diperiksa' ELSE 'Aman' END AS kondisi
               FROM barang WHERE aktif=1 ORDER BY nama'''
        ).fetchall()
        rows = [[r['kode'], r['nama'], r['kategori'], r['stok'], r['stok_minimum'], r['kondisi']] for r in data]
        period_label = 'Posisi saat ini; filter tanggal tidak diterapkan pada saldo berjalan'
    elif kind == 'barang_masuk':
        headers = ['Tanggal', 'Kode', 'Barang', 'Supplier', 'Jumlah', 'Satuan', 'Pencatat', 'Harga Beli']
        data = db.execute(
            '''SELECT m.tanggal,b.kode,b.nama,s.nama AS supplier,m.jumlah,b.satuan,u.nama AS pencatat,m.harga_beli
               FROM barang_masuk m JOIN barang b ON b.id_barang=m.barang_id
               JOIN supplier s ON s.id_supplier=m.supplier_id JOIN users u ON u.id_user=m.user_id
               WHERE m.tanggal BETWEEN ? AND ? ORDER BY m.tanggal,m.id_barang_masuk''', (start, end)
        ).fetchall()
        rows = [[r['tanggal'],r['kode'],r['nama'],r['supplier'],r['jumlah'],r['satuan'],r['pencatat'],r['harga_beli'] if r['harga_beli'] is not None else '-'] for r in data]
        period_label = f'{start} sampai {end}'
    elif kind == 'barang_keluar':
        headers = ['Tanggal', 'Kode', 'Barang', 'Jumlah', 'Satuan', 'Tujuan', 'Pencatat']
        data = db.execute(
            '''SELECT k.tanggal,b.kode,b.nama,k.jumlah,b.satuan,k.tujuan,u.nama AS pencatat
               FROM barang_keluar k JOIN barang b ON b.id_barang=k.barang_id
               JOIN users u ON u.id_user=k.user_id WHERE k.tanggal BETWEEN ? AND ?
               ORDER BY k.tanggal,k.id_barang_keluar''', (start, end)
        ).fetchall()
        rows = [[r['tanggal'],r['kode'],r['nama'],r['jumlah'],r['satuan'],r['tujuan'] or '-',r['pencatat']] for r in data]
        period_label = f'{start} sampai {end}'
    else:
        headers = ['Tanggal', 'Nomor', 'Pengaju', 'Barang', 'Total Jumlah', 'Status', 'Pemutus']
        data = db.execute(
            '''SELECT p.id_pengajuan,p.tanggal,creator.nama AS pengaju,p.status,reviewer.nama AS pemutus,
                      GROUP_CONCAT(b.nama || ' (' || d.jumlah || ' ' || b.satuan || ')', ', ') AS barang,
                      COALESCE(SUM(d.jumlah),0) AS total
               FROM pengajuan_pembelian p JOIN users creator ON creator.id_user=p.pengaju_id
               LEFT JOIN users reviewer ON reviewer.id_user=p.pemutus_id
               LEFT JOIN detail_pengajuan d ON d.pengajuan_id=p.id_pengajuan
               LEFT JOIN barang b ON b.id_barang=d.barang_id
               WHERE p.tanggal BETWEEN ? AND ? GROUP BY p.id_pengajuan
               ORDER BY p.tanggal,p.id_pengajuan''', (start, end)
        ).fetchall()
        rows = [[r['tanggal'],f"PB-{r['id_pengajuan']:04d}",r['pengaju'],r['barang'] or '-',r['total'],r['status'],r['pemutus'] or '-'] for r in data]
        period_label = f'{start} sampai {end}'
    return render_template('report.html', report_types=REPORT_TYPES, kind=kind,
                           title=REPORT_TYPES[kind], start=start, end=end,
                           period_label=period_label, headers=headers, rows=rows)
