import sqlite3
from datetime import date, datetime, timedelta, timezone
from flask import Blueprint, abort, flash, g, redirect, render_template, request, url_for
from .auth import login_required, role_required
from .db import get_db
from .inventory import _positive_int, _valid_date

procurement_bp = Blueprint('procurement', __name__)
JAKARTA_TZ = timezone(timedelta(hours=7))


def _request_header(db, request_id):
    row = db.execute(
        '''SELECT p.*, creator.nama AS nama_pengaju, reviewer.nama AS nama_pemutus
           FROM pengajuan_pembelian p
           JOIN users creator ON creator.id_user=p.pengaju_id
           LEFT JOIN users reviewer ON reviewer.id_user=p.pemutus_id
           WHERE p.id_pengajuan=?''', (request_id,)
    ).fetchone()
    if row is None:
        abort(404)
    return row


@procurement_bp.get('/pengajuan')
@login_required
def requests_list():
    rows = get_db().execute(
        '''SELECT p.id_pengajuan,p.tanggal,p.status,p.waktu_keputusan,
                  creator.nama AS pengaju,reviewer.nama AS pemutus,
                  COUNT(d.id_detail) AS jumlah_jenis
           FROM pengajuan_pembelian p
           JOIN users creator ON creator.id_user=p.pengaju_id
           LEFT JOIN users reviewer ON reviewer.id_user=p.pemutus_id
           LEFT JOIN detail_pengajuan d ON d.pengajuan_id=p.id_pengajuan
           GROUP BY p.id_pengajuan ORDER BY p.tanggal DESC,p.id_pengajuan DESC'''
    ).fetchall()
    return render_template('requests_list.html', requests=rows)


@procurement_bp.route('/pengajuan/baru', methods=['GET', 'POST'])
@role_required('Admin')
def request_new():
    db = get_db()
    items = db.execute('SELECT id_barang,kode,nama,satuan,stok FROM barang WHERE aktif=1 ORDER BY nama').fetchall()
    if request.method == 'POST':
        try:
            trans_date = _valid_date(request.form.get('tanggal', ''))
            item_ids = request.form.getlist('barang_id')
            quantities = request.form.getlist('jumlah')
            if len(item_ids) != len(quantities):
                raise ValueError('Rincian barang dan jumlah tidak seimbang.')
            detail = []
            for raw_id, raw_qty in zip(item_ids, quantities):
                if not raw_id and not raw_qty:
                    continue
                if not raw_id or not raw_qty:
                    raise ValueError('Setiap baris barang harus memiliki barang dan jumlah.')
                item_id = _positive_int(raw_id, 'Barang')
                qty = _positive_int(raw_qty, 'Jumlah')
                detail.append((item_id, qty))
            if not detail:
                raise ValueError('Pengajuan harus memiliki minimal satu barang.')
            ids = [item_id for item_id, _qty in detail]
            if len(ids) != len(set(ids)):
                raise ValueError('Barang yang sama hanya dicantumkan satu kali dalam pengajuan.')
            db.execute('BEGIN IMMEDIATE')
            marks = ','.join('?' for _ in ids)
            active_ids = {row['id_barang'] for row in db.execute(
                f'SELECT id_barang FROM barang WHERE aktif=1 AND id_barang IN ({marks})', ids
            ).fetchall()}
            if active_ids != set(ids):
                raise ValueError('Semua barang pengajuan harus terdaftar dan aktif.')
            cursor = db.execute(
                "INSERT INTO pengajuan_pembelian(tanggal,pengaju_id,status) VALUES(?,?,'Menunggu')",
                (trans_date, g.user['id_user']),
            )
            request_id = cursor.lastrowid
            db.executemany(
                'INSERT INTO detail_pengajuan(pengajuan_id,barang_id,jumlah) VALUES(?,?,?)',
                [(request_id, item_id, qty) for item_id, qty in detail],
            )
            db.commit()
            flash('Pengajuan pembelian tersimpan dengan status Menunggu.', 'success')
            return redirect(url_for('procurement.request_detail', request_id=request_id))
        except (ValueError, sqlite3.IntegrityError) as exc:
            if db.in_transaction:
                db.rollback()
            flash(str(exc) if isinstance(exc, ValueError) else 'Pengajuan tidak dapat disimpan.', 'danger')
        except Exception:
            if db.in_transaction:
                db.rollback()
            raise
    return render_template('request_form.html', items=items, today=datetime.now(JAKARTA_TZ).date().isoformat())


@procurement_bp.get('/pengajuan/<int:request_id>')
@login_required
def request_detail(request_id):
    db = get_db()
    header = _request_header(db, request_id)
    details = db.execute(
        '''SELECT d.jumlah,b.kode,b.nama,b.satuan,b.harga_beli
           FROM detail_pengajuan d JOIN barang b ON b.id_barang=d.barang_id
           WHERE d.pengajuan_id=? ORDER BY b.nama''', (request_id,)
    ).fetchall()
    return render_template('request_detail.html', request_data=header, details=details)


@procurement_bp.post('/pengajuan/<int:request_id>/keputusan')
@role_required('Pemilik')
def decide_request(request_id):
    db = get_db()
    status = request.form.get('keputusan', '')
    note = request.form.get('catatan', '').strip()
    if status not in ('Disetujui', 'Ditolak'):
        flash('Keputusan tidak valid.', 'danger')
        return redirect(url_for('procurement.request_detail', request_id=request_id))
    try:
        db.execute('BEGIN IMMEDIATE')
        result = db.execute(
            '''UPDATE pengajuan_pembelian
               SET status=?,pemutus_id=?,waktu_keputusan=?,catatan=?
               WHERE id_pengajuan=? AND status='Menunggu' ''',
            (status, g.user['id_user'], datetime.now(JAKARTA_TZ).isoformat(timespec='seconds'),
             note, request_id),
        )
        if result.rowcount != 1:
            db.rollback()
            flash('Pengajuan tidak ditemukan atau sudah diputus sebelumnya.', 'warning')
        else:
            db.commit()
            flash('Keputusan tersimpan. Stok tidak berubah sampai barang dicatat sebagai Barang Masuk.', 'success')
    except Exception:
        if db.in_transaction:
            db.rollback()
        raise
    return redirect(url_for('procurement.request_detail', request_id=request_id))
