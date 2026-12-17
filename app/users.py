import re
import sqlite3
import click
from flask import Blueprint, abort, flash, g, redirect, render_template, request, url_for
from werkzeug.security import generate_password_hash
from .auth import role_required
from .db import get_db

users_bp = Blueprint('users', __name__)


def _username(value):
    value = value.strip()
    if not re.fullmatch(r'[A-Za-z0-9_.-]{3,40}', value):
        raise ValueError('Username harus 3–40 karakter dan hanya berisi huruf, angka, titik, garis bawah, atau tanda hubung.')
    return value


def _password(value, confirmation):
    if len(value) < 8:
        raise ValueError('Kata sandi minimal 8 karakter.')
    if value != confirmation:
        raise ValueError('Konfirmasi kata sandi tidak sama.')


def _last_active_admin(db, user_id=None):
    if user_id is None:
        return db.execute("SELECT COUNT(*) FROM users WHERE role='Admin' AND aktif=1").fetchone()[0] <= 1
    return db.execute("SELECT COUNT(*) FROM users WHERE role='Admin' AND aktif=1 AND id_user<>?", (user_id,)).fetchone()[0] == 0


@users_bp.get('/users')
@role_required('Admin')
def users_list():
    rows = get_db().execute('SELECT id_user, nama, username, role, aktif FROM users ORDER BY nama').fetchall()
    return render_template('users_list.html', users=rows)


@users_bp.route('/users/new', methods=['GET', 'POST'])
@role_required('Admin')
def user_new():
    if request.method == 'POST':
        try:
            nama = request.form.get('nama', '').strip()
            username = _username(request.form.get('username', ''))
            role = request.form.get('role', '')
            password = request.form.get('password', '')
            if not nama or role not in ('Admin', 'Pemilik'):
                raise ValueError('Nama dan peran yang valid wajib diisi.')
            _password(password, request.form.get('konfirmasi', ''))
            db = get_db()
            db.execute('INSERT INTO users(nama, username, password_hash, role) VALUES (?, ?, ?, ?)',
                       (nama, username, generate_password_hash(password), role))
            flash('Akun berhasil dibuat.', 'success')
            return redirect(url_for('users.users_list'))
        except ValueError as exc:
            flash(str(exc), 'danger')
        except sqlite3.IntegrityError:
            flash('Username sudah digunakan.', 'danger')
    return render_template('user_form.html', user=None)


@users_bp.route('/users/<int:user_id>/edit', methods=['GET', 'POST'])
@role_required('Admin')
def user_edit(user_id):
    db = get_db()
    user = db.execute('SELECT id_user, nama, username, role, aktif FROM users WHERE id_user=?', (user_id,)).fetchone()
    if user is None:
        abort(404)
    if request.method == 'POST':
        try:
            nama = request.form.get('nama', '').strip()
            username = _username(request.form.get('username', ''))
            role = request.form.get('role', '')
            new_password = request.form.get('password', '')
            if not nama or role not in ('Admin', 'Pemilik'):
                raise ValueError('Nama dan peran yang valid wajib diisi.')
            if user['aktif'] and user['role'] == 'Admin' and role != 'Admin' and _last_active_admin(db, user_id):
                raise ValueError('Perubahan ditolak karena akun ini adalah Admin aktif terakhir.')
            if new_password:
                _password(new_password, request.form.get('konfirmasi', ''))
                db.execute('UPDATE users SET nama=?, username=?, role=?, password_hash=? WHERE id_user=?',
                           (nama, username, role, generate_password_hash(new_password), user_id))
            else:
                db.execute('UPDATE users SET nama=?, username=?, role=? WHERE id_user=?',
                           (nama, username, role, user_id))
            flash('Data akun berhasil diperbarui.', 'success')
            return redirect(url_for('users.users_list'))
        except ValueError as exc:
            flash(str(exc), 'danger')
        except sqlite3.IntegrityError:
            flash('Username sudah digunakan.', 'danger')
        user = db.execute('SELECT id_user, nama, username, role, aktif FROM users WHERE id_user=?', (user_id,)).fetchone()
    return render_template('user_form.html', user=user)


@users_bp.post('/users/<int:user_id>/toggle')
@role_required('Admin')
def user_toggle(user_id):
    db = get_db()
    user = db.execute('SELECT id_user, role, aktif FROM users WHERE id_user=?', (user_id,)).fetchone()
    if user is None:
        abort(404)
    turning_off = bool(user['aktif'])
    if turning_off and user_id == g.user['id_user']:
        flash('Akun yang sedang digunakan tidak dapat dinonaktifkan dari sesi ini.', 'danger')
        return redirect(url_for('users.users_list'))
    if turning_off and user['role'] == 'Admin' and _last_active_admin(db, user_id):
        flash('Admin aktif terakhir tidak dapat dinonaktifkan.', 'danger')
        return redirect(url_for('users.users_list'))
    db.execute('UPDATE users SET aktif=? WHERE id_user=?', (0 if turning_off else 1, user_id))
    flash('Status akun diperbarui.', 'success')
    return redirect(url_for('users.users_list'))


def register_cli(app):
    @app.cli.command('init-db')
    def init_db_command():
        from .db import init_db
        init_db()
        click.echo('Database siap.')

    @app.cli.command('bootstrap-admin')
    def bootstrap_admin_command():
        from .db import get_db
        db = get_db()
        active_admin = db.execute("SELECT 1 FROM users WHERE role='Admin' AND aktif=1 LIMIT 1").fetchone()
        if active_admin:
            raise click.ClickException('Admin aktif sudah tersedia. Gunakan fitur Kelola Akun.')
        nama = click.prompt('Nama Admin').strip()
        if not nama:
            raise click.ClickException('Nama Admin wajib diisi.')
        username = click.prompt('Username Admin').strip()
        if not re.fullmatch(r'[A-Za-z0-9_.-]{3,40}', username):
            raise click.ClickException('Username harus 3–40 karakter: huruf, angka, titik, garis bawah, atau tanda hubung.')
        password = click.prompt('Kata sandi (minimal 8 karakter)', hide_input=True, confirmation_prompt=True)
        if len(password) < 8:
            raise click.ClickException('Kata sandi minimal 8 karakter.')
        try:
            db.execute('INSERT INTO users(nama, username, password_hash, role, aktif) VALUES (?, ?, ?, ?, 1)',
                       (nama, username, generate_password_hash(password), 'Admin'))
        except sqlite3.IntegrityError:
            raise click.ClickException('Username sudah digunakan.')
        click.echo('Akun Admin berhasil dibuat. Tidak ada kata sandi bawaan.')
