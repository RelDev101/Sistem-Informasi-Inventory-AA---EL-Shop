import sqlite3
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal, InvalidOperation
from flask import Blueprint, abort, flash, g, redirect, render_template, request, url_for
from .auth import login_required, role_required
from .db import get_db

inventory_bp = Blueprint('inventory', __name__)
JAKARTA_TZ = timezone(timedelta(hours=7))

def _today():
    return datetime.now(JAKARTA_TZ).date()


def _positive_int(value, label, allow_zero=False):
    try:
        result = int(value)
    except (TypeError, ValueError):
        raise ValueError(label + ' harus berupa bilangan bulat.')
    if result < (0 if allow_zero else 1):
        raise ValueError(label + (' tidak boleh negatif.' if allow_zero else ' harus lebih dari nol.'))
    return result


def _money(value, label, allow_blank=False):
    if allow_blank and not str(value or '').strip():
        return None
    try:
        result = Decimal(str(value).strip())
    except (InvalidOperation, ValueError):
        raise ValueError(label + ' harus berupa angka.')
    if not result.is_finite() or result < 0:
        raise ValueError(label + ' tidak boleh negatif.')
    return str(result)


def _valid_date(value):
    try:
        return date.fromisoformat(value).isoformat()
    except (TypeError, ValueError):
        raise ValueError('Tanggal tidak valid.')


def _active_options(db):
    items = db.execute('SELECT id_barang, kode, nama, satuan, stok FROM barang WHERE aktif=1 ORDER BY nama').fetchall()
    suppliers = db.execute('SELECT id_supplier, nama FROM supplier WHERE aktif=1 ORDER BY nama').fetchall()
    return items, suppliers


@inventory_bp.get('/barang')
@login_required
def items_list():
    db = get_db()
    query = request.args.get('q', '').strip()
    include_inactive = request.args.get('semua') == '1' and g.user['role'] == 'Admin'
    condition = '' if include_inactive else 'AND aktif=1'
    rows = db.execute(
        f'''SELECT id_barang, kode, nama, kategori, satuan, harga_beli, harga_jual,
                   stok, stok_minimum, aktif
            FROM barang WHERE (kode LIKE ? OR nama LIKE ? OR kategori LIKE ?) {condition}
            ORDER BY nama''',
        (f'%{query}%', f'%{query}%', f'%{query}%'),
    ).fetchall()
    return render_template('barang_list.html', barang=rows, query=query, include_inactive=include_inactive)


@inventory_bp.get('/barang/<int:item_id>')
@login_required
def item_detail(item_id):
    item = get_db().execute('SELECT * FROM barang WHERE id_barang=?', (item_id,)).fetchone()
    if item is None:
        abort(404)
    return render_template('barang_detail.html', barang=item)


@inventory_bp.route('/barang/baru', methods=['GET', 'POST'])
@role_required('Admin')
def item_new():
    if request.method == 'POST':
        try:
            kode = request.form.get('kode', '').strip()
            nama = request.form.get('nama', '').strip()
            kategori = request.form.get('kategori', '').strip()
            satuan = request.form.get('satuan', '').strip()
            if not all((kode, nama, kategori, satuan)):
                raise ValueError('Kode, nama, kategori, dan satuan wajib diisi.')
            stok_awal = _positive_int(request.form.get('stok_awal', '0') or '0', 'Stok awal', allow_zero=True)
            stok_minimum = _positive_int(request.form.get('stok_minimum', '0') or '0', 'Stok minimum', allow_zero=True)
            harga_beli = _money(request.form.get('harga_beli', '0') or '0', 'Harga beli')
            harga_jual = _money(request.form.get('harga_jual', '0') or '0', 'Harga jual')
            get_db().execute(
                '''INSERT INTO barang(kode,nama,kategori,satuan,harga_beli,harga_jual,stok,stok_minimum)
                   VALUES(?,?,?,?,?,?,?,?)''',
                (kode, nama, kategori, satuan, harga_beli, harga_jual, stok_awal, stok_minimum),
            )
            flash('Barang berhasil ditambahkan.', 'success')
            return redirect(url_for('inventory.items_list'))
        except ValueError as exc:
            flash(str(exc), 'danger')
        except sqlite3.IntegrityError:
            flash('Kode barang sudah digunakan.', 'danger')
    return render_template('barang_form.html', barang=None)


