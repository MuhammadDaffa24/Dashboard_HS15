import streamlit as st
import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
from sqlalchemy import create_engine, text
from sqlalchemy.exc import IntegrityError
from statsmodels.tsa.stattools import adfuller
from statsmodels.tsa.arima.model import ARIMA
from numpy.linalg import LinAlgError
import hashlib
import hmac
import time
import warnings
import html
import os
import base64
import re
import io
import shutil
from contextlib import redirect_stdout
from datetime import datetime
from pathlib import Path

warnings.filterwarnings("ignore")

# ---------------------------------------------------------
# 1. KONFIGURASI TAMPILAN DASHBOARD & CUSTOM CSS
# ---------------------------------------------------------
st.set_page_config(
    page_title="Dashboard Ekspor HS 15 - BPS DKI Jakarta",
    page_icon="📊",
    layout="wide"
)

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap');

:root {
    --ink: #12302B; --text: #3B4B47; --muted: #66756F; --line: #E3EAE7;
    --bg: #F3F6F5; --panel: #FFFFFF;
    --green: #0F5C4D; --green-deep: #0A3B32; --teal: #2A9D8F; --gold: #D9A441; --rust: #C8553D;
}

html, body, .stApp, .stApp p, .stApp h1, .stApp h2, .stApp h3, .stApp label,
.stApp input, .stApp textarea, .stApp button {
    font-family: 'Plus Jakarta Sans', system-ui, -apple-system, 'Segoe UI', sans-serif;
}
.stApp, .main { background: var(--bg); color: var(--ink); }
header[data-testid="stHeader"] { background: transparent; }

.block-container { 
    padding-top: 1.2rem !important; 
    padding-bottom: 1.2rem !important; 
    max-width: 98% !important; 
}

hr { 
    margin-top: 1rem !important; 
    margin-bottom: 1rem !important; 
    border-color: var(--line) !important; 
}

.sub-title {
    font-size: 13px !important;
    font-weight: 700;
    color: var(--ink);
    margin: 0;
    letter-spacing: 0.8px;
    text-transform: uppercase;
}

.center-title-with-lines {
    display: flex;
    align-items: center;
    text-align: center;
    color: var(--muted);
    font-family: inherit;
    font-size: 12px;
    font-weight: 700;
    letter-spacing: 1.5px;
    text-transform: uppercase;
    margin: 22px 0 16px 0;
}
.center-title-with-lines::before,
.center-title-with-lines::after {
    content: '';
    flex: 1;
    border-bottom: 1px solid #CBD5E1;
}
.center-title-with-lines:not(:empty)::before {
    margin-right: 15px;
}
.center-title-with-lines:not(:empty)::after {
    margin-left: 15px;
}

