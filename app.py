from flask import Flask, request, jsonify, send_file, send_from_directory
from flask_sqlalchemy import SQLAlchemy
from flask_jwt_extended import (JWTManager, create_access_token,
                                jwt_required, get_jwt_identity)
from flask_mail import Mail, Message
from flask_cors import CORS
from werkzeug.security import generate_password_hash, check_password_hash
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.platypus import (SimpleDocTemplate, Table, TableStyle,
                                Paragraph, Spacer, HRFlowable)
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import cm
from reportlab.lib.enums import TA_CENTER
from datetime import datetime, timedelta
from sqlalchemy import inspect as sa_inspect
import os
import sys
import io

# ── Path detection (dev vs PyInstaller .exe) ──────────────────────────────────
if getattr(sys, 'frozen', False):
    # Running inside a PyInstaller bundle
    _BASE = os.path.dirname(sys.executable)
    _STATIC = os.path.join(sys._MEIPASS, 'static')
else:
    _BASE = os.path.dirname(os.path.abspath(__file__))
    _STATIC = os.path.join(_BASE, 'static')

_DATA = os.path.join(_BASE, 'data')
os.makedirs(_DATA, exist_ok=True)
_DB_PATH = os.path.join(_DATA, 'payroll.db')

# static_folder=None disables Flask's built-in /<path> static handler so our
# catch-all route below can serve index.html for Angular client-side routes.
app = Flask(__name__, static_folder=None)

app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY', 'change-this-in-production')
app.config['SQLALCHEMY_DATABASE_URI'] = f'sqlite:///{_DB_PATH}'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['JWT_SECRET_KEY'] = os.environ.get('JWT_SECRET_KEY', 'jwt-change-in-production')
app.config['JWT_ACCESS_TOKEN_EXPIRES'] = timedelta(hours=8)

app.config['MAIL_SERVER'] = os.environ.get('MAIL_SERVER', 'smtp.gmail.com')
app.config['MAIL_PORT'] = int(os.environ.get('MAIL_PORT', '587'))
app.config['MAIL_USE_TLS'] = os.environ.get('MAIL_USE_TLS', 'true').lower() == 'true'
app.config['MAIL_USERNAME'] = os.environ.get('MAIL_USERNAME', '')
app.config['MAIL_PASSWORD'] = os.environ.get('MAIL_PASSWORD', '')
app.config['MAIL_DEFAULT_SENDER'] = os.environ.get('MAIL_DEFAULT_SENDER', '')

CORS(app, resources={r"/api/*": {"origins": ["http://localhost:4200", "http://localhost:8100"]}})

db = SQLAlchemy(app)
jwt = JWTManager(app)
mail = Mail(app)


# ── EPF helper ────────────────────────────────────────────────────────────────

EPF_PEKERJA_RATE = 0.11          # 11 % employee contribution
EPF_MAJIKAN_RATE_LOW = 0.13      # 13 % employer (salary ≤ RM5,000)
EPF_MAJIKAN_RATE_HIGH = 0.12     # 12 % employer (salary > RM5,000)


def epf_majikan_rate(salary: float) -> float:
    return EPF_MAJIKAN_RATE_LOW if salary <= 5000 else EPF_MAJIKAN_RATE_HIGH


# ── Models ────────────────────────────────────────────────────────────────────

class User(db.Model):
    __tablename__ = 'users'
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(256), nullable=False)
    is_admin = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    def to_dict(self):
        return {'id': self.id, 'username': self.username,
                'email': self.email, 'is_admin': self.is_admin}