@inventory_bp.route('/barang/<int:item_id>/ubah', methods=['GET', 'POST'])
@role_required('Admin')
def item_edit(item_id):
    db = get_db()
    item = db.execute('SELECT * FROM barang WHERE id_barang=?', (item_id,)).fetchone()
    if item is None:
        abort(404)
    if request.method == 'POST':
        try:
            kode = request.form.get('kode', '').strip()
            nama = request.form.get('nama', '').strip()
            kategori = request.form.get('kategori', '').strip()
            satuan = request.form.get('satuan', '').strip()
            if not all((kode, nama, kategori, satuan)):
                raise ValueError('Kode, nama, kategori, dan satuan wajib diisi.')
            stok_minimum = _positive_int(request.form.get('stok_minimum', '0') or '0', 'Stok minimum', allow_zero=True)
            harga_beli = _money(request.form.get('harga_beli', '0') or '0', 'Harga beli')
            harga_jual = _money(request.form.get('harga_jual', '0') or '0', 'Harga jual')
            db.execute('''UPDATE barang SET kode=?,nama=?,kategori=?,satuan=?,harga_beli=?,harga_jual=?,stok_minimum=?
                          WHERE id_barang=?''',
                       (kode, nama, kategori, satuan, harga_beli, harga_jual, stok_minimum, item_id))
            flash('Data barang berhasil diperbarui. Saldo stok tidak diubah melalui form master.', 'success')
            return redirect(url_for('inventory.items_list'))
        except ValueError as exc:
            flash(str(exc), 'danger')
        except sqlite3.IntegrityError:
            flash('Kode barang sudah digunakan.', 'danger')
        item = db.execute('SELECT * FROM barang WHERE id_barang=?', (item_id,)).fetchone()
    return render_template('barang_form.html', barang=item)


@inventory_bp.post('/barang/<int:item_id>/toggle')
@role_required('Admin')
def item_toggle(item_id):
    db = get_db()
    item = db.execute('SELECT id_barang,aktif FROM barang WHERE id_barang=?', (item_id,)).fetchone()
    if item is None:
        abort(404)
    db.execute('UPDATE barang SET aktif=? WHERE id_barang=?', (0 if item['aktif'] else 1, item_id))
    flash('Status barang diperbarui. Riwayat transaksi tetap tersimpan.', 'success')
    return redirect(url_for('inventory.items_list', semua=1))


@inventory_bp.get('/supplier')
@login_required
def suppliers_list():
    db = get_db()
    query = request.args.get('q', '').strip()
    include_inactive = request.args.get('semua') == '1' and g.user['role'] == 'Admin'
    condition = '' if include_inactive else 'AND aktif=1'
    rows = db.execute(
        f'''SELECT id_supplier,nama,kontak,alamat,aktif FROM supplier
            WHERE (nama LIKE ? OR kontak LIKE ? OR alamat LIKE ?) {condition} ORDER BY nama''',
        (f'%{query}%', f'%{query}%', f'%{query}%'),
    ).fetchall()
    return render_template('supplier_list.html', suppliers=rows, query=query, include_inactive=include_inactive)


@inventory_bp.get('/supplier/<int:supplier_id>')
@login_required
def supplier_detail(supplier_id):
    supplier = get_db().execute('SELECT * FROM supplier WHERE id_supplier=?', (supplier_id,)).fetchone()
    if supplier is None:
        abort(404)
    return render_template('supplier_detail.html', supplier=supplier)


