import hmac
import os
import secrets
import warnings
from datetime import timedelta
from decimal import Decimal, InvalidOperation
from flask import Flask, abort, g, render_template, request, session
from dotenv import load_dotenv
from .db import close_db, get_db, init_db


def create_app(test_config=None):
    load_dotenv()
    app = Flask(__name__, instance_relative_config=True)
    os.makedirs(app.instance_path, exist_ok=True)
    secret_key = os.environ.get('SECRET_KEY', '').strip()
    if not secret_key or secret_key.startswith('ganti-dengan-secret-'):
        secret_key = secrets.token_hex(32)
        warnings.warn('SECRET_KEY belum diatur atau masih berupa placeholder; kunci sementara dibuat untuk sesi ini. Atur SECRET_KEY sebelum penggunaan rutin.')
    app.config.from_mapping(
        DATABASE_PATH=os.environ.get('DATABASE_PATH', os.path.join(app.instance_path, 'inventory.sqlite3')),
        SECRET_KEY=secret_key,
        PERMANENT_SESSION_LIFETIME=timedelta(hours=8),
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE='Lax',
        MAX_CONTENT_LENGTH=2 * 1024 * 1024,
    )
    if test_config:
        app.config.update(test_config)

    from .auth import auth_bp
    from .main import main_bp
    from .users import users_bp, register_cli
    from .inventory import inventory_bp
    from .procurement import procurement_bp
    from .reports import reports_bp
    app.register_blueprint(auth_bp)
    app.register_blueprint(main_bp)
    app.register_blueprint(users_bp)
    app.register_blueprint(inventory_bp)
    app.register_blueprint(procurement_bp)
    app.register_blueprint(reports_bp)
    app.teardown_appcontext(close_db)

    @app.before_request
    def load_user_and_check_csrf():
        user_id = session.get('user_id')
        g.user = None
        if user_id is not None:
            row = get_db().execute(
                'SELECT id_user, nama, username, role, aktif FROM users WHERE id_user = ?', (user_id,)
            ).fetchone()
            if row is None or not row['aktif']:
                session.clear()
            else:
                g.user = row
        if not session.get('csrf_token'):
            session['csrf_token'] = secrets.token_urlsafe(32)
        if app.config.get('WTF_CSRF_ENABLED', True) and request.method == 'POST':
            submitted = request.form.get('csrf_token', '')
            expected = session.get('csrf_token', '')
            if not submitted or not expected or not hmac.compare_digest(submitted, expected):
                abort(400, description='Token formulir tidak valid atau sesi telah kedaluwarsa.')

    @app.context_processor
    def inject_template_helpers():
        def csrf_token():
            if not session.get('csrf_token'):
                session['csrf_token'] = secrets.token_urlsafe(32)
            return session['csrf_token']
        def current_user():
            return getattr(g, 'user', None)
        return {'csrf_token': csrf_token, 'current_user': current_user}

    @app.template_filter('rupiah')
    def rupiah(value):
        try:
            amount = Decimal(str(value or 0))
            rendered = f'{amount:,.0f}'.replace(',', '.')
            return 'Rp ' + rendered
        except (InvalidOperation, ValueError):
            return 'Rp 0'

    @app.template_filter('tanggal_id')
    def tanggal_id(value):
        return str(value) if value else '-'

    register_cli(app)
    with app.app_context():
        init_db()

    @app.errorhandler(400)
    def bad_request(error):
        return app.make_response((render_template('error.html', code=400, message=getattr(error, 'description', 'Permintaan tidak valid.')), 400))

    @app.errorhandler(404)
    def not_found(_error):
        return app.make_response((render_template('error.html', code=404, message='Halaman atau data tidak ditemukan.'), 404))

    @app.after_request
    def security_headers(response):
        response.headers.setdefault('X-Content-Type-Options', 'nosniff')
        response.headers.setdefault('X-Frame-Options', 'DENY')
        response.headers.setdefault('Referrer-Policy', 'same-origin')
        return response

    return app