class Employee(db.Model):
    __tablename__ = 'employees'

    # ── Stored columns ────────────────────────────────────────────────────────
    id = db.Column(db.Integer, primary_key=True)
    no_kp = db.Column(db.String(20), unique=True, nullable=False)   # IC number
    nama = db.Column(db.String(100), nullable=False)                 # Full name
    panggilan = db.Column(db.String(60), default='')                 # Nickname
    email = db.Column(db.String(120), nullable=False)
    gaji = db.Column(db.Float, default=0.0)                          # Base monthly salary
    per_jam = db.Column(db.Float, default=0.0)                       # Hourly rate
    total_jam = db.Column(db.Float, default=0.0)                     # Hours worked this period
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    # ── Computed payroll values ───────────────────────────────────────────────
    def _compute(self):
        gaji = self.gaji or 0.0
        per_jam = self.per_jam or 0.0
        total_jam = self.total_jam or 0.0

        epf_pekerja = round(gaji * EPF_PEKERJA_RATE, 2)
        epf_majikan = round(gaji * epf_majikan_rate(gaji), 2)
        total_epf = round(epf_pekerja + epf_majikan, 2)
        gaji_tolak_epf_pekerja = round(gaji - epf_pekerja, 2)

        gaji_total_jam = round(total_jam * per_jam, 2)
        epf_pekerja_sebenar = round(gaji_total_jam * EPF_PEKERJA_RATE, 2)
        epf_majikan_sebenar = round(gaji_total_jam * epf_majikan_rate(gaji_total_jam), 2)

        beza_epf_pekerja = round(epf_pekerja - epf_pekerja_sebenar, 2)
        beza_epf_majikan = round(epf_majikan - epf_majikan_sebenar, 2)
        beza_total_epf = round(total_epf - (epf_pekerja_sebenar + epf_majikan_sebenar), 2)
        gaji_bank_in = round(gaji_total_jam - epf_pekerja_sebenar, 2)

        return {
            'epf_pekerja': epf_pekerja,
            'epf_majikan': epf_majikan,
            'total_epf': total_epf,
            'gaji_tolak_epf_pekerja': gaji_tolak_epf_pekerja,
            'gaji_total_jam': gaji_total_jam,
            'epf_pekerja_sebenar': epf_pekerja_sebenar,
            'epf_majikan_sebenar': epf_majikan_sebenar,
            'beza_epf_pekerja': beza_epf_pekerja,
            'beza_epf_majikan': beza_epf_majikan,
            'beza_total_epf': beza_total_epf,
            'gaji_bank_in': gaji_bank_in,
        }

    def to_dict(self):
        computed = self._compute()
        return {
            'id': self.id,
            'no_kp': self.no_kp,
            'nama': self.nama,
            'panggilan': self.panggilan,
            'email': self.email,
            'gaji': self.gaji,
            'per_jam': self.per_jam,
            'total_jam': self.total_jam,
            **computed,
        }


# ── Auth routes ───────────────────────────────────────────────────────────────

@app.route('/api/auth/login', methods=['POST'])
def login():
    data = request.get_json()
    if not data or not data.get('username') or not data.get('password'):
        return jsonify({'message': 'Missing username or password'}), 400

    user = User.query.filter_by(username=data['username']).first()
    if not user or not user.check_password(data['password']):
        return jsonify({'message': 'Invalid credentials'}), 401

    access_token = create_access_token(identity=str(user.id))
    return jsonify({'access_token': access_token, 'user': user.to_dict()}), 200


@app.route('/api/auth/me', methods=['GET'])
@jwt_required()
def get_me():
    user = User.query.get(int(get_jwt_identity()))
    if not user:
        return jsonify({'message': 'User not found'}), 404
    return jsonify(user.to_dict()), 200


# ── Employee routes ───────────────────────────────────────────────────────────

@app.route('/api/employees', methods=['GET'])
@jwt_required()
def get_employees():
    return jsonify([e.to_dict() for e in Employee.query.filter_by(is_active=True).all()]), 200


@app.route('/api/employees/<int:emp_id>', methods=['GET'])
@jwt_required()
def get_employee(emp_id):
    return jsonify(Employee.query.get_or_404(emp_id).to_dict()), 200


@app.route('/api/employees', methods=['POST'])
@jwt_required()
def create_employee():
    data = request.get_json()
    for field in ['no_kp', 'nama', 'email']:
        if not data.get(field):
            return jsonify({'message': f'Medan wajib: {field}'}), 400

    if Employee.query.filter_by(no_kp=data['no_kp']).first():
        return jsonify({'message': 'No. KP sudah wujud'}), 409

    employee = Employee(
        no_kp=data['no_kp'],
        nama=data['nama'],
        panggilan=data.get('panggilan', ''),
        email=data['email'],
        gaji=float(data.get('gaji', 0)),
        per_jam=float(data.get('per_jam', 0)),
        total_jam=float(data.get('total_jam', 0)),
    )
    db.session.add(employee)
    db.session.commit()
    return jsonify(employee.to_dict()), 201