@inventory_bp.route('/supplier/baru', methods=['GET', 'POST'])
@role_required('Admin')
def supplier_new():
    if request.method == 'POST':
        nama = request.form.get('nama', '').strip()
        if not nama:
            flash('Nama supplier wajib diisi.', 'danger')
        else:
            get_db().execute('INSERT INTO supplier(nama,kontak,alamat) VALUES(?,?,?)',
                             (nama, request.form.get('kontak', '').strip(), request.form.get('alamat', '').strip()))
            flash('Supplier berhasil ditambahkan.', 'success')
            return redirect(url_for('inventory.suppliers_list'))
    return render_template('supplier_form.html', supplier=None)


@inventory_bp.route('/supplier/<int:supplier_id>/ubah', methods=['GET', 'POST'])
@role_required('Admin')
def supplier_edit(supplier_id):
    db = get_db()
    supplier = db.execute('SELECT * FROM supplier WHERE id_supplier=?', (supplier_id,)).fetchone()
    if supplier is None:
        abort(404)
    if request.method == 'POST':
        nama = request.form.get('nama', '').strip()
        if not nama:
            flash('Nama supplier wajib diisi.', 'danger')
        else:
            db.execute('UPDATE supplier SET nama=?,kontak=?,alamat=? WHERE id_supplier=?',
                       (nama, request.form.get('kontak', '').strip(), request.form.get('alamat', '').strip(), supplier_id))
            flash('Supplier berhasil diperbarui.', 'success')
            return redirect(url_for('inventory.suppliers_list'))
        supplier = db.execute('SELECT * FROM supplier WHERE id_supplier=?', (supplier_id,)).fetchone()
    return render_template('supplier_form.html', supplier=supplier)


@inventory_bp.post('/supplier/<int:supplier_id>/toggle')
@role_required('Admin')
def supplier_toggle(supplier_id):
    db = get_db()
    supplier = db.execute('SELECT id_supplier,aktif FROM supplier WHERE id_supplier=?', (supplier_id,)).fetchone()
    if supplier is None:
        abort(404)
    db.execute('UPDATE supplier SET aktif=? WHERE id_supplier=?', (0 if supplier['aktif'] else 1, supplier_id))
    flash('Status supplier diperbarui; riwayat transaksi tetap tersimpan.', 'success')
    return redirect(url_for('inventory.suppliers_list', semua=1))


@inventory_bp.get('/monitoring')
@login_required
def monitoring():
    rows = get_db().execute(
        '''SELECT id_barang,kode,nama,kategori,satuan,stok,stok_minimum,aktif,
                  CASE WHEN stok <= stok_minimum THEN 1 ELSE 0 END AS perlu_beli
           FROM barang WHERE aktif=1 ORDER BY perlu_beli DESC,nama'''
    ).fetchall()
    return render_template('monitoring.html', barang=rows)


@inventory_bp.get('/barang-masuk')
@login_required
def incoming_list():
    rows = get_db().execute(
        '''SELECT m.id_barang_masuk,m.tanggal,b.nama AS barang,b.kode,s.nama AS supplier,
                  m.jumlah,b.satuan,m.harga_beli,u.nama AS pencatat
           FROM barang_masuk m JOIN barang b ON b.id_barang=m.barang_id
           JOIN supplier s ON s.id_supplier=m.supplier_id JOIN users u ON u.id_user=m.user_id
           ORDER BY m.tanggal DESC,m.id_barang_masuk DESC'''
    ).fetchall()
    return render_template('movement_list.html', rows=rows, kind='masuk')


