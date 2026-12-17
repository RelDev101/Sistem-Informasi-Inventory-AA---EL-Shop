from flask import Blueprint, g, render_template
from .auth import login_required
from .db import get_db

main_bp = Blueprint('main', __name__)


@main_bp.get('/')
@login_required
def dashboard():
    db = get_db()
    total_items = db.execute('SELECT COUNT(*) FROM barang WHERE aktif = 1').fetchone()[0]
    low_stock = db.execute(
        'SELECT id_barang, kode, nama, stok, stok_minimum, satuan FROM barang '
        'WHERE aktif = 1 AND stok <= stok_minimum ORDER BY nama LIMIT 8'
    ).fetchall()
    pending_count = db.execute(
        "SELECT COUNT(*) FROM pengajuan_pembelian WHERE status = 'Menunggu'"
    ).fetchone()[0]
    recent_in = db.execute(
        '''SELECT m.tanggal, b.nama AS barang, s.nama AS supplier, m.jumlah, b.satuan
           FROM barang_masuk m JOIN barang b ON b.id_barang=m.barang_id
           JOIN supplier s ON s.id_supplier=m.supplier_id ORDER BY m.id_barang_masuk DESC LIMIT 5'''
    ).fetchall()
    recent_out = db.execute(
        '''SELECT k.tanggal, b.nama AS barang, k.jumlah, b.satuan
           FROM barang_keluar k JOIN barang b ON b.id_barang=k.barang_id
           ORDER BY k.id_barang_keluar DESC LIMIT 5'''
    ).fetchall()
    return render_template('dashboard.html', total_items=total_items, low_stock=low_stock,
                           pending_count=pending_count, recent_in=recent_in,
                           recent_out=recent_out, role=g.user['role'])
