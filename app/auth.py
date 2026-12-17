from functools import wraps
import secrets
from flask import Blueprint, flash, g, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash
from .db import get_db

auth_bp = Blueprint('auth', __name__)


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if g.user is None:
            flash('Silakan login untuk melanjutkan.', 'warning')
            return redirect(url_for('auth.login'))
        return view(*args, **kwargs)
    return wrapped


def role_required(*roles):
    def decorate(view):
        @wraps(view)
        def wrapped(*args, **kwargs):
            if g.user is None:
                flash('Silakan login untuk melanjutkan.', 'warning')
                return redirect(url_for('auth.login'))
            if g.user['role'] not in roles:
                flash('Anda tidak memiliki hak akses untuk tindakan tersebut.', 'danger')
                return redirect(url_for('main.dashboard'))
            return view(*args, **kwargs)
        return wrapped
    return decorate


@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    if g.user is not None:
        return redirect(url_for('main.dashboard'))
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '')
        user = get_db().execute(
            'SELECT id_user, nama, username, password_hash, role, aktif FROM users WHERE username = ?',
            (username,),
        ).fetchone()
        if user is not None and user['aktif'] and check_password_hash(user['password_hash'], password):
            session.clear()
            session['user_id'] = user['id_user']
            session['csrf_token'] = secrets.token_urlsafe(32)
            session.permanent = True
            flash('Login berhasil.', 'success')
            return redirect(url_for('main.dashboard'))
        flash('Username atau kata sandi tidak valid, atau akun tidak aktif.', 'danger')
    return render_template('login.html')


@auth_bp.post('/logout')
@login_required
def logout():
    session.clear()
    flash('Anda telah logout.', 'info')
    return redirect(url_for('auth.login'))