@inventory_bp.route('/barang-masuk/baru', methods=['GET', 'POST'])
@role_required('Admin')
def incoming_new():
    db = get_db()
    items, suppliers = _active_options(db)
    if request.method == 'POST':
        try:
            item_id = _positive_int(request.form.get('barang_id'), 'Barang')
            supplier_id = _positive_int(request.form.get('supplier_id'), 'Supplier')
            qty = _positive_int(request.form.get('jumlah'), 'Jumlah')
            trans_date = _valid_date(request.form.get('tanggal', ''))
            unit_price = _money(request.form.get('harga_beli', ''), 'Harga beli', allow_blank=True)
            note = request.form.get('catatan', '').strip()
            db.execute('BEGIN IMMEDIATE')
            item = db.execute('SELECT id_barang FROM barang WHERE id_barang=? AND aktif=1', (item_id,)).fetchone()
            supplier = db.execute('SELECT id_supplier FROM supplier WHERE id_supplier=? AND aktif=1', (supplier_id,)).fetchone()
            if item is None or supplier is None:
                raise ValueError('Barang dan supplier harus terdaftar serta aktif.')
            db.execute('''INSERT INTO barang_masuk(tanggal,barang_id,supplier_id,jumlah,user_id,harga_beli,catatan)
                          VALUES(?,?,?,?,?,?,?)''',
                       (trans_date, item_id, supplier_id, qty, g.user['id_user'], unit_price, note))
            db.execute('UPDATE barang SET stok=stok+? WHERE id_barang=?', (qty, item_id))
            db.commit()
            flash('Barang masuk dan saldo stok berhasil dicatat.', 'success')
            return redirect(url_for('inventory.incoming_list'))
        except (ValueError, sqlite3.IntegrityError) as exc:
            if db.in_transaction:
                db.rollback()
            flash(str(exc) if isinstance(exc, ValueError) else 'Transaksi tidak dapat disimpan.', 'danger')
        except Exception:
            if db.in_transaction:
                db.rollback()
            raise
    return render_template('movement_form.html', kind='masuk', items=items, suppliers=suppliers,
                           today=_today().isoformat())


@inventory_bp.get('/barang-keluar')
@login_required
def outgoing_list():
    rows = get_db().execute(
        '''SELECT k.id_barang_keluar,k.tanggal,b.nama AS barang,b.kode,k.jumlah,b.satuan,
                  k.tujuan,k.catatan,u.nama AS pencatat
           FROM barang_keluar k JOIN barang b ON b.id_barang=k.barang_id
           JOIN users u ON u.id_user=k.user_id
           ORDER BY k.tanggal DESC,k.id_barang_keluar DESC'''
    ).fetchall()
    return render_template('movement_list.html', rows=rows, kind='keluar')


@inventory_bp.route('/barang-keluar/baru', methods=['GET', 'POST'])
@role_required('Admin')
def outgoing_new():
    db = get_db()
    items, _suppliers = _active_options(db)
    if request.method == 'POST':
        try:
            item_id = _positive_int(request.form.get('barang_id'), 'Barang')
            qty = _positive_int(request.form.get('jumlah'), 'Jumlah')
            trans_date = _valid_date(request.form.get('tanggal', ''))
            tujuan = request.form.get('tujuan', '').strip() or None
            note = request.form.get('catatan', '').strip()
            db.execute('BEGIN IMMEDIATE')
            item = db.execute('SELECT stok FROM barang WHERE id_barang=? AND aktif=1', (item_id,)).fetchone()
            if item is None:
                raise ValueError('Barang harus terdaftar dan aktif.')
            if item['stok'] < qty:
                raise ValueError('Jumlah barang keluar melebihi stok yang tersedia.')
            db.execute('''INSERT INTO barang_keluar(tanggal,barang_id,jumlah,user_id,tujuan,catatan)
                          VALUES(?,?,?,?,?,?)''',
                       (trans_date, item_id, qty, g.user['id_user'], tujuan, note))
            changed = db.execute('UPDATE barang SET stok=stok-? WHERE id_barang=? AND stok>=?',
                                 (qty, item_id, qty)).rowcount
            if changed != 1:
                raise ValueError('Stok berubah atau tidak mencukupi; transaksi dibatalkan.')
            db.commit()
            flash('Barang keluar dan saldo stok berhasil dicatat.', 'success')
            return redirect(url_for('inventory.outgoing_list'))
        except (ValueError, sqlite3.IntegrityError) as exc:
            if db.in_transaction:
                db.rollback()
            flash(str(exc) if isinstance(exc, ValueError) else 'Transaksi tidak dapat disimpan.', 'danger')
        except Exception:
            if db.in_transaction:
                db.rollback()
            raise
    return render_template('movement_form.html', kind='keluar', items=items, suppliers=[],
                           today=_today().isoformat())