@app.route('/api/employees/<int:emp_id>', methods=['PUT'])
@jwt_required()
def update_employee(emp_id):
    employee = Employee.query.get_or_404(emp_id)
    data = request.get_json()
    for field in ['nama', 'panggilan', 'email']:
        if field in data:
            setattr(employee, field, data[field])
    for field in ['gaji', 'per_jam', 'total_jam']:
        if field in data:
            setattr(employee, field, float(data[field]))
    db.session.commit()
    return jsonify(employee.to_dict()), 200


@app.route('/api/employees/<int:emp_id>', methods=['DELETE'])
@jwt_required()
def delete_employee(emp_id):
    employee = Employee.query.get_or_404(emp_id)
    employee.is_active = False
    db.session.commit()
    return jsonify({'message': 'Pekerja dibuang'}), 200


# ── PDF generation ────────────────────────────────────────────────────────────

def _fmt(value: float) -> str:
    return f'RM {value:,.2f}'


def generate_payslip_pdf(employee: Employee, period: str | None = None) -> io.BytesIO:
    buffer = io.BytesIO()
    if not period:
        period = datetime.now().strftime('%B %Y')

    c = employee._compute()

    doc = SimpleDocTemplate(buffer, pagesize=A4,
                            rightMargin=1.8 * cm, leftMargin=1.8 * cm,
                            topMargin=2 * cm, bottomMargin=2 * cm)
    styles = getSampleStyleSheet()

    title_style = ParagraphStyle('T', parent=styles['Title'], fontSize=20,
                                 textColor=colors.HexColor('#1565C0'),
                                 spaceAfter=4, alignment=TA_CENTER)
    sub_style = ParagraphStyle('S', parent=styles['Normal'], fontSize=10,
                               textColor=colors.HexColor('#424242'), alignment=TA_CENTER)
    sec_style = ParagraphStyle('Sec', parent=styles['Normal'], fontSize=10,
                               fontName='Helvetica-Bold',
                               textColor=colors.HexColor('#1565C0'),
                               spaceBefore=12, spaceAfter=4)
    foot_style = ParagraphStyle('F', parent=styles['Normal'], fontSize=8,
                                textColor=colors.HexColor('#9E9E9E'), alignment=TA_CENTER)

    BLUE = colors.HexColor('#1565C0')
    BLUE_DARK = colors.HexColor('#0D47A1')
    BLUE_LIGHT = colors.HexColor('#E3F2FD')
    GREY = colors.HexColor('#BDBDBD')
    ALT = colors.HexColor('#F5F5F5')

    def _info_table(rows):
        t = Table(rows, colWidths=[4 * cm, 12.2 * cm])
        t.setStyle(TableStyle([
            ('FONTNAME', (0, 0), (-1, -1), 'Helvetica'),
            ('FONTNAME', (0, 0), (0, -1), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, -1), 9),
            ('TEXTCOLOR', (0, 0), (0, -1), BLUE),
            ('BACKGROUND', (0, 0), (0, -1), BLUE_LIGHT),
            ('GRID', (0, 0), (-1, -1), 0.25, GREY),
            ('PADDING', (0, 0), (-1, -1), 7),
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ]))
        return t

    def _salary_table(rows):
        t = Table(rows, colWidths=[13 * cm, 3.2 * cm])
        style = [
            ('FONTNAME', (0, 0), (-1, -1), 'Helvetica'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTNAME', (0, -1), (-1, -1), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, -1), 9),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
            ('TEXTCOLOR', (0, -1), (-1, -1), colors.white),
            ('BACKGROUND', (0, 0), (-1, 0), BLUE),
            ('BACKGROUND', (0, -1), (-1, -1), BLUE_DARK),
            ('ROWBACKGROUNDS', (0, 1), (-1, -2), [colors.white, ALT]),
            ('ALIGN', (1, 0), (1, -1), 'RIGHT'),
            ('GRID', (0, 0), (-1, -1), 0.25, GREY),
            ('PADDING', (0, 0), (-1, -1), 8),
            ('LINEABOVE', (0, -1), (-1, -1), 1.5, BLUE),
        ]
        t.setStyle(TableStyle(style))
        return t

    story = []

    story.append(Paragraph('SLIP GAJI', title_style))
    story.append(Paragraph(f'Tempoh: {period}', sub_style))
    story.append(Spacer(1, 0.3 * cm))
    story.append(HRFlowable(width='100%', thickness=2, color=BLUE))
    story.append(Spacer(1, 0.4 * cm))

    story.append(Paragraph('Maklumat Pekerja', sec_style))
    story.append(_info_table([
        ['No. KP', employee.no_kp],
        ['Nama', employee.nama],
        ['Panggilan', employee.panggilan or '—'],
        ['E-mel', employee.email],
    ]))
    story.append(Spacer(1, 0.5 * cm))

    story.append(Paragraph('Butiran Gaji', sec_style))
    story.append(_salary_table([
        ['Perkara', 'Jumlah'],
        ['Gaji Pokok (GAJI)', _fmt(employee.gaji)],
        ['Kadar Per Jam (PER JAM)', _fmt(employee.per_jam)],
        ['EPF Pekerja (11%)', _fmt(c['epf_pekerja'])],
        ['EPF Majikan', _fmt(c['epf_majikan'])],
        ['Total EPF', _fmt(c['total_epf'])],
        ['Gaji − EPF Pekerja', _fmt(c['gaji_tolak_epf_pekerja'])],
        ['Total Jam Bekerja', f'{employee.total_jam:.1f} jam'],
        ['Gaji Total Jam', _fmt(c['gaji_total_jam'])],
        ['EPF Pekerja Sebenar', _fmt(c['epf_pekerja_sebenar'])],
        ['EPF Majikan Sebenar', _fmt(c['epf_majikan_sebenar'])],
        ['Beza EPF Pekerja', _fmt(c['beza_epf_pekerja'])],
        ['Beza EPF Majikan', _fmt(c['beza_epf_majikan'])],
        ['Beza Total EPF', _fmt(c['beza_total_epf'])],
        ['GAJI BANK IN', _fmt(c['gaji_bank_in'])],
    ]))
    story.append(Spacer(1, 0.8 * cm))

    story.append(HRFlowable(width='100%', thickness=1, color=GREY))
    story.append(Spacer(1, 0.3 * cm))
    story.append(Paragraph(
        f'Dijana pada {datetime.now().strftime("%d %B %Y pukul %H:%M")}. '
        'Dokumen ini dijana secara automatik.',
        foot_style,
    ))

    doc.build(story)
    buffer.seek(0)
    return buffer


@app.route('/api/employees/<int:emp_id>/payslip', methods=['GET'])
@jwt_required()
def download_payslip(emp_id):
    employee = Employee.query.get_or_404(emp_id)
    period = request.args.get('period')
    pdf_buffer = generate_payslip_pdf(employee, period)
    filename = f"slipgaji_{employee.no_kp}_{datetime.now().strftime('%Y%m')}.pdf"
    return send_file(pdf_buffer, mimetype='application/pdf',
                     as_attachment=True, download_name=filename)


@app.route('/api/employees/<int:emp_id>/send-payslip', methods=['POST'])
@jwt_required()
def send_payslip(emp_id):
    employee = Employee.query.get_or_404(emp_id)
    if not app.config.get('MAIL_USERNAME'):
        return jsonify({'message': 'E-mel tidak dikonfigurasi. Sila tetapkan MAIL_USERNAME dan MAIL_PASSWORD.'}), 503

    data = request.get_json() or {}
    period = data.get('period')
    period_str = period or datetime.now().strftime('%B %Y')

    try:
        pdf_buffer = generate_payslip_pdf(employee, period)
        filename = f"slipgaji_{employee.no_kp}_{datetime.now().strftime('%Y%m')}.pdf"
        msg = Message(
            subject=f'Slip Gaji — {period_str}',
            recipients=[employee.email],
            body=(f'Yang dihormati {employee.nama},\n\n'
                  f'Sila dapati slip gaji anda bagi tempoh {period_str} di lampiran.\n\n'
                  'Sebarang pertanyaan, sila hubungi HR.\n\n'
                  'Sekian, terima kasih.\nJabatan HR'),
        )
        msg.attach(filename, 'application/pdf', pdf_buffer.read())
        mail.send(msg)
        return jsonify({'message': f'Slip gaji dihantar ke {employee.email}'}), 200
    except Exception as e:
        return jsonify({'message': f'Gagal menghantar e-mel: {str(e)}'}), 500


@app.route('/api/employees/send-all-payslips', methods=['POST'])
@jwt_required()
def send_all_payslips():
    # if not app.config.get('MAIL_USERNAME'):
    #     return jsonify({'message': 'E-mel tidak dikonfigurasi'}), 503

    data = request.get_json() or {}
    period = data.get('period')
    period_str = period or datetime.now().strftime('%B %Y')
    employees = Employee.query.filter_by(is_active=True).all()

    results = {'sent': [], 'failed': []}
    for employee in employees:
        try:
            pdf_buffer = generate_payslip_pdf(employee, period)
            filename = f"slipgaji_{employee.no_kp}_{datetime.now().strftime('%Y%m')}.pdf"
            # msg = Message(
            #     subject=f'Slip Gaji — {period_str}',
            #     recipients=[employee.email],
            #     body=(f'Yang dihormati {employee.nama},\n\n'
            #           f'Sila dapati slip gaji anda bagi tempoh {period_str} di lampiran.\n\n'
            #           'Sekian, terima kasih.\nJabatan HR'),
            # )
            # msg.attach(filename, 'application/pdf', pdf_buffer.read())
            # mail.send(msg)
            results['sent'].append(employee.nama)
        except Exception as e:
            results['failed'].append({'name': employee.nama, 'error': str(e)})

    return jsonify(results), 200

# ── Angular SPA catch-all ─────────────────────────────────────────────────────
# API routes registered above take priority; everything else serves index.html
# so the Angular router handles client-side navigation.

@app.route('/', defaults={'path': ''})
@app.route('/<path:path>')
def serve_angular(path):
    target = os.path.join(_STATIC, path)
    if path and os.path.isfile(target):
        return send_from_directory(_STATIC, path)
    return send_from_directory(_STATIC, 'index.html')

# ── Bootstrap ─────────────────────────────────────────────────────────────────

def init_db():
    with app.app_context():
        # Auto-migrate: if old schema detected (no no_kp column), reset DB
        inspector = sa_inspect(db.engine)
        if 'employees' in inspector.get_table_names():
            existing_cols = {c['name'] for c in inspector.get_columns('employees')}
            if 'no_kp' not in existing_cols:
                print('Schema change detected — resetting database...')
                db.drop_all()

        db.create_all()

        if not User.query.first():
            admin = User(username='admin', email='admin@company.com', is_admin=True)
            admin.set_password('admin123')
            db.session.add(admin)

            sample = [
                Employee(no_kp='880512-14-5678', nama='Ahmad bin Razali',
                         panggilan='Ahmad', email='ahmad@syarikat.com',
                         gaji=5000.0, per_jam=28.85, total_jam=160.0),
                Employee(no_kp='910305-10-1234', nama='Siti Nurhaliza binti Zain',
                         panggilan='Siti', email='siti@syarikat.com',
                         gaji=4200.0, per_jam=24.23, total_jam=152.0),
                Employee(no_kp='850720-08-9012', nama='Lim Mei Ling',
                         panggilan='Mei', email='meiling@syarikat.com',
                         gaji=6500.0, per_jam=37.50, total_jam=176.0),
            ]
            for emp in sample:
                db.session.add(emp)
            db.session.commit()
            print('DB diinisialisasi — log masuk: admin / admin123')


def _open_browser():
    import time
    import webbrowser
    time.sleep(1.5)
    webbrowser.open('http://localhost:5000')


if __name__ == '__main__':
    init_db()
    if getattr(sys, 'frozen', False):
        # Running as .exe — use waitress (production-grade, no dev-server reloader)
        import threading
        threading.Thread(target=_open_browser, daemon=True).start()
        from waitress import serve
        print('=' * 48)
        print('  PayrollPro telah dimulakan')
        print('  Buka pelayar: http://localhost:5000')
        print('  Tekan Ctrl+C untuk berhenti')
        print('=' * 48)
        serve(app, host='0.0.0.0', port=5000)
    else:
        app.run(debug=True, port=5000)