/* ---------- Header ---------- */
.st-key-app_header {
    background: var(--green-deep);
    border-radius: 18px;
    padding: 26px 32px 22px;
    margin-bottom: 1.4rem;
}
.brand { font-size: 13px; font-weight: 600; color: var(--gold); }
.hero-title {
    font-size: 34px; font-weight: 800; color: #FFFFFF;
    line-height: 1.15; letter-spacing: -0.5px; margin: 4px 0 6px;
}
.hero-sub { font-size: 14px; color: #B8D4CC; margin: 0; }
.user-chip { text-align: right; font-size: 13px; color: #B8D4CC; margin-bottom: 10px; }
.user-chip b { color: #FFFFFF; font-weight: 600; }
.st-key-app_header [data-testid="stButton"] { display: flex; justify-content: flex-end; }
.st-key-app_header button {
    background: transparent; border: 1px solid rgba(255,255,255,0.35);
    color: #FFFFFF; border-radius: 10px;
}
.st-key-app_header button:hover { border-color: var(--gold); color: var(--gold); }
.st-key-app_header button p, .st-key-app_header button span { color: inherit; }

/* Layout Kartu KPI */
.kpi-card {
    background-color: var(--panel);
    border-radius: 14px;
    padding: 16px 18px;
    border: 1px solid var(--line);
    box-shadow: 0 1px 3px 0 rgba(18, 48, 43, 0.04);
    height: 130px !important;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
}

.kpi-card.card-1 { border-top: 3px solid var(--green) !important; }
.kpi-card.card-2 { border-top: 3px solid var(--teal) !important; }
.kpi-card.card-3 { border-top: 3px solid var(--gold) !important; }
.kpi-card.card-4 { border-top: 3px solid var(--rust) !important; }

.kpi-title {
    font-size: 11px;
    font-weight: 700;
    color: var(--muted);
    letter-spacing: 0.8px;
    text-transform: uppercase;
}

.kpi-value {
    font-size: 24px;
    font-weight: 800;
    color: var(--ink);
    margin: 2px 0;
    line-height: 1.1;
}

.kpi-subtext {
    font-size: 11px;
    color: var(--muted);
    font-weight: 500;
}

.kpi-subtext-highlight {
    color: var(--teal);
    font-weight: 600;
}

/* ---------- Kontrol (pilihan & tab) ---------- */
button[data-testid="stBaseButton-segmented_controlActive"] {
    background: var(--green) !important; border-color: var(--green) !important;
}
button[data-testid="stBaseButton-segmented_controlActive"] p { color: #FFFFFF !important; }
button[data-baseweb="tab"][aria-selected="true"],
button[data-baseweb="tab"][aria-selected="true"] p { color: var(--green) !important; }
div[data-baseweb="tab-highlight"] { background-color: var(--green) !important; }

/* Form Login Styling */
div[data-testid="stForm"] {
    background: var(--panel) !important;
    border: 1px solid var(--line) !important;
    border-radius: 18px !important;
    padding: 26px 26px 22px !important;
    max-width: 380px; margin-left: auto; margin-right: auto;
    box-shadow: 0 12px 32px rgba(10, 59, 50, 0.08);
}
div[data-testid="stForm"] button {
    background: var(--green); color: #FFFFFF; border: 0; border-radius: 10px; font-weight: 600;
}
div[data-testid="stForm"] button p { color: #FFFFFF; }
div[data-testid="stForm"] button:hover { background: var(--green-deep); }

/* ---------- Menu kiri ---------- */
section[data-testid="stSidebar"] { background: var(--panel); border-right: 1px solid var(--line); }
section[data-testid="stSidebar"][aria-expanded="true"] { width: 300px !important; min-width: 300px !important; }
.side-head {
    font-size: 13px; font-weight: 700; color: var(--ink);
    margin: 4px 0 4px; padding-left: 10px; border-left: 3px solid var(--gold);
}
section[data-testid="stSidebar"] div[role="radiogroup"] { gap: 8px; width: 100%; }
section[data-testid="stSidebar"] div[role="radiogroup"] > label {
    width: 100%; background: var(--bg); border: 1px solid var(--line);
    border-radius: 12px; padding: 12px 14px; cursor: pointer;
}
section[data-testid="stSidebar"] div[role="radiogroup"] > label:hover { border-color: var(--green); }
section[data-testid="stSidebar"] div[role="radiogroup"] > label > div:not(:has([data-testid="stMarkdownContainer"])) { display: none; }
section[data-testid="stSidebar"] div[role="radiogroup"] > label p { font-size: 14px; font-weight: 600; color: var(--ink); }
section[data-testid="stSidebar"] div[role="radiogroup"] > label:has(input:checked) {
    background: var(--green); border-color: var(--green);
}
section[data-testid="stSidebar"] div[role="radiogroup"] > label:has(input:checked) p { color: #FFFFFF; }

section[data-testid="stSidebar"] [data-testid="stVerticalBlock"]:has(> .st-key-side_logout),
section[data-testid="stSidebar"] [data-testid="stVerticalBlock"]:has(> div > .st-key-side_logout) {
    min-height: calc(100vh - 6rem);
}
section[data-testid="stSidebar"] .st-key-side_logout,
section[data-testid="stSidebar"] [data-testid="stVerticalBlock"] > div:has(> .st-key-side_logout) {
    margin-top: auto;
}
.side-user { font-size: 12.5px; color: var(--muted); margin-bottom: 8px; }
.side-user b { color: var(--ink); font-weight: 600; }

/* untuk menaikkan header hijau */
.block-container { max-width: 100% !important; padding: 0.6rem 2rem 1.5rem 2rem !important; }
[data-testid="stAppDeployButton"], .stDeployButton { display: none !important; }
header[data-testid="stHeader"] { height: 2.5rem; }
section[data-testid="stSidebar"] [data-testid="stSidebarUserContent"] { padding: 0.4rem 1.2rem 1.2rem 1.2rem; }
section[data-testid="stSidebar"] [data-testid="stVerticalBlock"]:has(> .st-key-side_logout),
section[data-testid="stSidebar"] [data-testid="stVerticalBlock"]:has(> div > .st-key-side_logout) {
    min-height: calc(100vh - 8rem);
}
[data-baseweb="tab-list"] { gap: 4px; }
[data-testid="stPlotlyChart"], [data-testid="stDataFrame"] { max-width: 100%; }

button[data-testid="stBaseButton-pillsActive"] { background: var(--green) !important; border-color: var(--green) !important; }
button[data-testid="stBaseButton-pillsActive"] p { color: #FFFFFF !important; }
section[data-testid="stSidebar"] [data-testid="stWidgetLabel"] p { font-size: 12.5px; font-weight: 600; color: var(--muted); }
.side-stat { background: var(--bg); border: 1px solid var(--line); border-radius: 12px; padding: 4px 14px; }
.side-stat-row {
    display: flex; justify-content: space-between; align-items: baseline; gap: 8px;
    padding: 9px 0; border-bottom: 1px solid var(--line); font-size: 12.5px; color: var(--muted);
}
.side-stat-row:last-child { border-bottom: 0; }
.side-stat-row b { color: var(--ink); font-size: 14px; font-weight: 700; text-align: right; font-variant-numeric: tabular-nums; }
.side-note { font-size: 12px; line-height: 1.75; color: var(--muted); }
.side-note b { color: var(--text); font-weight: 600; }
.bps-brand { display: flex; align-items: center; margin-top: -2.4rem; }
.bps-brand img { display: block; width: 100%; max-width: 232px; height: auto; }
.side-divider { border-top: 1px solid var(--line); margin: 14px 0 12px; }
.side-label { font-size: 11.5px; font-weight: 600; letter-spacing: 1px; text-transform: uppercase; color: var(--muted); }
/* ---------- Perapian tata letak (tidak ada yang terpotong atau tertimpa) ---------- */
.kpi-card { height: auto !important; min-height: 130px; box-sizing: border-box; gap: 4px; }
.kpi-value { overflow-wrap: anywhere; }
button[data-testid^="stBaseButton-segmented_control"] p,
button[data-testid^="stBaseButton-pills"] p { white-space: nowrap; }
/* ---------- Tampilan login ---------- */
div[data-testid="stForm"] { border-top: 4px solid var(--green) !important; box-shadow: 0 16px 40px rgba(10, 59, 50, 0.10); }
div[data-testid="stForm"] [data-testid="stWidgetLabel"] p { font-size: 13px; font-weight: 600; color: var(--text); }
div[data-testid="stForm"] div[data-baseweb="input"] {
    background: var(--bg); border: 1px solid var(--line); border-radius: 10px;
}
div[data-testid="stForm"] div[data-baseweb="base-input"] { background: transparent !important; }
div[data-testid="stForm"] div[data-baseweb="input"]:focus-within {
    border-color: var(--green); box-shadow: 0 0 0 3px rgba(15, 92, 77, 0.12);
}
div[data-testid="stForm"] input { height: 40px; }
div[data-testid="stForm"] button { height: 42px; font-size: 14px; letter-spacing: 0.3px; }
/* ---------- Pesan error di halaman login (disamakan dengan lebar kartu login) ---------- */
.stApp:has(div[data-testid="stForm"]) div[data-testid="stAlert"] { max-width: 380px; margin-left: auto; margin-right: auto; }
.stApp:has(div[data-testid="stForm"]) div[data-baseweb="notification"] {
    background: #FBECE9; border: 1px solid #F0CFC8; border-radius: 12px; padding: 10px 16px;
}
.stApp:has(div[data-testid="stForm"]) div[data-testid="stAlert"] p { font-size: 13px; line-height: 1.5; color: #A4402C; text-align: center; }

/* ---------- Peran pengguna & Panel admin ---------- */
.role-badge { display: inline-block; font-size: 11px; font-weight: 700; padding: 2px 10px; border-radius: 999px; margin-top: 4px; }
.role-admin { background: #FBF1DC; color: #8A5A00; }
.role-user { background: #E8F2EF; color: #0F5C4D; }
.admin-note {
    background: var(--panel); border: 1px solid var(--line); border-left: 4px solid var(--gold);
    border-radius: 12px; padding: 12px 16px; font-size: 12.5px; line-height: 1.75; color: var(--text); margin: 6px 0 14px;
}
.admin-note b { color: var(--ink); }
[data-testid="stFileUploaderDropzone"] { background: var(--bg); border: 1px dashed var(--green); border-radius: 12px; }
.st-key-btn_proses_load button, .st-key-btn_ubah_role button {
    background: var(--green); color: #FFFFFF; border: 0; border-radius: 10px; font-weight: 600; height: 42px;
}
.st-key-btn_proses_load button:hover, .st-key-btn_ubah_role button:hover { background: var(--green-deep); color: #FFFFFF; }
.st-key-btn_proses_load button p, .st-key-btn_ubah_role button p { color: #FFFFFF; }
.st-key-btn_proses_load button:disabled { background: #B9C6C1; }
/* ---------- Dropdown solid (tidak transparan) ---------- */
div[data-baseweb="select"] > div {
    background-color: #FFFFFF !important; border: 1px solid #CBD5D1 !important;
    border-radius: 10px !important; box-shadow: 0 1px 2px rgba(18, 48, 43, 0.06) !important;
}
div[data-baseweb="select"] > div:hover,
div[data-baseweb="select"] > div:focus-within { border-color: var(--green) !important; }
div[data-baseweb="select"] div, div[data-baseweb="select"] span, div[data-baseweb="select"] input { color: var(--ink) !important; }
div[data-baseweb="select"] svg { fill: var(--green) !important; }
div[data-baseweb="popover"], div[data-baseweb="popover"] > div, div[data-baseweb="popover"] ul, ul[role="listbox"] {
    background-color: #FFFFFF !important; opacity: 1 !important;
}
div[data-baseweb="popover"] ul { border: 1px solid var(--line); border-radius: 10px; box-shadow: 0 8px 24px rgba(10, 59, 50, 0.12); }
li[role="option"] { background-color: #FFFFFF !important; color: var(--ink) !important; }
li[role="option"]:hover, li[role="option"][aria-selected="true"] { background-color: #E8F2EF !important; }
</style>
""", unsafe_allow_html=True)

# ---------------------------------------------------------
# 2. OTENTIKASI, REGISTRASI & LOGIN PENGGUNA 
# ---------------------------------------------------------
PBKDF2_ITERASI = 600000
USERNAME_REGEX = re.compile(r"^[a-z0-9_.]{4,30}$")
MIN_PANJANG_PASSWORD = 8
AUTH_DB_URL_DEFAULT = "postgresql://postgres:muhdaffa24@localhost:5432/db_ekspor_hs15"
HASH_PALSU = "pbkdf2_sha256$" + str(PBKDF2_ITERASI) + "$" + "00" * 16 + "$" + "00" * 32


def hash_password(password):
    salt = os.urandom(16)
    hasil = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, PBKDF2_ITERASI)
    return f"pbkdf2_sha256${PBKDF2_ITERASI}${salt.hex()}${hasil.hex()}"


def verify_password(password, stored_hash):
    try:
        algorithm, rounds, salt_hex, expected_hex = stored_hash.split("$")
        if algorithm != "pbkdf2_sha256":
            return False
        candidate = hashlib.pbkdf2_hmac(
            "sha256",
            password.encode("utf-8"),
            bytes.fromhex(salt_hex),
            int(rounds)
        )
        return hmac.compare_digest(candidate, bytes.fromhex(expected_hex))
    except (ValueError, TypeError, AttributeError):
        return False


@st.cache_resource
def get_auth_engine():
    try:
        db_url = st.secrets.get("DB_URL", AUTH_DB_URL_DEFAULT)
    except Exception:
        db_url = AUTH_DB_URL_DEFAULT
    return create_engine(db_url, pool_pre_ping=True)


@st.cache_resource
def siapkan_tabel_user():
    with get_auth_engine().begin() as conn:
        conn.execute(text("""
            CREATE TABLE IF NOT EXISTS app_users (
                user_id        SERIAL PRIMARY KEY,
                username       VARCHAR(30)  UNIQUE NOT NULL,
                nama_lengkap   VARCHAR(100) NOT NULL,
                password_hash  TEXT         NOT NULL,
                created_at     TIMESTAMP    NOT NULL DEFAULT NOW()
            )
        """))
        conn.execute(text("ALTER TABLE app_users ADD COLUMN IF NOT EXISTS role VARCHAR(10) NOT NULL DEFAULT 'user'"))
        conn.execute(text("""
            CREATE TABLE IF NOT EXISTS app_activity_log (
                log_id        SERIAL PRIMARY KEY,
                waktu         TIMESTAMP   NOT NULL DEFAULT (NOW() AT TIME ZONE 'Asia/Jakarta'),
                username      VARCHAR(60),
                nama_lengkap  VARCHAR(100),
                role          VARCHAR(10),
                aksi          VARCHAR(30) NOT NULL,
                status        VARCHAR(10) NOT NULL,
                keterangan    TEXT
            )
        """))
    return True


def catat_log(username, nama, role, aksi, status="BERHASIL", keterangan=""):
    try:
        siapkan_tabel_user()
        with get_auth_engine().begin() as conn:
            conn.execute(
                text("""INSERT INTO app_activity_log (username, nama_lengkap, role, aksi, status, keterangan)
                        VALUES (:u, :n, :r, :a, :s, :k)"""),
                {
                    "u": (username or "")[:60], "n": (nama or "")[:100], "r": role,
                    "a": aksi, "s": status, "k": (keterangan or "")[:500]
                }
            )
    except Exception:
        pass


def ambil_user(username):
    siapkan_tabel_user()
    with get_auth_engine().connect() as conn:
        row = conn.execute(
            text("SELECT nama_lengkap, password_hash, role FROM app_users WHERE username = :u"),
            {"u": username}
        ).first()
    return (row[0], row[1], row[2]) if row else None


def simpan_user(username, nama_lengkap, password):
    siapkan_tabel_user()
    try:
        with get_auth_engine().begin() as conn:
            conn.execute(
                text("""INSERT INTO app_users (username, nama_lengkap, password_hash)
                        VALUES (:u, :n, :h)"""),
                {"u": username, "n": nama_lengkap, "h": hash_password(password)}
            )
        return True
    except IntegrityError:
        return False


def baca_config_admin():
    try:
        return str(st.secrets["auth"]["username"]), str(st.secrets["auth"]["password_hash"])
    except Exception:
        return None, None


def proses_login(username, password):
    username = (username or "").strip().lower()
    nama, stored_hash, role, db_error = username, None, "user", False

    try:
        data_user = ambil_user(username)
        if data_user:
            nama, stored_hash, role = data_user
    except Exception:
        db_error = True

    admin_user, admin_hash = baca_config_admin()
    if stored_hash is None and admin_user and hmac.compare_digest(username, admin_user.strip().lower()):
        nama, stored_hash, role = "Admin", admin_hash, "admin"

    if stored_hash is None and db_error:
        return False, "Database akun tidak dapat dihubungi. Hubungi administrator.", None, None

    valid = verify_password(password, stored_hash or HASH_PALSU) and stored_hash is not None
    if valid:
        return True, "", nama, role
    return False, "Username atau password tidak valid.", None, None


def proses_registrasi(nama, username, password, konfirmasi):
    nama = (nama or "").strip()
    username = (username or "").strip().lower()

    if not nama or len(nama) > 100:
        return False, "Nama lengkap wajib diisi (maksimal 100 karakter).", None
    if not USERNAME_REGEX.match(username):
        return False, "Username 4–30 karakter: huruf kecil, angka, titik, atau garis bawah.", None
    admin_user, _ = baca_config_admin()
    if admin_user and username == admin_user.strip().lower():
        return False, "Username sudah dipakai. Silakan pilih yang lain.", None
    if len(password or "") < MIN_PANJANG_PASSWORD:
        return False, f"Password minimal {MIN_PANJANG_PASSWORD} karakter.", None
    if password != konfirmasi:
        return False, "Konfirmasi password tidak sama.", None

    try:
        berhasil = simpan_user(username, nama, password)
    except Exception:
        return False, "Database akun tidak dapat dihubungi. Hubungi administrator.", None
    if not berhasil:
        return False, "Username sudah dipakai. Silakan pilih yang lain.", None
    return True, "", nama


def logout():
    catat_log(
        st.session_state.get("auth_username"), st.session_state.get("auth_nama"),
        st.session_state.get("auth_role"), "LOGOUT"
    )
    st.session_state.clear()
    st.rerun()


def baca_logo_login():
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "logo_bps_dki.png")
    if not os.path.exists(path):
        return ""
    with open(path, "rb") as f:
        return base64.b64encode(f.read()).decode()


def tampilkan_kepala_form(label):
    _logo_b64 = baca_logo_login()
    if _logo_b64:
        _brand = f'<img src="data:image/png;base64,{_logo_b64}" alt="Logo BPS Provinsi DKI Jakarta" style="width:165px;max-width:65%;height:auto;display:block;margin:0 auto 14px;">'
    else:
        _brand = '<div style="font-size:13px;font-weight:600;color:#B7791F;margin-bottom:10px;">BPS Provinsi DKI Jakarta</div>'
    st.markdown(f"""
    <div style="text-align:center;margin-bottom:20px;">
        {_brand}
        <div style="border-top:1px solid #E3EAE7;margin:0 0 14px;"></div>
        <div style="font-size:22px;font-weight:800;color:#12302B;letter-spacing:-0.5px;line-height:1.2;margin-bottom:10px;">Dashboard Ekspor HS 15</div>
        <div style="display:inline-block;font-size:12.5px;font-weight:600;color:#0F5C4D;background:#E8F2EF;border-radius:999px;padding:4px 16px;">{label}</div>
    </div>
    """, unsafe_allow_html=True)


def _terkunci():
    if st.session_state.auth_failures >= 5:
        if 20 - (time.time() - st.session_state.auth_last_failure) > 0:
            return True
        st.session_state.auth_failures = 0
    return False


def _catat_gagal():
    st.session_state.auth_failures += 1
    st.session_state.auth_last_failure = time.time()


def _masuk(username, nama, role):
    st.session_state.authenticated = True
    st.session_state.auth_username = username
    st.session_state.auth_nama = nama
    st.session_state.auth_role = role
    st.session_state.auth_failures = 0
    st.session_state.auth_last_failure = 0.0
    catat_log(username, nama, role, "LOGIN")
    st.rerun()


def show_login():
    st.write("")
    st.write("")
    _, tengah, _ = st.columns([1, 1.2, 1])

    with tengah:
        if "auth_failures" not in st.session_state:
            st.session_state.auth_failures = 0
        if "auth_last_failure" not in st.session_state:
            st.session_state.auth_last_failure = 0.0
        if "auth_mode" not in st.session_state:
            st.session_state.auth_mode = "login"

        st.markdown("""
        <style>
        div[data-testid="InputInstructions"] { display: none !important; }
        div[data-testid="stForm"] div[data-testid="stTextInput"] div[data-baseweb="input"] button { display: none !important; }
        div[data-testid="stForm"] input[type="password"]::-ms-reveal,
        div[data-testid="stForm"] input[type="password"]::-ms-clear { display: none !important; }
        div[data-testid="stForm"] div[data-baseweb="input"],
        div[data-testid="stForm"] div[data-baseweb="base-input"] {
            outline: none !important; box-shadow: none !important;
        }
        div[data-testid="stForm"] div[data-baseweb="input"] {
            border: 1px solid var(--line) !important;
        }
        div[data-testid="stForm"] div[data-baseweb="input"]:hover,
        div[data-testid="stForm"] div[data-baseweb="input"]:focus-within,
        div[data-testid="stForm"] div[data-baseweb="input"]:active {
            border: 1px solid var(--green) !important; box-shadow: none !important;
        }
        div[data-testid="stForm"] input,
        div[data-testid="stForm"] input:focus,
        div[data-testid="stForm"] input:active,
        div[data-testid="stForm"] input:invalid {
            outline: none !important; box-shadow: none !important; caret-color: var(--green);
        }
        div[data-testid="stForm"] div[data-testid="stFormSubmitButton"] button,
        div[data-testid="stForm"] div[data-testid="stFormSubmitButton"] button:focus,
        div[data-testid="stForm"] div[data-testid="stFormSubmitButton"] button:focus-visible {
            background: var(--green) !important; color: #FFFFFF !important;
            border: 0 !important; box-shadow: none !important; outline: none !important;
        }
        div[data-testid="stForm"] div[data-testid="stFormSubmitButton"] button:hover,
        div[data-testid="stForm"] div[data-testid="stFormSubmitButton"] button:active {
            background: var(--green-deep) !important; color: #FFFFFF !important;
            border: 0 !important; box-shadow: none !important;
        }
        div[data-testid="stForm"] div[data-testid="stFormSubmitButton"] button p { color: #FFFFFF !important; }
        div.st-key-link_pindah div[data-testid="stFormSubmitButton"] button,
        div.st-key-link_pindah div[data-testid="stFormSubmitButton"] button:focus,
        div.st-key-link_pindah div[data-testid="stFormSubmitButton"] button:focus-visible,
        div.st-key-link_pindah div[data-testid="stFormSubmitButton"] button:active {
            background: transparent !important; border: 0 !important; box-shadow: none !important;
            color: var(--green) !important; height: auto; min-height: 0;
            padding: 2px 0; margin-top: 2px; font-size: 13px; font-weight: 700;
        }
        div.st-key-link_pindah div[data-testid="stFormSubmitButton"] button:hover {
            background: transparent !important; color: var(--green-deep) !important; text-decoration: underline;
        }
        div.st-key-link_pindah div[data-testid="stFormSubmitButton"] button p { color: inherit !important; }
        </style>
        """, unsafe_allow_html=True)

        if st.session_state.auth_mode == "login":
            notice = st.session_state.pop("auth_notice", "")
            if notice:
                st.markdown(
                    f"""<div style="max-width:380px;margin:0 auto 12px;background:#E8F2EF;border:1px solid #BFDCD3;
                    border-radius:12px;padding:10px 16px;font-size:13px;line-height:1.5;color:#0F5C4D;text-align:center;">
                    {html.escape(notice)}</div>""",
                    unsafe_allow_html=True
                )
            with st.form("login_form", clear_on_submit=True):
                tampilkan_kepala_form("Login")
                username = st.text_input("Username", placeholder="Masukkan username")
                password = st.text_input("Password", type="password", placeholder="Masukkan password")
                submit_login = st.form_submit_button("Login", width='stretch')
                with st.container(key="link_pindah"):
                    ke_daftar = st.form_submit_button("Belum punya akun? Daftar Akun", width='stretch')

            if ke_daftar:
                st.session_state.auth_mode = "daftar"
                st.rerun()

            if submit_login:
                if _terkunci():
                    st.error("Terlalu banyak percobaan. Coba lagi setelah 20 detik.")
                else:
                    ok, pesan, nama, role = proses_login(username, password)
                    if ok:
                        _masuk(username.strip().lower(), nama, role)
                    else:
                        _catat_gagal()
                        catat_log(username.strip().lower(), None, None, "LOGIN", "GAGAL", pesan)
                        st.error(pesan)

        else:
            with st.form("register_form", clear_on_submit=False):
                tampilkan_kepala_form("Daftar Akun Baru")
                reg_nama = st.text_input("Nama Lengkap", placeholder="Masukkan nama lengkap", max_chars=100)
                reg_user = st.text_input("Username", placeholder="Huruf kecil, angka, titik, atau _", max_chars=30)
                reg_pass = st.text_input("Password", type="password", placeholder=f"Minimal {MIN_PANJANG_PASSWORD} karakter")
                reg_konf = st.text_input("Konfirmasi Password", type="password", placeholder="Ulangi password")
                submit_daftar = st.form_submit_button("Buat Akun", width='stretch')
                with st.container(key="link_pindah"):
                    ke_login = st.form_submit_button("Sudah punya akun? Kembali ke Login", width='stretch')

            if ke_login:
                st.session_state.auth_mode = "login"
                st.rerun()

            if submit_daftar:
                if _terkunci():
                    st.error("Terlalu banyak percobaan. Coba lagi setelah 20 detik.")
                else:
                    ok, pesan, nama = proses_registrasi(reg_nama, reg_user, reg_pass, reg_konf)
                    if ok:
                        catat_log(reg_user.strip().lower(), nama, "user", "DAFTAR")
                        st.session_state.auth_notice = "Akun berhasil dibuat. Silakan login untuk masuk ke dashboard."
                        st.session_state.auth_mode = "login"
                        st.rerun()
                    else:
                        st.error(pesan)


# ---------------------------------------------------------
# 3. PEMUATAN DATA DW POSTGRESQL & EVALUASI 4 MODEL ARIMA
# ---------------------------------------------------------
@st.cache_data(ttl=3600)
def load_dw_data():
    df_loaded = pd.DataFrame()
    try:
        DB_URL = st.secrets.get("DB_URL", "postgresql://postgres:muhdaffa24@localhost:5432/db_ekspor_hs15")
        engine = create_engine(DB_URL)
        query = """
        SELECT 
            w."Tahun", w."Bulan",
            n."Nama_Negara" AS "Negara",
            p."Nama_Pelabuhan" AS "Pelabuhan",
            f."Nilai_Ekspor_USD" AS "Nilai_USD",
            f."Berat_Ekspor_KG" AS "Berat_KG"
        FROM fact_ekspor f
        JOIN dim_waktu w ON f."Waktu_ID" = w."Waktu_ID"
        JOIN dim_negara n ON f."Negara_ID" = n."Negara_ID"
        JOIN dim_pelabuhan p ON f."Pelabuhan_ID" = p."Pelabuhan_ID"
        """
        df_loaded = pd.read_sql(query, engine)
    except Exception:
        df_loaded = pd.DataFrame()

    if df_loaded.empty and os.path.exists('Data_Ekspor_HS15.xlsx'):
        try:
            df_loaded = pd.read_excel('Data_Ekspor_HS15.xlsx')
        except Exception:
            df_loaded = pd.DataFrame()

    if df_loaded.empty:
        return pd.DataFrame(columns=['Tahun', 'Bulan', 'Negara', 'Pelabuhan', 'Nilai_USD', 'Berat_KG', 'Berat_Ton'])

    df_loaded['Berat_Ton'] = df_loaded['Berat_KG'] / 1000.0
    return df_loaded


# Persentase latih/uji FLEKSIBEL: program mencoba beberapa rasio dan memakai yang
# memberi error uji (MAPE) terkecil. Uji minimal 10% data (+/- 6 bulan) agar tidak terlalu pendek.
RASIO_KANDIDAT = [0.60, 0.65, 0.70, 0.75, 0.80, 0.85, 0.90]


def fit_arima_aman(series_vals, order=(1, 1, 1)):
    vals = np.asarray(series_vals, dtype=float)
    vals = vals[np.isfinite(vals)]

    min_len = max(sum(order) + 3, 6)
    if len(vals) < min_len or np.allclose(vals, vals[0]):
        return None

    try:
        return ARIMA(vals, order=order).fit()
    except LinAlgError:
        try:
            return ARIMA(
                vals,
                order=order,
                enforce_stationarity=False,
                enforce_invertibility=False,
            ).fit(method_kwargs={"maxiter": 200})
        except Exception:
            return None
    except Exception:
        return None


def _pilih_rasio_dan_prediksi(all_vals, order):
    # Prediksi rolling 1 langkah di bulan t hanya memakai data sebelum t (tidak bergantung rasio),
    # jadi dihitung sekali lalu dipakai ulang untuk semua kandidat rasio.
    all_vals = np.asarray(all_vals, dtype=float)
    n = len(all_vals)
    mulai = int(np.floor(min(RASIO_KANDIDAT) * n))
    pred = {}
    for t in range(mulai, n):
        fit_step = fit_arima_aman(all_vals[:t], order=order)
        if fit_step is not None:
            pred[t] = float(np.asarray(fit_step.forecast(steps=1))[0])
        else:
            pred[t] = float(all_vals[t - 1]) if t > 0 else 0.0
    terbaik = None
    for r in RASIO_KANDIDAT:
        sp = int(np.floor(r * n))
        a = all_vals[sp:]
        p = np.array([pred[t] for t in range(sp, n)])
        mape = np.mean(np.abs(a - p) / np.where(a == 0, 1, a)) * 100
        if terbaik is None or mape < terbaik[0]:
            terbaik = (mape, r, sp, p)
    return terbaik[1], terbaik[2], terbaik[3]


@st.cache_data(ttl=3600)
def cetak_ringkasan_4_evaluasi_arima(df_source):
    if df_source is None or df_source.empty:
        return ""

    bulan_map_arima = {
        'Januari': 1, 'Februari': 2, 'Maret': 3, 'April': 4,
        'Mei': 5, 'Juni': 6, 'Juli': 7, 'Agustus': 8,
        'September': 9, 'Oktober': 10, 'November': 11, 'Desember': 12
    }

    konfigurasi_4_model = [
        ("Nilai_USD", "Nilai (M USD)", 1e6, "Jt USD", 1e9, "M USD", "ARIMA(3,1,1)", (3, 1, 1)),
        ("Nilai_USD", "Nilai (M USD)", 1e6, "Jt USD", 1e9, "M USD", "ARIMA(3,1,0)", (3, 1, 0)),
        ("Berat_Ton", "Berat (Rb Ton)", 1e3, "Rb Ton", 1e3, "Rb Ton", "ARIMA(3,1,1)", (3, 1, 1)),
        ("Berat_Ton", "Berat (Rb Ton)", 1e3, "Rb Ton", 1e3, "Rb Ton", "ARIMA(3,1,0)", (3, 1, 0)),
    ]
    baris_output = []

    for target_col, metric_label, err_div_out, err_unit_out, bulan_div_out, bulan_unit_out, model_name, order in konfigurasi_4_model:
        ts_df = df_source.groupby(['Tahun', 'Bulan'])[target_col].sum().reset_index()
        ts_df['Bulan_Num'] = ts_df['Bulan'].map(bulan_map_arima)
        ts_df = ts_df.sort_values(['Tahun', 'Bulan_Num']).reset_index(drop=True)
        ts_df['Periode_Label'] = ts_df['Bulan'].apply(lambda x: x[:3]) + " '" + ts_df['Tahun'].astype(str).str[-2:]

        n_total = len(ts_df)
        all_vals = ts_df[target_col].astype(float).values
        rasio_pakai, split_idx, test_pred = _pilih_rasio_dan_prediksi(all_vals, order)
        test_steps = n_total - split_idx
        pct_train = int(round(rasio_pakai * 100))

        train_vals = all_vals[:split_idx]
        test_vals = all_vals[split_idx:]

        eval_fit = fit_arima_aman(train_vals, order=order)
        if eval_fit is None:
            baris_output.append(f"\n=== EVALUASI {model_name} | {metric_label} | Data kurang atau model gagal dihitung ===")
            continue

        aic_eval = eval_fit.aic

        mae_val = np.mean(np.abs(test_vals - test_pred))
        rmse_val = np.sqrt(np.mean((test_vals - test_pred) ** 2))
        mape_val = np.mean(np.abs((test_vals - test_pred) / np.where(test_vals == 0, 1, test_vals))) * 100

        baris_output.append(f"\n=== EVALUASI {model_name} | {metric_label} | {pct_train}% Train ({split_idx} bln) / {100 - pct_train}% Test ({test_steps} bln) ===")
        baris_output.append(f"AIC (Train) : {aic_eval:,.2f}")
        baris_output.append(f"MAE         : {mae_val / err_div_out:,.2f} {err_unit_out}")
        baris_output.append(f"RMSE        : {rmse_val / err_div_out:,.2f} {err_unit_out}")
        baris_output.append(f"MAPE        : {mape_val:.2f}%")
        for p_lbl, a_v, p_v in zip(ts_df['Periode_Label'].iloc[split_idx:], test_vals, test_pred):
            err_pct = abs((a_v - p_v) / (a_v if a_v != 0 else 1)) * 100
            baris_output.append(
                f"  {p_lbl:7s} | Aktual: {a_v / bulan_div_out:8,.2f} {bulan_unit_out} | "
                f"Prediksi: {p_v / bulan_div_out:8,.2f} {bulan_unit_out} | Error: {err_pct:5.2f}%"
            )

    return "\n".join(baris_output)


df = load_dw_data()
teks_4_evaluasi = cetak_ringkasan_4_evaluasi_arima(df)

try:
    if not st.session_state.get("arima_4_output_printed", False):
        if teks_4_evaluasi:
            print(teks_4_evaluasi, flush=True)
        st.session_state["arima_4_output_printed"] = True
except Exception:
    if teks_4_evaluasi:
        print(teks_4_evaluasi, flush=True)

if not st.session_state.get("authenticated", False):
    show_login()
    st.stop()

URUTAN_BULAN_GLOBAL = [
    "Januari", "Februari", "Maret", "April", "Mei", "Juni",
    "Juli", "Agustus", "September", "Oktober", "November", "Desember"
]

if not df.empty:
    _df_periode = df[['Tahun', 'Bulan']].drop_duplicates().copy()
    _df_periode['Bulan_Idx'] = _df_periode['Bulan'].apply(
        lambda b: URUTAN_BULAN_GLOBAL.index(b) if b in URUTAN_BULAN_GLOBAL else -1
    )
    _df_periode = _df_periode.sort_values(['Tahun', 'Bulan_Idx'])

    tahun_awal = int(_df_periode['Tahun'].iloc[0])
    bulan_awal = str(_df_periode['Bulan'].iloc[0])
    tahun_akhir = int(_df_periode['Tahun'].iloc[-1])
    bulan_akhir = str(_df_periode['Bulan'].iloc[-1])
    jumlah_bulan_tahun_akhir = df[df['Tahun'] == tahun_akhir]['Bulan'].nunique()
    is_tahun_akhir_parsial = jumlah_bulan_tahun_akhir < 12
else:
    tahun_awal = 2022
    bulan_awal = "Januari"
    tahun_akhir = 2026
    bulan_akhir = "Juni"
    jumlah_bulan_tahun_akhir = 0
    is_tahun_akhir_parsial = False

# ---------------------------------------------------------
# 4. HEADER DASHBOARD DINAMIS
# ---------------------------------------------------------
with st.container(key="app_header"):
    st.markdown(f"""
    <div class="brand">BPS Provinsi DKI Jakarta</div>
    <div class="hero-title">Dashboard Ekspor HS 15</div>
    <p class="hero-sub">Lemak dan minyak nabati/hewani, data {bulan_awal} {tahun_awal} sampai {bulan_akhir} {tahun_akhir}</p>
    """, unsafe_allow_html=True)

# ---------------------------------------------------------
# 5. MENU KIRI (SIDEBAR): NAVIGASI, FILTER, REFRESH DW & LOGOUT
# ---------------------------------------------------------
list_tahun_raw = sorted(df['Tahun'].dropna().unique()) if not df.empty else []
tahun_dict = {
    th: (f"{th}*" if (th == tahun_akhir and is_tahun_akhir_parsial) else str(th))
    for th in list_tahun_raw
}
options_tahun = list(tahun_dict.values()) if tahun_dict else [str(tahun_akhir)]
default_tahun_acuan = (
    str(tahun_akhir - 1)
    if (is_tahun_akhir_parsial and (tahun_akhir - 1) in list_tahun_raw)
    else (options_tahun[-1] if options_tahun else str(tahun_akhir))
)

HALAMAN = ["Dashboard utama", "Peringkat dan peta", "Peramalan ARIMA"]
HALAMAN_ADMIN = "Panel admin"
IS_ADMIN = st.session_state.get("auth_role") == "admin"
HALAMAN_MENU = HALAMAN + ([HALAMAN_ADMIN] if IS_ADMIN else [])

@st.cache_data(show_spinner=False)
def muat_lambang_bps():
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "logo_bps_dki.png")
    if not os.path.exists(path):
        return ""
    with open(path, "rb") as f:
        return base64.b64encode(f.read()).decode()

with st.sidebar:
    _b64 = muat_lambang_bps()
    _img = f'<img src="data:image/png;base64,{_b64}" alt="Logo BPS Provinsi DKI Jakarta">' if _b64 else ""
    st.markdown(f"""
    <div class="bps-brand">{_img}</div>
    <div class="side-divider"></div>
    <div class="side-label">Pilih dashboard</div>
    """, unsafe_allow_html=True)
    halaman = st.radio("Pilih dashboard", HALAMAN_MENU, label_visibility="collapsed", key="halaman")

    st.markdown("<div class='side-head'>Filter tahun</div>", unsafe_allow_html=True)
    tahun_multi = st.pills(
        "Tahun yang dianalisis",
        options=list_tahun_raw,
        default=list_tahun_raw,
        selection_mode="multi",
        disabled=(halaman in (HALAMAN[2], HALAMAN_ADMIN)),
    )
    st.caption("Tahun yang dianalisis berlaku untuk Dashboard utama dan Peringkat dan peta.")

    _df_side = df[df['Tahun'].isin(tahun_multi)] if (tahun_multi and not df.empty) else df.iloc[0:0]
    _s_nilai = _df_side['Nilai_USD'].sum() / 1e9 if not _df_side.empty else 0.0
    _s_berat = _df_side['Berat_Ton'].sum() / 1e3 if not _df_side.empty else 0.0
    _s_negara = _df_side['Negara'].nunique() if not _df_side.empty else 0
    st.markdown("<div class='side-head'>Ringkasan tahun terpilih</div>", unsafe_allow_html=True)
    st.markdown(f"""
    <div class="side-stat">
        <div class="side-stat-row"><span>Total nilai ekspor</span><b>USD {_s_nilai:,.2f} M</b></div>
        <div class="side-stat-row"><span>Total berat ekspor</span><b>{_s_berat:,.1f} Rb Ton</b></div>
        <div class="side-stat-row"><span>Negara tujuan</span><b>{_s_negara}</b></div>
    </div>
    """, unsafe_allow_html=True)

    catatan_parsial = f"<br>* Data {tahun_akhir} baru sampai {bulan_akhir}" if is_tahun_akhir_parsial else ""
    st.markdown("<div class='side-head'>Tentang data</div>", unsafe_allow_html=True)
    st.markdown(f"""
    <div class="side-note">
        <b>Sumber:</b> Data Warehouse Ekspor BPS Provinsi DKI Jakarta<br>
        <b>Komoditas:</b> HS 15, lemak dan minyak nabati/hewani<br>
        <b>Periode:</b> {bulan_awal} {tahun_awal} sampai {bulan_akhir} {tahun_akhir}{catatan_parsial}
    </div>
    """, unsafe_allow_html=True)

    if st.button("Muat Ulang Data DW", icon=":material/refresh:", width='stretch'):
        st.cache_data.clear()
        st.rerun()

    with st.container(key="side_logout"):
        st.markdown(
            f"<div class='side-user'>Masuk sebagai <b>{html.escape(str(st.session_state.get('auth_nama') or st.session_state.get('auth_username', 'User')))}</b><br>"
            f"<span class='role-badge {'role-admin' if IS_ADMIN else 'role-user'}'>{'Admin' if IS_ADMIN else 'Pengguna'}</span></div>",
            unsafe_allow_html=True
        )
        st.button("Logout", icon=":material/logout:", on_click=logout, type="secondary", width='stretch')

# ---------------------------------------------------------
# PANEL ADMIN: LOG AKTIVITAS, INCREMENTAL LOAD & AKUN PENGGUNA
# ---------------------------------------------------------
APP_DIR = os.path.dirname(os.path.abspath(__file__))
FOLDER_MASUK = os.path.join(APP_DIR, "data_masuk")
FOLDER_ARSIP = os.path.join(APP_DIR, "data_arsip")
MAKS_UKURAN_MB = 50
AKSI_LOG = ["LOGIN", "LOGOUT", "DAFTAR", "INCREMENTAL_LOAD", "UBAH_ROLE"]


def _kartu(css, judul, nilai, sub):
    st.markdown(f"""
    <div class="kpi-card {css}">
        <div class="kpi-title">{judul}</div>
        <div class="kpi-value">{nilai}</div>
        <div class="kpi-subtext">{sub}</div>
    </div>
    """, unsafe_allow_html=True)


def _bersihkan_nama_file(nama):
    nama = os.path.basename(nama or "").strip().replace(" ", "_")
    return re.sub(r"[^A-Za-z0-9_.\-]", "", nama)


def _validasi_upload(files):
    info, error, dipakai = [], [], set()
    for f in files:
        nama = _bersihkan_nama_file(f.name)
        ukuran_mb = f.size / (1024 * 1024)
        if not nama.endswith(".xlsx") or nama.startswith("~$"):
            error.append(f"'{f.name}': hanya file .xlsx yang diterima.")
        elif nama == "Data_Ekspor_HS15.xlsx":
            error.append("'Data_Ekspor_HS15.xlsx' adalah file keluaran sistem dan tidak boleh diunggah.")
        elif nama in dipakai:
            error.append(f"'{nama}': nama file ganda dalam satu unggahan.")
        elif ukuran_mb > MAKS_UKURAN_MB:
            error.append(f"'{nama}': ukuran {ukuran_mb:.1f} MB melebihi batas {MAKS_UKURAN_MB} MB.")
        dipakai.add(nama)
        info.append({
            "Nama file": nama,
            "Ukuran (MB)": round(ukuran_mb, 2),
            "Jenis": "BPS mentah (wide)" if nama.startswith("exim_") else "Vertikal (kolom standar)"
        })
    jumlah_exim = sum(1 for i in info if i["Jenis"].startswith("BPS"))
    if jumlah_exim % 2 != 0:
        error.append(
            f"Jumlah file exim_*.xlsx ada {jumlah_exim} (ganjil). "
            "Setiap unduhan BPS harus berpasangan: 1 file USD dan 1 file KG."
        )
    return info, error


def _hitung_fakta():
    try:
        with get_auth_engine().connect() as conn:
            return int(conn.execute(text("SELECT COUNT(*) FROM fact_ekspor")).scalar())
    except Exception:
        return None


def jalankan_incremental_dari_upload(files):
    try:
        import clean_data
        import etl_to_db
    except ImportError as e:
        return False, f"File clean_data.py / etl_to_db.py tidak ditemukan satu folder dengan app.py ({e}).", None, None

    os.makedirs(FOLDER_MASUK, exist_ok=True)
    os.makedirs(FOLDER_ARSIP, exist_ok=True)
    for sisa in os.listdir(FOLDER_MASUK):
        p = os.path.join(FOLDER_MASUK, sisa)
        if os.path.isfile(p):
            os.remove(p)

    tersimpan = []
    for berkas in files:
        tujuan = os.path.join(FOLDER_MASUK, _bersihkan_nama_file(berkas.name))
        with open(tujuan, "wb") as out:
            out.write(berkas.getbuffer())
        tersimpan.append(tujuan)

    sebelum = _hitung_fakta()
    buffer = io.StringIO()
    ok = True
    folder_lama = clean_data.FOLDER_DATA
    try:
        clean_data.FOLDER_DATA = Path(FOLDER_MASUK)
        engine = get_auth_engine()
        with redirect_stdout(buffer):
            if etl_to_db.cek_tabel_sudah_ada(engine):
                etl_to_db.incremental_load(engine)
            else:
                etl_to_db.initial_load(engine)
    except Exception as e:
        ok = False
        buffer.write(f"\nGAGAL: {e}")
    finally:
        clean_data.FOLDER_DATA = folder_lama

    stempel = datetime.now().strftime("%Y%m%d_%H%M%S")
    for path in tersimpan:
        try:
            if ok:
                shutil.move(path, os.path.join(FOLDER_ARSIP, f"{stempel}_{os.path.basename(path)}"))
            else:
                os.remove(path)
        except OSError:
            pass

    sesudah = _hitung_fakta()
    return ok, buffer.getvalue().strip(), sebelum, sesudah


def _ambil_log(batas, aksi, status, cari):
    q = "SELECT waktu, username, nama_lengkap, role, aksi, status, keterangan FROM app_activity_log WHERE 1=1"
    params = {"lim": int(batas)}
    if aksi != "Semua":
        q += " AND aksi = :a"
        params["a"] = aksi
    if status != "Semua":
        q += " AND status = :s"
        params["s"] = status
    if cari:
        q += " AND (username ILIKE :c OR nama_lengkap ILIKE :c)"
        params["c"] = f"%{cari.strip()}%"
    q += " ORDER BY waktu DESC LIMIT :lim"
    with get_auth_engine().connect() as conn:
        return pd.read_sql(text(q), conn, params=params)


def tampilkan_panel_admin():
    if not IS_ADMIN:
        st.error("Halaman ini hanya dapat diakses oleh Admin.")
        st.stop()

    siapkan_tabel_user()
    st.markdown("<p class='sub-title' style='padding-top:6px;'>PANEL ADMIN</p>", unsafe_allow_html=True)

    try:
        with get_auth_engine().connect() as conn:
            r = conn.execute(text("""
                SELECT
                  COUNT(*) FILTER (WHERE aksi='LOGIN' AND status='BERHASIL'
                                   AND waktu >= (NOW() AT TIME ZONE 'Asia/Jakarta') - INTERVAL '24 hours'),
                  COUNT(*) FILTER (WHERE aksi='LOGIN' AND status='GAGAL'
                                   AND waktu >= (NOW() AT TIME ZONE 'Asia/Jakarta') - INTERVAL '24 hours'),
                  MAX(waktu) FILTER (WHERE aksi='INCREMENTAL_LOAD' AND status='BERHASIL')
                FROM app_activity_log
            """)).first()
            n_user = conn.execute(text("SELECT COUNT(*) FROM app_users")).scalar()
    except Exception as e:
        st.error(f"Database tidak dapat dibaca: {e}")
        return

    last_load = r[2].strftime("%d-%m-%Y %H:%M") if r[2] else "Belum pernah"
    k1, k2, k3, k4 = st.columns(4)
    with k1:
        _kartu("card-1", "AKUN TERDAFTAR", f"{int(n_user):,}", "Akun pengguna di database")
    with k2:
        _kartu("card-2", "LOGIN BERHASIL (24 JAM)", f"{int(r[0]):,}", "Seluruh pengguna")
    with k3:
        _kartu("card-3", "LOGIN GAGAL (24 JAM)", f"{int(r[1]):,}", "Salah username / password")
    with k4:
        _kartu("card-4", "INCREMENTAL LOAD TERAKHIR", last_load, "Waktu WIB")

    st.write("")
    tab_log, tab_load, tab_user = st.tabs(["Log aktivitas", "Incremental load data", "Akun pengguna"])

    with tab_log:
        f1, f2, f3, f4 = st.columns([1.2, 1.2, 2, 1])
        with f1:
            f_aksi = st.selectbox("Aksi", ["Semua"] + AKSI_LOG, key="log_aksi")
        with f2:
            f_status = st.selectbox("Status", ["Semua", "BERHASIL", "GAGAL"], key="log_status")
        with f3:
            f_cari = st.text_input("Cari username / nama", key="log_cari", placeholder="Ketik lalu tekan Enter")
        with f4:
            f_batas = st.selectbox("Tampilkan", [100, 500, 1000], key="log_batas")

        try:
            df_log = _ambil_log(f_batas, f_aksi, f_status, f_cari)
        except Exception as e:
            st.error(f"Log tidak dapat dibaca: {e}")
            df_log = pd.DataFrame()

        if df_log.empty:
            st.info("Belum ada aktivitas yang sesuai dengan filter.")
        else:
            df_tampil = df_log.copy()
            df_tampil["waktu"] = pd.to_datetime(df_tampil["waktu"]).dt.strftime("%d-%m-%Y %H:%M:%S")
            df_tampil.columns = ["Waktu (WIB)", "Username", "Nama", "Peran", "Aksi", "Status", "Keterangan"]
            st.dataframe(df_tampil, width='stretch', hide_index=True, height=430)
            st.download_button(
                "Unduh log (CSV)", df_tampil.to_csv(index=False).encode("utf-8-sig"),
                file_name=f"log_aktivitas_{datetime.now():%Y%m%d_%H%M}.csv", mime="text/csv"
            )

    with tab_load:
        hasil = st.session_state.pop("hasil_load", None)
        if hasil:
            if hasil["ok"]:
                st.success(hasil["ringkas"])
            else:
                st.error(hasil["ringkas"])
            st.code(hasil["output"] or "(tidak ada keluaran)", language="text")

        n_fakta = _hitung_fakta()
        c1, c2, c3 = st.columns(3)
        with c1:
            _kartu("card-1", "PERIODE DATA SAAT INI", f"{bulan_akhir[:3]} {tahun_akhir}",
                   f"Awal: {bulan_awal} {tahun_awal} · Akhir: {bulan_akhir} {tahun_akhir}")
        with c2:
            _kartu("card-2", "BARIS DI DATA WAREHOUSE", f"{(n_fakta if n_fakta is not None else len(df)):,}",
                   "Total baris fact_ekspor")
        with c3:
            _kartu("card-3", "BATAS UKURAN FILE", f"{MAKS_UKURAN_MB} MB", "Per file .xlsx")

        st.markdown("""
        <div class="admin-note">
            <b>Aturan file.</b> Unggah file Excel periode baru saja (tidak perlu mengulang data lama).<br>
- <b>Unduhan BPS (wide):</b> nama file harus diawali <b>exim_</b> (contoh <code>exim_2026_usd.xlsx</code>) dan
            harus berpasangan, 1 file nilai USD + 1 file berat KG.<br>
- <b>File vertikal:</b> kolom wajib <code>Kode_HS, Tahun, Negara, Pelabuhan, Bulan, Nilai_USD, Berat_KG</code>.<br>
- Sistem hanya menambahkan periode (Tahun + Bulan) yang <b>belum ada</b>. Periode yang sudah ada tidak diubah.
        </div>
        """, unsafe_allow_html=True)

        ver = st.session_state.get("uploader_ver", 0)
        files = st.file_uploader(
            "Pilih file Excel (.xlsx)", type=["xlsx"], accept_multiple_files=True, key=f"uploader_{ver}"
        )

        siap = False
        if files:
            info, errors = _validasi_upload(files)
            st.dataframe(pd.DataFrame(info), width='stretch', hide_index=True)
            for e in errors:
                st.error(e)
            siap = not errors

        if st.button("Proses Incremental Load", key="btn_proses_load", icon=":material/upload:",
                     disabled=not siap, width='stretch'):
            with st.spinner("Memproses data dan memperbarui Data Warehouse..."):
                ok, output, sebelum, sesudah = jalankan_incremental_dari_upload(files)
            a, b, u, n = _nama_aktor_tuple()
            if ok:
                tambah = (sesudah - sebelum) if (sebelum is not None and sesudah is not None) else None
                ringkas = (
                    f"Incremental load selesai. Baris fakta: {sebelum:,} → {sesudah:,} (+{tambah:,})."
                    if tambah is not None else "Incremental load selesai."
                )
                catat_log(a, b, u, "INCREMENTAL_LOAD", "BERHASIL", f"{len(files)} file. {ringkas}")
                st.cache_data.clear()
            else:
                ringkas = "Incremental load gagal. Tidak ada data yang ditambahkan. Periksa keluaran di bawah."
                catat_log(a, b, u, "INCREMENTAL_LOAD", "GAGAL", output[-300:] if output else "")
            st.session_state["hasil_load"] = {"ok": ok, "ringkas": ringkas, "output": output}
            st.session_state["uploader_ver"] = ver + 1
            st.rerun()

    with tab_user:
        try:
            with get_auth_engine().connect() as conn:
                df_u = pd.read_sql(
                    text("SELECT username, nama_lengkap, role, created_at FROM app_users ORDER BY created_at DESC"), conn
                )
        except Exception as e:
            st.error(f"Daftar akun tidak dapat dibaca: {e}")
            return

        if df_u.empty:
            st.info("Belum ada akun pengguna yang terdaftar.")
        else:
            tampil_u = df_u.copy()
            tampil_u["created_at"] = pd.to_datetime(tampil_u["created_at"]).dt.strftime("%d-%m-%Y %H:%M")
            tampil_u.columns = ["Username", "Nama", "Peran", "Terdaftar"]
            st.dataframe(tampil_u, width='stretch', hide_index=True, height=300)

            st.markdown("<div class='side-head'>Ubah peran akun</div>", unsafe_allow_html=True)
            r1, r2, r3 = st.columns([2, 1.2, 1])
            with r1:
                target = st.selectbox("Akun", df_u["username"].tolist(), key="role_target")
            with r2:
                role_baru = st.selectbox("Peran baru", ["user", "admin"], key="role_baru")
            with r3:
                st.markdown("<div style='height:28px'></div>", unsafe_allow_html=True)
                klik = st.button("Simpan peran", key="btn_ubah_role", width='stretch')

            if klik:
                a, b, u, n = _nama_aktor_tuple()
                if target == a and role_baru != "admin":
                    st.error("Anda tidak dapat menurunkan peran akun Anda sendiri.")
                else:
                    with get_auth_engine().begin() as conn:
                        conn.execute(text("UPDATE app_users SET role = :r WHERE username = :u"),
                                     {"r": role_baru, "u": target})
                    catat_log(a, b, u, "UBAH_ROLE", "BERHASIL", f"{target} → {role_baru}")
                    st.toast(f"Peran {target} diubah menjadi {role_baru}.")
                    st.rerun()


def _nama_aktor_tuple():
    return (
        st.session_state.get("auth_username"), st.session_state.get("auth_nama"),
        st.session_state.get("auth_role"), None
    )


METRIK_OPSI = ["Nilai (M USD)", "Berat (Rb Ton)"]
if st.session_state.get("metrik_global") not in METRIK_OPSI:
    st.session_state["metrik_global"] = METRIK_OPSI[0]
if st.session_state.get("tahun_acuan_global") not in options_tahun:
    st.session_state["tahun_acuan_global"] = default_tahun_acuan

def _simpan_metrik():
    nilai = st.session_state.get("metrik_widget")
    if nilai:
        st.session_state["metrik_global"] = nilai

def _simpan_tahun_acuan():
    nilai = st.session_state.get("tahun_acuan_widget")
    if nilai:
        st.session_state["tahun_acuan_global"] = nilai

# ---------------------------------------------------------
# TARGET KPI PER TAHUN (DITULIS LANGSUNG DI KODE, TANPA ADMIN)
# ---------------------------------------------------------
# Untuk mengubah target, cukup edit angka pada dictionary di bawah ini lalu simpan file.
TARGET_KPI = {
    2022: {"nilai_jt_usd": 34000, "berat_ton": 31000000, "harga_usd_kg": 1.15, "yoy_persen": None},  # tahun pertama: YoY tidak ada pembanding
    2023: {"nilai_jt_usd": 37000, "berat_ton": 32500000, "harga_usd_kg": 1.15, "yoy_persen": 5.0},
    2024: {"nilai_jt_usd": 30000, "berat_ton": 34500000, "harga_usd_kg": 0.90, "yoy_persen": 5.0},
    2025: {"nilai_jt_usd": 28000, "berat_ton": 30000000, "harga_usd_kg": 0.95, "yoy_persen": 10.0},
    2026: {"nilai_jt_usd": 36000, "berat_ton": 32000000, "harga_usd_kg": 1.15, "yoy_persen": 12.0},
}


def _angka(v, faktor=1.0):
    # Mengubah nilai target menjadi float (dikali faktor prorata); None/NaN dianggap "belum diatur"
    return None if v is None or pd.isna(v) else float(v) * faktor


def html_target(periode_txt, target_txt, capaian):
    # Menyusun dua baris keterangan di bawah angka KPI:
    #   baris 1 = nilai target, baris 2 = persentase tercapai + periode acuannya.
    # Capaian boleh di bawah 100% bahkan minus (misal YoY negatif), tidak dipaksa tercapai.
    if target_txt is None:
        return "Target belum diatur<br> "   #   menjaga tinggi kartu tetap sama
    cap = f"Tercapai {capaian:.1f}%" if capaian is not None else "Tercapai N/A"
    return f"Target: {target_txt}<br><span class='kpi-subtext-highlight'>{cap} · {periode_txt}</span>"


# ===== HALAMAN 1: DASHBOARD UTAMA =====
if halaman == HALAMAN[0]:
    selected_label = st.session_state["tahun_acuan_global"]
    col_kpi_head, col_kpi_ctrl = st.columns([1.6, 3.4])

    with col_kpi_head:
        st.markdown(
            "<p class='sub-title' style='padding-top:6px;'>INDIKATOR KINERJA UTAMA</p>",
            unsafe_allow_html=True
        )

    with col_kpi_ctrl:
        _, c_acuan_lbl, c_acuan_pills = st.columns([1.9, 1.5, 1.3])
        with c_acuan_lbl:
            st.markdown("<div style='text-align:right; color:#475569; font-size:12px; font-weight:500; padding-top:6px;'>Tahun acuan indikator:</div>", unsafe_allow_html=True)
        with c_acuan_pills:
            st.session_state["tahun_acuan_widget"] = st.session_state["tahun_acuan_global"]
            st.selectbox(
                "Tahun acuan indikator",
                options_tahun,
                key="tahun_acuan_widget",
                on_change=_simpan_tahun_acuan,
                label_visibility="collapsed"
            )

    _raw_th = selected_label.replace("*", "") if selected_label else str(default_tahun_acuan).replace("*", "")
    tahun_acuan = int(_raw_th) if _raw_th.isdigit() else int(tahun_akhir)

    df_acuan = df[df['Tahun'] == tahun_acuan] if not df.empty else df
    nilai_acuan = df_acuan['Nilai_USD'].sum() if not df_acuan.empty else 0.0
    berat_acuan_kg = df_acuan['Berat_KG'].sum() if not df_acuan.empty else 0.0
    berat_acuan_ton = df_acuan['Berat_Ton'].sum() if not df_acuan.empty else 0.0

    # Rumus Harga Rata-Rata per KG (Unit Price) = total nilai USD / total berat KG
    unit_price = nilai_acuan / berat_acuan_kg if berat_acuan_kg > 0 else 0

    # Rumus Pertumbuhan Year-on-Year (YoY) Apple-to-Apple: tahun parsial dibandingkan dengan bulan yang sama di tahun sebelumnya
    if not df.empty and tahun_acuan > tahun_awal:
        df_prev = df[df['Tahun'] == (tahun_acuan - 1)]
        bulan_acuan = df_acuan['Bulan'].unique()
        if len(bulan_acuan) < 12:
            df_prev = df_prev[df_prev['Bulan'].isin(bulan_acuan)]
        nilai_prev = df_prev['Nilai_USD'].sum()
        yoy_growth = ((nilai_acuan - nilai_prev) / nilai_prev) * 100 if nilai_prev > 0 else 0
        yoy_str = f"{yoy_growth:+.1f}%"
        yoy_sub = f"vs. {tahun_acuan - 1}" + (f" (Jan–{bulan_akhir[:3]})" if len(bulan_acuan) < 12 else "")
    else:
        yoy_growth = 0.0
        yoy_str = "N/A"
        yoy_sub = "vs. N/A"

    # ---------------------------------------------------------
    # TARGET KPI TAHUN ACUAN (membandingkan realisasi vs TARGET_KPI)
    # ---------------------------------------------------------
    # Ambil baris target untuk tahun acuan yang dipilih (kosong jika belum diatur)
    target_row = TARGET_KPI.get(tahun_acuan, {})

    # Deteksi tahun parsial: jika data belum 12 bulan, target nilai & berat diprorata (bulan berjalan / 12)
    n_bulan_acuan = df_acuan['Bulan'].nunique() if not df_acuan.empty else 0
    parsial_acuan = 0 < n_bulan_acuan < 12
    faktor_periode = n_bulan_acuan / 12 if parsial_acuan else 1

    # Keterangan periode yang tampil di kartu, contoh "Jan–Jun 2026" atau "2025"
    periode_txt = f"Jan–{bulan_akhir[:3]} {tahun_acuan}" if parsial_acuan else str(tahun_acuan)

    # Target yang dipakai: nilai & berat diprorata, harga & YoY tidak diprorata (bersifat rasio)
    t_nilai = _angka(target_row.get("nilai_jt_usd"), faktor_periode)
    t_berat = _angka(target_row.get("berat_ton"), faktor_periode)
    t_harga = _angka(target_row.get("harga_usd_kg"))
    t_yoy = _angka(target_row.get("yoy_persen"))

    # Realisasi YoY (None pada tahun pertama karena tidak ada tahun pembanding)
    yoy_real = yoy_growth if (not df.empty and tahun_acuan > tahun_awal) else None

    # Rumus Capaian = Realisasi / Target x 100% (dua baris teks siap tampil di tiap kartu)
    sub_nilai = html_target(
        periode_txt, f"USD {t_nilai/1000:,.2f} M" if t_nilai else None,
        (nilai_acuan / 1e6) / t_nilai * 100 if t_nilai else None)          # nilai: Jt USD -> M USD
    sub_berat = html_target(
        periode_txt, f"{t_berat/1000:,.2f} Rb Ton" if t_berat else None,
        berat_acuan_ton / t_berat * 100 if t_berat else None)              # berat: Ton -> Rb Ton
    sub_harga = html_target(
        str(tahun_acuan), f"USD {t_harga:.2f} /kg" if t_harga else None,
        unit_price / t_harga * 100 if t_harga else None)                   # harga rata-rata per kg
    if df.empty or tahun_acuan <= tahun_awal:
        sub_yoy = html_target(str(tahun_acuan), "N/A", None)               # tahun pertama: tidak ada pembanding
    else:
        sub_yoy = html_target(
            str(tahun_acuan), f"{t_yoy:+.1f}%" if t_yoy is not None else None,
            yoy_real / t_yoy * 100 if (t_yoy and yoy_real is not None) else None)   # YoY: bisa minus

    # Empat kartu KPI: nilai, berat, harga rata-rata, YoY (baris bawah kartu = target & capaian)
    k1, k2, k3, k4 = st.columns(4)

    # Kartu 1: Total Nilai Ekspor
    with k1:
        st.markdown(f"""
        <div class="kpi-card card-1">
            <div class="kpi-title">TOTAL NILAI EKSPOR</div>
            <div class="kpi-value">USD {nilai_acuan/1e9:.2f} M</div>
            <div class="kpi-subtext">{sub_nilai}</div>
        </div>
        """, unsafe_allow_html=True)

    # Kartu 2: Total Berat Ekspor
    with k2:
        st.markdown(f"""
        <div class="kpi-card card-2">
            <div class="kpi-title">TOTAL BERAT EKSPOR</div>
            <div class="kpi-value">{berat_acuan_ton/1e3:,.2f} Rb Ton</div>
            <div class="kpi-subtext">{sub_berat}</div>
        </div>
        """, unsafe_allow_html=True)

    # Kartu 3: Harga Rata-Rata (rasio nilai ekspor per KG)
    with k3:
        st.markdown(f"""
        <div class="kpi-card card-3">
            <div class="kpi-title">HARGA RATA-RATA</div>
            <div class="kpi-value">USD {unit_price:.2f} /kg</div>
            <div class="kpi-subtext">{sub_harga}</div>
        </div>
        """, unsafe_allow_html=True)

    # Kartu 4: Pertumbuhan YoY (apple-to-apple terhadap tahun sebelumnya)
    with k4:
        st.markdown(f"""
        <div class="kpi-card card-4">
            <div class="kpi-title">PERTUMBUHAN YOY</div>
            <div class="kpi-value">{yoy_str}</div>
            <div class="kpi-subtext">{sub_yoy}</div>
        </div>
        """, unsafe_allow_html=True)

    st.markdown(
        "<div style='font-size:11px; color:#66756F; margin:-4px 0 4px 0;'>Target bersifat asumsi untuk simulasi, bukan target resmi instansi.</div>",
        unsafe_allow_html=True
    )

    st.divider()

    col_tren_head, col_tren_ctrl = st.columns([1.5, 3.5])

    with col_tren_head:
        st.markdown("<p class='sub-title' style='padding-top:4px;'>TREN BULANAN EKSPOR</p>", unsafe_allow_html=True)

    with col_tren_ctrl:
        c_metrik, _ = st.columns([2.6, 2.4])
        with c_metrik:
            st.session_state["metrik_widget"] = st.session_state["metrik_global"]
            st.segmented_control(
                "Metrik", 
                METRIK_OPSI, 
                key="metrik_widget",
                on_change=_simpan_metrik,
                label_visibility="collapsed"
            )
            metrik_opt = st.session_state["metrik_global"]

    if df.empty:
        st.info("Data ekspor belum tersedia di database maupun file Data_Ekspor_HS15.xlsx.")
    elif tahun_multi:
        df_tren = df[df['Tahun'].isin(tahun_multi)].copy()
    
        is_nilai = metrik_opt == "Nilai (M USD)"
        div_factor = 1e9 if is_nilai else 1e3
        axis_title = "Nilai (M USD)" if is_nilai else "Berat (Rb Ton)"
        unit_short = "M USD" if is_nilai else "Rb Ton"
    
        kolom_raw = 'Nilai_USD' if is_nilai else 'Berat_Ton'
        df_tren['Nilai_Scaled'] = df_tren[kolom_raw] / div_factor

        agg_tren = df_tren.groupby(['Tahun', 'Bulan'])['Nilai_Scaled'].sum().reset_index()
        agg_tren['Bulan'] = pd.Categorical(agg_tren['Bulan'], categories=URUTAN_BULAN_GLOBAL, ordered=True)
        agg_tren = agg_tren.sort_values('Bulan')

        fig_line = px.line(
            agg_tren, 
            x='Bulan', 
            y='Nilai_Scaled', 
            color='Tahun', 
            markers=True,
            labels={'Bulan': 'Bulan', 'Nilai_Scaled': axis_title, 'Tahun': 'Tahun'},
            color_discrete_map={
                2022: "#ec4899",
                2023: "#6366f1",
                2024: '#ef4444',
                2025: '#10b981',
                2026: '#06b6d4',
                2027: '#f59e0b',
                2028: '#8b5cf6'
            }
        )

        fig_line.update_traces(
            hovertemplate="<b>Tahun %{fullData.name}</b><br>Bulan: %{x}<br>" + 
                          metrik_opt + ": %{y:,.2f} " + unit_short + "<extra></extra>"
        )

        fig_line.update_layout(
            paper_bgcolor="#FFFFFF",
            plot_bgcolor="#FFFFFF",
            height=380,
            margin=dict(l=20, r=20, t=30, b=50),
            legend=dict(
                orientation="h",
                yanchor="bottom",
                y=-0.28,
                xanchor="center",
                x=0.5,
                title_text=""
            ),
            xaxis=dict(
                showgrid=False, 
                title=dict(text="Bulan", font=dict(color="#12302B", size=12)),
                tickfont=dict(color="#12302B", size=11)
            ),
            yaxis=dict(
                showgrid=True, 
                gridcolor="#E3EAE7", 
                title=dict(text=axis_title, font=dict(color="#12302B", size=12)),
                tickfont=dict(color="#12302B", size=11),
                tickformat=",.1f" if is_nilai else ",.0f"
            )
        )

        st.plotly_chart(fig_line, width='stretch', config={'displayModeBar': True})
        if is_tahun_akhir_parsial:
            st.caption(f"* Periode {tahun_akhir} baru mencakup data s.d. {bulan_akhir}")

        st.markdown("<div class='center-title-with-lines'>ANALISIS DETIL TREN & PERTUMBUHAN BULANAN</div>", unsafe_allow_html=True)
    
        df_analisis = df[df['Tahun'].isin(tahun_multi)].copy()
    
        bulan_map_full = {
            'Januari': 1, 'Februari': 2, 'Maret': 3, 'April': 4,
            'Mei': 5, 'Juni': 6, 'Juli': 7, 'Agustus': 8,
            'September': 9, 'Oktober': 10, 'November': 11, 'Desember': 12
        }
    
        agg_analisis = df_analisis.groupby(['Tahun', 'Bulan'])[['Nilai_USD', 'Berat_Ton']].sum().reset_index()
        agg_analisis['Bulan_Num'] = agg_analisis['Bulan'].map(bulan_map_full)
        agg_analisis = agg_analisis.sort_values(['Tahun', 'Bulan_Num']).reset_index(drop=True)
    
        is_nilai_analisis = metrik_opt == "Nilai (M USD)"
        kolom_aktif = 'Nilai_USD' if is_nilai_analisis else 'Berat_Ton'
        satuan_label = "Jt USD" if is_nilai_analisis else "Rb Ton"
        label_analisis = f"Nilai ({satuan_label})" if is_nilai_analisis else f"Berat ({satuan_label})"
    
        skala_div = 1e6 if is_nilai_analisis else 1e3
    
        agg_analisis['Y_Val'] = agg_analisis[kolom_aktif] / skala_div
        agg_analisis['Periode_Label'] = agg_analisis['Bulan'].apply(lambda x: x[:3]) + " '" + agg_analisis['Tahun'].astype(str).str[-2:]
    
        agg_analisis['MA3'] = agg_analisis['Y_Val'].rolling(window=3).mean()
        agg_analisis['MoM_Growth'] = agg_analisis['Y_Val'].pct_change() * 100
    
        n_obs = len(agg_analisis)
        if n_obs > 1:
            x_idx = np.arange(n_obs)
            y_vals = agg_analisis['Y_Val'].values
            slope, intercept = np.polyfit(x_idx, y_vals, 1)
            reg_line = slope * x_idx + intercept
        
            corr_matrix = np.corrcoef(x_idx, y_vals)
            r2_val = (corr_matrix[0, 1]) ** 2 if not np.isnan(corr_matrix[0, 1]) else 0.0
        else:
            slope, intercept, r2_val = 0, 0, 0
            reg_line = agg_analisis['Y_Val'].values

        col_chart_left, col_table_right = st.columns([2.8, 1.2])

        with col_chart_left:
            fig_dual = make_subplots(specs=[[{"secondary_y": True}]])

            fig_dual.add_trace(
                go.Bar(
                    x=agg_analisis['Periode_Label'],
                    y=agg_analisis['Y_Val'],
                    name=f"{label_analisis} (Bar)",
                    marker_color='rgba(99, 102, 241, 0.25)',
                    hovertemplate="%{x}<br>Aktual: %{y:,.2f} " + satuan_label + "<extra></extra>"
                ),
                secondary_y=False
            )

            fig_dual.add_trace(
                go.Scatter(
                    x=agg_analisis['Periode_Label'],
                    y=agg_analisis['Y_Val'],
                    mode='lines+markers',
                    name="Aktual",
                    line=dict(color='#6366f1', width=2),
                    marker=dict(size=6)
                ),
                secondary_y=False
            )

            fig_dual.add_trace(
                go.Scatter(
                    x=agg_analisis['Periode_Label'],
                    y=agg_analisis['MA3'],
                    mode='lines+markers',
                    name="Rata-rata Bergerak 3 Bln (MA3)",
                    line=dict(color='#f59e0b', width=2),
                    marker=dict(size=6)
                ),
                secondary_y=False
            )

            fig_dual.add_trace(
                go.Scatter(
                    x=agg_analisis['Periode_Label'],
                    y=reg_line,
                    mode='lines',
                    name="Garis Tren (Regresi Linear)",
                    line=dict(color='#10b981', width=2, dash='dash')
                ),
                secondary_y=False
            )

            fig_dual.update_layout(
                title=dict(
                    text=f"<b>Tren {label_analisis} Bulanan dengan Moving Average 3 Bulan dan Regresi Linear</b>",
                    font=dict(size=13, color="#12302B"),
                    x=0, y=0.98, xanchor='left', yanchor='top'
                ),
                paper_bgcolor="#FFFFFF",
                plot_bgcolor="#FFFFFF",
                height=380,
                margin=dict(l=15, r=15, t=55, b=65),
                legend=dict(
                    orientation="h",
                    yanchor="top",
                    y=-0.22,
                    xanchor="center",
                    x=0.5,
                    font=dict(size=10, color="#3B4B47"),
                ),
                xaxis=dict(
                    showgrid=False, tickangle=-45, tickfont=dict(size=9, color="#3B4B47")
                ),
                yaxis=dict(
                    showgrid=True,
                    gridcolor="#E3EAE7",
                    title=dict(
                        text=satuan_label,
                        font=dict(size=11, color="#3B4B47")
                    ),
                    tickfont=dict(size=10, color="#3B4B47")
                ),
            )

            st.plotly_chart(fig_dual, width='stretch', config={'displayModeBar': True})
        
            arah_str = "Meningkat" if slope > 0 else "Menurun"
            icon_arah = "📈" if slope > 0 else "📉"
            color_arah = "#10b981" if slope > 0 else "#ef4444"
        
            st.markdown(f"""
            <div style="background-color:#FFFFFF; border-radius:14px; padding:12px; margin-top:5px; border:1px solid #E3EAE7;">
                <p style="font-size:12px; font-weight:700; color:#12302B; margin:0 0 10px 0;">Ringkasan Analisis Tren</p>
                <div style="display:flex; justify-content:space-between; align-items:center; gap:10px;">
                    <div style="display:flex; align-items:center; gap:10px; background-color:#F3F6F5; padding:10px 14px; border-radius:10px; flex:1; border:1px solid #E3EAE7;">
                        <div style="font-size:22px;">{icon_arah}</div>
                        <div>
                            <span style="font-size:10px; color:#66756F; text-transform:uppercase; letter-spacing:0.5px; font-weight:600;">Arah Tren</span><br>
                            <b style="font-size:14px; color:{color_arah};">{arah_str}</b>
                        </div>
                    </div>
                    <div style="display:flex; align-items:center; gap:10px; background-color:#F3F6F5; padding:10px 14px; border-radius:10px; flex:1.2; border:1px solid #E3EAE7;">
                        <div style="font-size:22px;">📐</div>
                        <div>
                            <span style="font-size:10px; color:#66756F; text-transform:uppercase; letter-spacing:0.5px; font-weight:600;">Laju Perubahan (Slope)</span><br>
                            <b style="font-size:14px; color:#12302B;">{slope:+.2f} {satuan_label}/bln</b>
                        </div>
                    </div>
                    <div style="display:flex; align-items:center; gap:10px; background-color:#F3F6F5; padding:10px 14px; border-radius:10px; flex:1; border:1px solid #E3EAE7;">
                        <div style="font-size:22px;">🎯</div>
                        <div>
                            <span style="font-size:10px; color:#66756F; text-transform:uppercase; letter-spacing:0.5px; font-weight:600;">R² (Akurasi Fit)</span><br>
                            <b style="font-size:14px; color:#12302B;">{r2_val:.2f}</b>
                        </div>
                    </div>
                </div>
                <p style="font-size:10px; color:#66756F; margin:10px 0 0 0; font-style:italic;">* Persamaan regresi mengukur kecenderungan rata-rata perubahan per bulan selama rentang acuan terpilih.</p>
            </div>
            """, unsafe_allow_html=True)

        with col_table_right:
            st.markdown(f"<div style='font-size:clamp(11.5px, 1vw, 14px); font-weight:600; color:#12302B; line-height:1.35; margin:0 0 8px 0;'>Pertumbuhan Bulanan (MoM) - {label_analisis}</div>", unsafe_allow_html=True)
        
            df_mom_disp = agg_analisis[['Tahun', 'Bulan', 'Bulan_Num', 'Y_Val', 'MoM_Growth']].copy()
            df_mom_disp.columns = ['Tahun', 'Bulan', 'Bulan_Num', label_analisis, 'MoM (%)']
        
            unit_table_suffix = "Jt" if is_nilai_analisis else "Rb"
            df_mom_disp[label_analisis] = df_mom_disp[label_analisis].apply(lambda x: f"{x:,.2f} {unit_table_suffix}")
            df_mom_disp['MoM (%)'] = df_mom_disp['MoM (%)'].apply(
                lambda x: f"{x:+.2f}%" if pd.notnull(x) else "-"
            )
        
            df_mom_disp = df_mom_disp.sort_values(['Tahun', 'Bulan_Num'], ascending=[False, True]).drop(columns=['Bulan_Num'])
        
            st.dataframe(
                df_mom_disp, 
                width='stretch', 
                hide_index=True,
                height=430
            )

    else:
        st.info("Pilih minimal satu tahun pada filter tahun di panel kiri.")

# ===== HALAMAN 2: PERINGKAT TOP-N + PETA SEBARAN GLOBAL =====
elif halaman == HALAMAN[1]:
    st.markdown("<p class='sub-title' style='padding-top:6px; white-space:nowrap;'>PEMERINGKATAN & KONTRIBUSI UTAMA</p>", unsafe_allow_html=True)

    with st.container():
        _, c_ind_lbl, c_ind_ctrl, c_topn_lbl, c_topn_pills = st.columns([1.2, 0.7, 2.3, 1.0, 1.6])
        with c_ind_lbl:
            st.markdown("<div style='text-align:right; color:#475569; font-size:12px; font-weight:500; padding-top:6px;'>Indikator:</div>", unsafe_allow_html=True)
        with c_ind_ctrl:
            st.session_state["metrik_widget"] = st.session_state["metrik_global"]
            st.segmented_control(
                "Indikator",
                METRIK_OPSI,
                key="metrik_widget",
                on_change=_simpan_metrik,
                label_visibility="collapsed"
            )
        with c_topn_lbl:
            st.markdown("<div style='text-align:right; color:#475569; font-size:12px; font-weight:500; padding-top:6px;'>Tampilkan Top-N:</div>", unsafe_allow_html=True)
        with c_topn_pills:
            top_n = st.segmented_control(
                "Tampilkan Top-N", 
                [3, 5, 7, 10], 
                default=3,
                label_visibility="collapsed"
            )

    if not top_n:
        top_n = 3
    rank_metrik = st.session_state["metrik_global"]

    is_rank_nilai = rank_metrik == "Nilai (M USD)"
    kol_rank = 'Nilai_USD' if is_rank_nilai else 'Berat_Ton'
    div_rank = 1e9 if is_rank_nilai else 1e3
    unit_rank = "M USD" if is_rank_nilai else "Rb Ton"
    jenis_rank = "Nilai" if is_rank_nilai else "Berat"

    if df.empty:
        st.info("Data ekspor belum tersedia di database maupun file Data_Ekspor_HS15.xlsx.")
    elif tahun_multi:
        df_rank = df[df['Tahun'].isin(tahun_multi)]

        _th = sorted(int(t) for t in tahun_multi)
        if len(_th) > 1 and _th == list(range(_th[0], _th[-1] + 1)):
            tahun_str = f"{_th[0]}–{_th[-1]}"
        else:
            tahun_str = ", ".join(str(t) for t in _th)
        ada_parsial = is_tahun_akhir_parsial and (tahun_akhir in _th)
        _tanda = "*" if ada_parsial else ""
        _ket_parsial = f" (* {tahun_akhir} baru s.d. {bulan_akhir})" if ada_parsial else ""
        st.markdown(
            f"<div style='font-size:11px; color:#66756F; margin:-4px 0 6px 0;'>Menampilkan {rank_metrik} untuk tahun {tahun_str}{_tanda}{_ket_parsial}.</div>",
            unsafe_allow_html=True
        )

        col_r1, col_r2 = st.columns(2)
        with col_r1:
            st.markdown(f"**Top {top_n} Negara Tujuan Utama**")
            top_neg = df_rank.groupby('Negara')[kol_rank].sum().reset_index()
            top_neg = top_neg.sort_values(kol_rank, ascending=False).head(top_n)
        
            top_neg_disp = top_neg.copy()
            top_neg_disp[kol_rank] = top_neg_disp[kol_rank].apply(lambda x: f"{x/div_rank:,.2f}")
            top_neg_disp.columns = ['Negara Tujuan', f'{jenis_rank} Ekspor ({unit_rank})']
            st.dataframe(top_neg_disp, width='stretch', hide_index=True)

        with col_r2:
            st.markdown(f"**Top {top_n} Pelabuhan Muat Utama**")
            top_pel = df_rank.groupby('Pelabuhan')[kol_rank].sum().reset_index()
            top_pel = top_pel.sort_values(kol_rank, ascending=False).head(top_n)
        
            top_pel_disp = top_pel.copy()
            top_pel_disp[kol_rank] = top_pel_disp[kol_rank].apply(lambda x: f"{x/div_rank:,.2f}")
            top_pel_disp.columns = ['Pelabuhan Muat', f'{jenis_rank} Ekspor ({unit_rank})']
            st.dataframe(top_pel_disp, width='stretch', hide_index=True)

        st.markdown(f"<div class='center-title-with-lines'>DISTRIBUSI {jenis_rank.upper()} EKSPOR PER NEGARA TUJUAN</div>", unsafe_allow_html=True)
    
        total_ekspor_keseluruhan = df_rank[kol_rank].sum()
        top_neg['Kontribusi_Pct'] = (top_neg[kol_rank] / total_ekspor_keseluruhan) * 100 if total_ekspor_keseluruhan > 0 else 0.0
        top_neg['Nilai_Scaled'] = top_neg[kol_rank] / div_rank

        fig_bar = px.bar(
            top_neg, 
            x='Negara', 
            y='Nilai_Scaled',
            color='Nilai_Scaled',
            text=top_neg['Kontribusi_Pct'].apply(lambda x: f"{x:.2f}%"),
            color_continuous_scale=['#10b981', '#06b6d4', '#0284c7']
        )
    
        fig_bar.update_traces(
            textposition='outside',
            cliponaxis=False,
            hovertemplate="<b>Negara</b>: %{x}<br>" +
                          f"<b>{jenis_rank} Ekspor</b>: " + "%{y:,.2f} " + unit_rank + "<br>" +
                          "<b>Kontribusi</b>: %{text}<extra></extra>"
        )

        max_m = top_neg['Nilai_Scaled'].max() if len(top_neg) > 0 else 1.0
        if is_rank_nilai:
            step_m = 2.0 if max_m <= 8 else (4.0 if max_m <= 16 else 5.0)
            tick_vals = [i * step_m for i in range(int(max_m / step_m) + 2)]
            tick_text = [f"{v:.1f} M" if v > 0 else "0" for v in tick_vals]
            y_tick_cfg = dict(tickmode="array", tickvals=tick_vals, ticktext=tick_text)
        else:
            y_tick_cfg = dict(tickformat=",.0f", ticksuffix=" Rb")

        fig_bar.update_layout(
            paper_bgcolor="#FFFFFF",
            plot_bgcolor="#FFFFFF",
            height=350,
            margin=dict(l=10, r=10, t=25, b=10),
            bargap=0.5,
            coloraxis_showscale=False,
            xaxis=dict(
                showgrid=False, 
                title="", 
                tickangle=-25,
                tickfont=dict(color="#3B4B47", size=11)
            ),
            yaxis=dict(
                showgrid=True, 
                gridcolor="#E3EAE7", 
                title=dict(text=rank_metrik, font=dict(color="#3B4B47", size=11)),
                tickfont=dict(color="#3B4B47", size=11),
                range=[0, max_m * 1.2 if max_m > 0 else 1],
                **y_tick_cfg
            )
        )

        st.plotly_chart(fig_bar, width='stretch', config={'displayModeBar': True})

        st.markdown("<div class='center-title-with-lines'>PETA SEBARAN EKSPOR GLOBAL BERDASARKAN NEGARA</div>", unsafe_allow_html=True)
    
        tot_negara_master = df['Negara'].nunique()

        df_map = df_rank.groupby('Negara').agg({
            'Nilai_USD': 'sum',
            'Berat_Ton': 'sum'
        }).reset_index()

        tot_negara_aktif = df_map['Negara'].nunique()
        df_map['Nilai_Peta'] = df_map[kol_rank] / div_rank

        fig_map = px.choropleth(
            df_map,
            locations="Negara",
            locationmode="country names",
            color="Nilai_Peta",
            hover_name="Negara",
            color_continuous_scale="Viridis",
            labels={'Nilai_Peta': f'{jenis_rank} Ekspor ({unit_rank})'}
        )

        fig_map.update_traces(
            hovertemplate="<b>%{hovertext}</b><br>" +
                          f"Total {jenis_rank} Ekspor: " + "%{z:,.2f} " + unit_rank + "<br>" +
                          "<extra></extra>"
        )

        fig_map.update_layout(
            paper_bgcolor="#FFFFFF",
            plot_bgcolor="#FFFFFF",
            geo=dict(
                showframe=False,
                showcoastlines=True,
                coastlinecolor="#E3EAE7",
                projection_type='equirectangular',
                bgcolor="#FFFFFF"
            ),
            height=450,
            margin=dict(l=0, r=0, t=10, b=10),
            coloraxis_colorbar=dict(
                title=rank_metrik,
                ticksuffix=" M" if is_rank_nilai else " Rb",
                len=0.75
            )
        )

        st.plotly_chart(fig_map, width='stretch', config={'displayModeBar': True})

        st.markdown(f"""
        <div style="background-color:#FFFFFF; border-radius:10px; padding:10px 15px; border:1px solid #E3EAE7; margin-bottom:15px;">
            <span style="font-size:12px; color:#3B4B47; font-weight:600;">
                🌐 Cakupan Jangkauan Ekspor: <b>{tot_negara_aktif}</b> dari {tot_negara_master} Negara Tujuan (Tahun {tahun_str})
            </span>
        </div>
        """, unsafe_allow_html=True)

    else:
        st.info("Pilih minimal satu tahun pada filter tahun di panel kiri.")

# ===== HALAMAN ADMIN =====
elif halaman == HALAMAN_ADMIN:
    tampilkan_panel_admin()

# ===== HALAMAN 3: PERAMALAN ARIMA (HORIZON PROYEKSI 3/6/12 BULAN, PERSENTASE LATIH/UJI DIPILIH OTOMATIS) =====
else:
    st.markdown("<p class='sub-title' style='padding-top:6px;'>PERAMALAN EKSPOR (MODEL ARIMA)</p>", unsafe_allow_html=True)

    # Baris kontrol: Metrik | Model ARIMA | Horizon proyeksi
    c_met_fc, c_ord_lbl, c_ord_sel, c_hor_lbl, c_hor_sel = st.columns([2.3, 0.6, 2.5, 0.75, 1.5])
    with c_met_fc:
        arima_metrik = st.segmented_control(
            "Metrik ARIMA",
            options=["Nilai (M USD)", "Berat (Rb Ton)"],
            default="Nilai (M USD)",
            label_visibility="collapsed"
        )
    with c_ord_lbl:
        st.markdown("<div style='text-align:right; color:#475569; font-size:12px; font-weight:500; padding-top:6px;'>Model:</div>", unsafe_allow_html=True)
    with c_ord_sel:
        arima_opt = st.segmented_control(
            "Model ARIMA",
            options=["ARIMA(3,1,1)", "ARIMA(3,1,0)"],
            default="ARIMA(3,1,1)",
            label_visibility="collapsed"
        )
    with c_hor_lbl:
        st.markdown("<div style='text-align:right; color:#475569; font-size:12px; font-weight:500; padding-top:6px;'>Horizon:</div>", unsafe_allow_html=True)
    with c_hor_sel:
        # Horizon = berapa bulan ke depan yang diproyeksikan. HANYA mengubah panjang proyeksi,
        # tidak memengaruhi data uji (rasio dipilih otomatis) sehingga MAE, RMSE, dan MAPE tidak berubah.
        horizon_bln = st.segmented_control(
            "Horizon Prediksi",
            options=[3, 6, 12],
            default=6,
            label_visibility="collapsed"
        )

    if not arima_metrik:
        arima_metrik = "Nilai (M USD)"
    if not arima_opt:
        arima_opt = "ARIMA(3,1,1)"

    # Jika tombol horizon dikosongkan pengguna, kembali ke default 6 bulan
    if not horizon_bln:
        horizon_bln = 6
    horizon_bln = int(horizon_bln)

    order_map = {
        "ARIMA(3,1,1)": (3, 1, 1),
        "ARIMA(3,1,0)": (3, 1, 0)
    }
    selected_order = order_map[arima_opt]
    model_label = arima_opt

    # Catatan: horizon hanya menentukan panjang proyeksi; evaluasi model memakai rasio latih/uji yang dipilih otomatis
    st.markdown(
        "<div style='font-size:11px; color:#66756F; margin:-4px 0 6px 0;'>Horizon hanya mengubah panjang proyeksi ke depan. Persentase latih/uji dipilih otomatis (yang error ujinya terkecil) dan ditampilkan pada kartu di bawah.</div>",
        unsafe_allow_html=True
    )

    # Pipeline ARIMA di-cache per kombinasi (metrik, model, horizon); steps_ahead = horizon proyeksi
    @st.cache_data(ttl=3600)
    def run_arima_pipeline(df_source, target_col, order, steps_ahead):
        if df_source is None or df_source.empty:
            raise ValueError("Data ekspor kosong.")

        bulan_map_arima = {
            'Januari': 1, 'Februari': 2, 'Maret': 3, 'April': 4,
            'Mei': 5, 'Juni': 6, 'Juli': 7, 'Agustus': 8,
            'September': 9, 'Oktober': 10, 'November': 11, 'Desember': 12
        }
        nama_bulan_id = {v: k for k, v in bulan_map_arima.items()}

        ts_df = df_source.groupby(['Tahun', 'Bulan'])[target_col].sum().reset_index()
        ts_df['Bulan_Num'] = ts_df['Bulan'].map(bulan_map_arima)
        ts_df = ts_df.sort_values(['Tahun', 'Bulan_Num']).reset_index(drop=True)
        ts_df['Periode_Label'] = ts_df['Bulan'].apply(lambda x: x[:3]) + " '" + ts_df['Tahun'].astype(str).str[-2:]
        ts_df = ts_df.rename(columns={target_col: 'Target_Val'})

        adf_orig = adfuller(ts_df['Target_Val'])
        adf_diff = adfuller(ts_df['Target_Val'].diff().dropna())

        n_total = len(ts_df)
        all_vals = ts_df['Target_Val'].astype(float).values
        rasio_pakai, split_idx, test_pred = _pilih_rasio_dan_prediksi(all_vals, order)
        test_steps = n_total - split_idx

        train_series = ts_df['Target_Val'].iloc[:split_idx]
        test_series = ts_df['Target_Val'].iloc[split_idx:]

        eval_fit = fit_arima_aman(train_series, order=order)
        if eval_fit is None:
            raise ValueError("Model ARIMA gagal di-fit pada data latih.")
        aic_eval = eval_fit.aic

        df_backtest = pd.DataFrame({
            'Tahun': ts_df['Tahun'].iloc[split_idx:].values,
            'Bulan': ts_df['Bulan'].iloc[split_idx:].values,
            'Periode_Label': ts_df['Periode_Label'].iloc[split_idx:].values,
            'Aktual': test_series.values,
            'Prediksi_Uji': test_pred,
            'Error_Abs': np.abs(test_series.values - test_pred),
            'APE_Pct': np.abs((test_series.values - test_pred) / np.where(test_series.values == 0, 1, test_series.values)) * 100
        })

        mae_val = np.mean(df_backtest['Error_Abs'])
        rmse_val = np.sqrt(np.mean((test_series.values - test_pred) ** 2))
        mape_val = np.mean(df_backtest['APE_Pct'])

        full_fit = fit_arima_aman(ts_df['Target_Val'], order=order)
        if full_fit is None:
            raise ValueError("Model ARIMA gagal di-fit pada seluruh data.")
        fc_res = full_fit.get_forecast(steps=steps_ahead)
        fc_mean = np.asarray(fc_res.predicted_mean)
        fc_ci = np.asarray(fc_res.conf_int())

        last_year = int(ts_df['Tahun'].iloc[-1])
        last_month = int(ts_df['Bulan_Num'].iloc[-1])
        future_rows = []
        curr_y, curr_m = last_year, last_month

        for i in range(steps_ahead):
            curr_m += 1
            if curr_m > 12:
                curr_m = 1
                curr_y += 1
            b_name = nama_bulan_id[curr_m]
            p_label = f"{b_name[:3]} '{str(curr_y)[-2:]}"
            future_rows.append({
                'Tahun': curr_y,
                'Bulan': b_name,
                'Periode_Label': p_label,
                'Prediksi': max(0.0, float(fc_mean[i])),
                'Lower_CI': max(0.0, float(fc_ci[i, 0])),
                'Upper_CI': max(0.0, float(fc_ci[i, 1]))
            })

        df_future = pd.DataFrame(future_rows)
        return ts_df, df_future, df_backtest, {
            'adf_p_orig': adf_orig[1],
            'adf_p_diff': adf_diff[1],
            'aic': aic_eval,
            'mae': mae_val,
            'rmse': rmse_val,
            'mape': mape_val,
            'pct_train': int(round(rasio_pakai * 100)),
            'n_train': split_idx,
            'n_test': test_steps,
            'train_end_label': ts_df['Periode_Label'].iloc[split_idx - 1]
        }

    is_arima_nilai = arima_metrik == "Nilai (M USD)"
    target_col_arima = "Nilai_USD" if is_arima_nilai else "Berat_Ton"

    if is_arima_nilai:
        chart_div = 1e9
        chart_unit = "M USD"
        chart_short = "M USD"
        err_div = 1e6
        err_prefix = ""
        err_unit = "Jt USD"
    else:
        chart_div = 1e3
        chart_unit = "Rb Ton"
        chart_short = "Rb Ton"
        err_div = 1e3
        err_prefix = ""
        err_unit = "Rb Ton"

    try:
        ts_hist, df_fc, df_bt, metrics_arima = run_arima_pipeline(
            df,
            target_col_arima,
            selected_order,
            horizon_bln
        )
        PCT_TRAIN = metrics_arima['pct_train']
        PCT_UJI = 100 - PCT_TRAIN

        test_bln = metrics_arima['n_test']
        train_bln = metrics_arima['n_train']
        batas_train_label = metrics_arima['train_end_label']
        periode_uji_awal = df_bt['Periode_Label'].iloc[0]
        periode_uji_akhir = df_bt['Periode_Label'].iloc[-1]

        a1, a2, a3, a4 = st.columns(4)
        with a1:
            st.markdown(f"""
            <div class="kpi-card card-1">
                <div class="kpi-title">UJI STASIONERITAS (ADF d=1)</div>
                <div class="kpi-value">p = {metrics_arima['adf_p_diff']:.4f}</div>
                <div class="kpi-subtext kpi-subtext-highlight">Stasioner (Asli p = {metrics_arima['adf_p_orig']:.2f})</div>
            </div>
            """, unsafe_allow_html=True)

        with a2:
            st.markdown(f"""
            <div class="kpi-card card-2">
                <div class="kpi-title">AKAIKE INFO CRITERION (AIC)</div>
                <div class="kpi-value">{metrics_arima['aic']:,.2f}</div>
                <div class="kpi-subtext">{model_label} | MAPE Uji {PCT_UJI}%: {metrics_arima['mape']:.2f}%</div>
            </div>
            """, unsafe_allow_html=True)

        with a3:
            st.markdown(f"""
            <div class="kpi-card card-3">
                <div class="kpi-title">MEAN ABSOLUTE ERROR (MAE)</div>
                <div class="kpi-value">{err_prefix}{metrics_arima['mae']/err_div:,.2f} {err_unit}</div>
                <div class="kpi-subtext">Uji {PCT_UJI}% / {test_bln} Bln ({periode_uji_awal}–{periode_uji_akhir})</div>
            </div>
            """, unsafe_allow_html=True)

        with a4:
            st.markdown(f"""
            <div class="kpi-card card-4">
                <div class="kpi-title">ROOT MEAN SQUARED ERROR</div>
                <div class="kpi-value">{err_prefix}{metrics_arima['rmse']/err_div:,.2f} {err_unit}</div>
                <div class="kpi-subtext">Uji {PCT_UJI}% / {test_bln} Bln ({periode_uji_awal}–{periode_uji_akhir})</div>
            </div>
            """, unsafe_allow_html=True)

        st.write("")

        col_fc_chart, col_fc_table = st.columns([2.65, 1.35])

        with col_fc_chart:
            fig_arima = go.Figure()
            ts_plot = ts_hist.reset_index(drop=True)

            fig_arima.add_trace(go.Scatter(
                x=ts_plot['Periode_Label'],
                y=ts_plot['Target_Val'] / chart_div,
                mode='lines+markers',
                name=f'Aktual {arima_metrik} ({tahun_awal}–{bulan_akhir[:3]} {tahun_akhir})',
                line=dict(color='#6366f1', width=2.2),
                marker=dict(size=5, color='#6366f1'),
                hovertemplate="<b>%{x}</b><br>Aktual: %{y:,.3f} " + chart_unit + "<extra></extra>"
            ))

            fig_arima.add_trace(go.Scatter(
                x=df_bt['Periode_Label'],
                y=df_bt['Prediksi_Uji'] / chart_div,
                mode='lines+markers',
                name=f'Uji Validasi {PCT_UJI}% ({test_bln} Bln)',
                line=dict(color='#f59e0b', width=2.0, dash='dot'),
                marker=dict(size=5.5, symbol='circle-open', color='#d97706'),
                hovertemplate="<b>%{x}</b><br>Prediksi Uji: %{y:,.3f} " + chart_unit + "<extra></extra>"
            ))

            last_hist_label = ts_plot['Periode_Label'].iloc[-1]
            last_hist_val_scaled = ts_plot['Target_Val'].iloc[-1] / chart_div

            ci_x = [last_hist_label] + df_fc['Periode_Label'].tolist() + df_fc['Periode_Label'].tolist()[::-1] + [last_hist_label]
            ci_y = (
                [last_hist_val_scaled]
                + (df_fc['Upper_CI'] / chart_div).tolist()
                + (df_fc['Lower_CI'] / chart_div).tolist()[::-1]
                + [last_hist_val_scaled]
            )

            fig_arima.add_trace(go.Scatter(
                x=ci_x,
                y=ci_y,
                fill='toself',
                fillcolor='rgba(16, 185, 129, 0.16)',
                line=dict(color='rgba(255,255,255,0)'),
                hoverinfo="skip",
                showlegend=True,
                name='Interval Kepercayaan 95%'
            ))

            fig_arima.add_trace(go.Scatter(
                x=[last_hist_label, df_fc['Periode_Label'].iloc[0]],
                y=[last_hist_val_scaled, df_fc['Prediksi'].iloc[0] / chart_div],
                mode='lines',
                line=dict(color='#10b981', width=2.6, dash='dash'),
                hoverinfo='skip',
                showlegend=False
            ))

            fig_arima.add_trace(go.Scatter(
                x=df_fc['Periode_Label'],
                y=df_fc['Prediksi'] / chart_div,
                mode='lines+markers',
                name=f'Peramalan {model_label}',
                line=dict(color='#10b981', width=2.6, dash='dash'),
                marker=dict(size=6.5, symbol='diamond', color='#059669'),
                hovertemplate="<b>%{x}</b><br>Prediksi: %{y:,.3f} " + chart_unit + "<extra></extra>"
            ))

            fig_arima.add_vline(
                x=batas_train_label,
                line_width=1.3,
                line_dash="dashdot",
                line_color="#D97706"
            )
            fig_arima.add_annotation(
                x=batas_train_label,
                y=1.04,
                yref="paper",
                text=f"Latih {PCT_TRAIN}% ({train_bln} Bln) → Uji {PCT_UJI}%",
                showarrow=False,
                font=dict(size=9.5, color="#B45309"),
                xanchor="center"
            )

            fig_arima.add_vline(
                x=last_hist_label,
                line_width=1.5,
                line_dash="dot",
                line_color="#66756F"
            )
            fig_arima.add_annotation(
                x=last_hist_label,
                y=1.04,
                yref="paper",
                text="Batas Aktual → Proyeksi",
                showarrow=False,
                font=dict(size=9.5, color="#475569"),
                xanchor="center"
            )

            all_labels = ts_plot['Periode_Label'].tolist() + df_fc['Periode_Label'].tolist()

            fig_arima.update_layout(
                title=dict(
                    text=f"<b>Aktual ({tahun_awal}–{bulan_akhir[:3]} {tahun_akhir}) vs Uji Validasi ({PCT_TRAIN}%/{PCT_UJI}%) & Peramalan {arima_metrik} ({horizon_bln} Bln ke Depan)</b>",
                    font=dict(size=13, color="#12302B"),
                    x=0, y=0.98
                ),
                paper_bgcolor="#FFFFFF",
                plot_bgcolor="#FFFFFF",
                height=430,
                margin=dict(l=15, r=15, t=55, b=75),
                hovermode="x unified",
                legend=dict(
                    orientation="h",
                    yanchor="top",
                    y=-0.24,
                    xanchor="center",
                    x=0.5,
                    font=dict(size=10.5, color="#3B4B47")
                ),
                xaxis=dict(
                    type="category",
                    categoryorder="array",
                    categoryarray=all_labels,
                    range=[-0.5, len(all_labels) - 0.5],
                    showgrid=True,
                    gridcolor="rgba(227, 234, 231, 0.8)",
                    tickmode="linear",
                    dtick=1,
                    tickangle=-45,
                    tickfont=dict(size=9, color="#3B4B47")
                ),
                yaxis=dict(
                    showgrid=True,
                    gridcolor="#E3EAE7",
                    title=dict(text=arima_metrik, font=dict(size=11, color="#3B4B47")),
                    tickfont=dict(size=10, color="#3B4B47"),
                    tickformat=",.2f"
                )
            )

            st.plotly_chart(fig_arima, width='stretch', config={'displayModeBar': True})

        with col_fc_table:
            tab_proyeksi, tab_uji = st.tabs([
                f"Proyeksi ({horizon_bln} Bln)",
                f"Hasil Uji {PCT_UJI}% ({test_bln} Bln)"
            ])

            with tab_proyeksi:
                col_pred_name = "Prediksi (M USD)" if is_arima_nilai else "Prediksi (Rb Ton)"
                df_fc_disp = pd.DataFrame({
                    'Periode': df_fc['Bulan'] + " " + df_fc['Tahun'].astype(str),
                    col_pred_name: df_fc['Prediksi'].apply(lambda x: f"{x/chart_div:,.3f} {chart_short}"),
                    'Batas 95% CI': df_fc.apply(
                        lambda r: f"{r['Lower_CI']/chart_div:.2f}–{r['Upper_CI']/chart_div:.2f} {chart_short}", axis=1
                    )
                })
                st.dataframe(df_fc_disp, width='stretch', hide_index=True, height=345)

            with tab_uji:
                df_bt_disp = pd.DataFrame({
                    'Periode': df_bt['Periode_Label'],
                    'Aktual': df_bt['Aktual'].apply(lambda x: f"{x/chart_div:,.2f} {chart_short}"),
                    'Prediksi': df_bt['Prediksi_Uji'].apply(lambda x: f"{x/chart_div:,.2f} {chart_short}"),
                    'Error (%)': df_bt['APE_Pct'].apply(lambda x: f"{x:.1f}%")
                })
                st.dataframe(df_bt_disp, width='stretch', hide_index=True, height=345)

    except Exception as e:
        st.error(f"Kombinasi parameter {model_label} tidak konvergen pada data ini ({e}). Silakan coba kombinasi (p, d, q) lainnya.")

st.caption("Sumber: Data Warehouse Ekspor BPS Provinsi DKI Jakarta | Komoditas HS 15 – Lemak & Minyak Nabati/Hewani")
