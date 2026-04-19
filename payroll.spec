# -*- mode: python ; coding: utf-8 -*-
# PyInstaller spec for PayrollPro
# Run:  pyinstaller payroll.spec --clean

import os

block_cipher = None

a = Analysis(
    ['app.py'],
    pathex=[os.path.abspath('.')],
    binaries=[],
    datas=[
        # Bundle the Angular dist that was copied to ./static
        ('static', 'static'),
    ],
    hiddenimports=[
        # Flask ecosystem
        'flask',
        'flask.json',
        'flask.logging',
        'flask_sqlalchemy',
        'flask_jwt_extended',
        'flask_mail',
        'flask_cors',
        'jinja2',
        'jinja2.ext',
        'markupsafe',
        'click',
        'itsdangerous',
        'werkzeug',
        'werkzeug.security',
        'werkzeug.exceptions',
        'werkzeug.routing',
        # SQLAlchemy / SQLite
        'sqlalchemy',
        'sqlalchemy.dialects.sqlite',
        'sqlalchemy.dialects.sqlite.pysqlite',
        'sqlalchemy.pool',
        'sqlalchemy.orm',
        'sqlalchemy.ext.declarative',
        # ReportLab
        'reportlab',
        'reportlab.lib',
        'reportlab.lib.colors',
        'reportlab.lib.pagesizes',
        'reportlab.lib.styles',
        'reportlab.lib.units',
        'reportlab.lib.enums',
        'reportlab.platypus',
        'reportlab.platypus.flowables',
        'reportlab.platypus.paragraph',
        'reportlab.platypus.tables',
        'reportlab.pdfgen',
        'reportlab.pdfbase',
        'reportlab.pdfbase.pdfmetrics',
        'reportlab.pdfbase.ttfonts',
        'reportlab.graphics',
        # Email
        'email',
        'email.mime',
        'email.mime.text',
        'email.mime.multipart',
        'email.mime.base',
        'email.encoders',
        'smtplib',
        'ssl',
        # PyJWT (used by flask_jwt_extended)
        'jwt',
        'jwt.algorithms',
        # Waitress WSGI server
        'waitress',
        'waitress.server',
        'waitress.task',
        # Standard
        'pkg_resources',
        'pkg_resources.extern',
        'webbrowser',
        'threading',
        'logging',
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=['tkinter', 'matplotlib', 'numpy', 'pandas', 'PIL'],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.zipfiles,
    a.datas,
    [],
    name='PayrollPro',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=True,          # keep True so startup messages are visible
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=None,
    # onefile bundle — everything in a single .exe
)
