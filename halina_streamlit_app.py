import os
from datetime import datetime, timedelta
from html import escape
from urllib.parse import quote
from zoneinfo import ZoneInfo

import pandas as pd
import streamlit as st

# =========================================================
# HALINA NASI LEMAK DAUN PISANG - reka bentuk ikut mockup
# =========================================================

st.set_page_config(
    page_title="Halina Nasi Lemak Daun Pisang",
    page_icon="🍃",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# ---------- Tetapan asas (ubah di sini) ----------
BRAND = "Halina Nasi Lemak Daun Pisang"
WHATSAPP_NUMBER = "6019418139"  # kod negara + nombor, tanpa +
PRICE = 2.00
MAX_QUANTITY = 100
PICKUP_TIME = "8:00 – 10:00 pagi"
MAPS_URL = "https://www.google.com/maps/search/?api=1&query=Pasar+Teluk+Bahang+Pulau+Pinang"

BASE_DIR = os.path.dirname(os.path.abspath(__file__)) if "__file__" in globals() else os.getcwd()
FALLBACK_IMAGE = "https://images.unsplash.com/photo-1519708227418-c8fd9a32b7a2?auto=format&fit=crop&w=1000&q=85"


def find_image(*names):
    for n in names:
        p = os.path.join(BASE_DIR, n)
        if os.path.exists(p):
            return p
    return None


FOOD_IMAGE = find_image("halina-nasi-lemak.jpg") or FALLBACK_IMAGE
# Letak fail "halina-suasana.jpg" sebelah app.py kalau ada gambar gerai.
# Kalau tiada, kotak hijau "Foto suasana / gerai" dipaparkan (ikut mockup).
ABOUT_IMAGE = find_image("halina-suasana.jpg")

MENU = {
    "Nasi Lemak Ikan Bilis Telur": "Nasi lemak bersama ikan bilis dan telur. Pilihan ringkas untuk sarapan pagi anda.",
    "Nasi Lemak Ikan": "Nasi lemak dengan pilihan ikan untuk melengkapkan sarapan anda.",
}
STATUSES = {"pending": "Pending", "paid": "Paid", "delivered": "Delivered", "cancelled": "Batal"}
STATUS_CLASS = {"pending": "p", "paid": "pd", "delivered": "dl", "cancelled": "cx"}
DEFAULT_REASON = "Tempahan telah penuh buat masa ini."


def secret(name, default=None):
    try:
        return st.secrets[name]
    except Exception:
        return default


ADMIN_PIN = str(secret("ADMIN_PIN", "1234"))

NOW = datetime.now(ZoneInfo("Asia/Kuala_Lumpur"))
TODAY = NOW.date()
PICKUP_DATE = TODAY + timedelta(days=1)


# ---------- Database (Supabase) ----------
@st.cache_resource
def get_db():
    url, key = secret("SUPABASE_URL"), secret("SUPABASE_KEY")
    if not url or not key:
        return None
    try:
        from supabase import create_client

        return create_client(url, key)
    except Exception:
        return None


db = get_db()
DEFAULT_SETTINGS = {"preorder_open": "true", "closed_reason": DEFAULT_REASON, "custom_message": "", "cost_per_pack": "0.00"}


def load_settings():
    s = dict(DEFAULT_SETTINGS)
    if db:
        try:
            for r in db.table("settings").select("key,value").execute().data:
                s[r["key"]] = r["value"]
        except Exception:
            pass
    return s


def save_settings(values):
    db.table("settings").upsert([{"key": k, "value": str(v)} for k, v in values.items()]).execute()


def create_order(row):
    return db.table("orders").insert(row).execute().data[0]


def fetch_orders():
    return pd.DataFrame(db.table("orders").select("*").order("created_at", desc=True).execute().data)


def set_status(order_id, status):
    db.table("orders").update({"status": status}).eq("id", order_id).execute()


def wa_number(phone):
    d = "".join(c for c in str(phone) if c.isdigit())
    return "60" + d[1:] if d.startswith("0") else d


def fmt_phone(phone):
    """012-345 6789 (10 digit) atau 011-1234 5678 (11 digit). Lain-lain dibiar asal."""
    d = "".join(c for c in str(phone) if c.isdigit())
    if d.startswith("0") and len(d) == 10:
        return f"{d[:3]}-{d[3:6]} {d[6:]}"
    if d.startswith("0") and len(d) == 11:
        return f"{d[:3]}-{d[3:7]} {d[7:]}"
    return str(phone)


# ---------- Session ----------
for k, v in {"page": "home", "admin_ok": False, "last_order": None, "ofilter": "all"}.items():
    st.session_state.setdefault(k, v)
if "admin" in st.query_params and not st.session_state.admin_ok:
    st.session_state.page = "login"

settings = load_settings()
is_open = settings["preorder_open"] == "true"


def go(page):
    st.session_state.page = page


def set_filter(f):
    st.session_state.ofilter = f


def save_cost():
    save_settings({"cost_per_pack": f"{float(st.session_state.cost_input):.2f}"})


def H(s):
    """Tulis HTML tanpa baris kosong / indent (supaya Markdown tak rosakkan)."""
    st.markdown("".join(line.strip() for line in s.strip().splitlines()), unsafe_allow_html=True)


def space(px):
    st.markdown(f'<div style="height:{px}px"></div>', unsafe_allow_html=True)


# ---------- CSS ----------
st.markdown(
    """
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700;800&family=Playfair+Display:wght@700;800&display=swap');
#MainMenu, footer, [data-testid="stHeader"], [data-testid="stToolbar"], [data-testid="stDecoration"] { display:none !important; }
html, body, .stApp, [data-testid="stMain"], [data-testid="stAppViewContainer"] { overflow-x:hidden; }
html, body, .stApp, button, input, textarea, select, p, label { font-family:'DM Sans',sans-serif; }
.stApp { background:#faf7ed; color:#20271f; }
.block-container { max-width:1160px !important; padding:0 32px 0 !important; }
p { line-height:1.7; }

/* ---- teks ---- */
.logo { font-family:'Playfair Display',serif; font-weight:800; font-size:21px; color:#153c27; white-space:nowrap; }
.h1 { font-family:'Playfair Display',serif; font-weight:800; font-size:clamp(2.4rem,5vw,3.75rem); line-height:1.05; color:#153c27; margin:0; }
.h2 { font-family:'Playfair Display',serif; font-weight:700; font-size:clamp(1.8rem,3.4vw,2.4rem); line-height:1.15; color:#153c27; margin:0; }
.h3 { font-family:'Playfair Display',serif; font-weight:700; font-size:20px; color:#153c27; margin:0 0 4px; }
.eb { font-size:12px; font-weight:800; letter-spacing:2.5px; color:#7a5a12; margin-bottom:10px; }
.mut { color:#566050; }
.lead { font-size:18px; color:#566050; margin:20px 0 28px; max-width:480px; }

/* ---- kad & panel ---- */
.card { background:#fff; border-radius:20px; padding:24px; box-shadow:0 8px 28px rgba(21,60,39,.08); height:100%; }
[class*="st-key-card"] { background:#fff; border-radius:20px; padding:24px; box-shadow:0 8px 28px rgba(21,60,39,.08); }
.st-key-card_orders, .st-key-card_profit, .st-key-card_settings { border-radius:28px; padding:32px; }
.panel { background:#edf1df; border-radius:20px; padding:18px 24px; line-height:1.9; }
.grid3 { display:grid; grid-template-columns:repeat(3,1fr); gap:24px; }
.grid4 { display:grid; grid-template-columns:repeat(4,1fr); gap:16px; }
@media (max-width:800px) { .grid3, .grid4 { grid-template-columns:1fr; } }
.num { width:40px; height:40px; border-radius:50%; background:#153c27; color:#fff; font-weight:800; display:flex; align-items:center; justify-content:center; margin-bottom:14px; }
.pill { white-space:nowrap; display:inline-block; background:#e3f0d8; color:#1d4a2b; font-weight:700; font-size:13px; padding:8px 14px; border-radius:999px; }
.pill.off { background:#f6dcd3; color:#7a2410; }
.btn { display:inline-flex; align-items:center; justify-content:center; min-height:48px; padding:0 26px; border-radius:999px; background:#d6aa55; color:#153c27 !important; font-weight:800; text-decoration:none !important; font-size:16px; }
.btn.g { background:#153c27; color:#fff !important; }
.stat { background:#fff; border-radius:24px; padding:22px 28px; box-shadow:0 8px 28px rgba(21,60,39,.08); }
.stat span { color:#566050; font-size:17px; }
.stat b { display:block; font-family:'Playfair Display',serif; font-size:34px; color:#153c27; margin-top:6px; }
.stat.hl { background:#153c27; } .stat.hl span { color:#e8efe2; } .stat.hl b { color:#d6aa55; }
.st { display:inline-block; font-weight:700; font-size:14px; padding:6px 14px; border-radius:999px; }
.st.p { background:#fdebc8; color:#6b3f00; } .st.pd { background:#d9e8ff; color:#123a7a; }
.st.dl { background:#dcefd4; color:#1d4a2b; } .st.cx { background:#e8e6df; color:#3d3d38; }
.th { font-size:12px; letter-spacing:1.4px; font-weight:700; color:#3d4a3a; }

/* ---- bar atas & footer (penuh lebar) ---- */
.st-key-topnav, .st-key-sitefooter {
  background:#fff; box-sizing:border-box !important;
  width:100vw !important; max-width:100vw !important;
  margin-left:calc(50% - 50vw) !important; margin-right:0 !important;
  padding-left:max(20px, calc((100vw - 1096px) / 2)) !important;
  padding-right:max(20px, calc((100vw - 1096px) / 2)) !important;
}
.st-key-topnav { border-bottom:1px solid #e6e2d2; padding-top:12px; padding-bottom:12px; margin-bottom:8px; }
.st-key-sitefooter { border-top:1px solid #e6e2d2; padding-top:32px; padding-bottom:32px; margin-top:56px; }

/* ---- tab navigasi & penapis (butang bulat) ---- */
.st-key-navtabs [data-testid="stHorizontalBlock"], .st-key-filtertabs [data-testid="stHorizontalBlock"] { gap:6px !important; flex-wrap:nowrap !important; justify-content:center; }
@media (max-width:800px) { .st-key-navtabs [data-testid="stHorizontalBlock"], .st-key-filtertabs [data-testid="stHorizontalBlock"] { flex-wrap:wrap !important; } }
.st-key-filtertabs [data-testid="stHorizontalBlock"] { justify-content:flex-start; }
.st-key-navtabs [data-testid="stColumn"], .st-key-navtabs [data-testid="column"],
.st-key-filtertabs [data-testid="stColumn"], .st-key-filtertabs [data-testid="column"] { flex:0 0 auto !important; width:auto !important; min-width:0 !important; }
.st-key-navtabs button, .st-key-filtertabs button {
  border-radius:999px !important; min-height:44px !important; padding:0 18px !important;
  background:transparent !important; border:0 !important; color:#28583a !important; box-shadow:none !important;
}
.st-key-navtabs button p, .st-key-filtertabs button p { white-space:nowrap !important; color:inherit !important; font-weight:600 !important; font-size:15px !important; margin:0 !important; }
.st-key-navtabs button:hover, .st-key-filtertabs button:hover { background:#e3f0d8 !important; }
.st-key-navtabs button[kind="primary"], .st-key-navtabs button[data-testid="stBaseButton-primary"],
.st-key-filtertabs button[kind="primary"], .st-key-filtertabs button[data-testid="stBaseButton-primary"] { background:#153c27 !important; color:#fff !important; }
.st-key-filtertabs { margin-bottom:14px; }

/* ---- butang umum ---- */
[data-testid="stButton"] button, [data-testid="stFormSubmitButton"] button, [data-testid="stDownloadButton"] button, [data-testid="stLinkButton"] a {
  border-radius:999px !important; min-height:48px; font-weight:800 !important;
}
[data-testid="stButton"] button[kind="primary"], [data-testid="stButton"] button[data-testid="stBaseButton-primary"],
[data-testid="stFormSubmitButton"] button { background:#153c27 !important; border-color:#153c27 !important; color:#fff !important; }
[data-testid="stButton"] button[kind="primary"] p, [data-testid="stFormSubmitButton"] button p { color:#fff !important; }
.st-key-hero_order [data-testid="stButton"] button, .st-key-cta_order [data-testid="stButton"] button,
.st-key-hero_order [data-testid="stButton"] button[kind="primary"], .st-key-cta_order [data-testid="stButton"] button[kind="primary"],
.st-key-hero_order [data-testid="stButton"] button[data-testid="stBaseButton-primary"], .st-key-cta_order [data-testid="stButton"] button[data-testid="stBaseButton-primary"] { background:#d6aa55 !important; border-color:#d6aa55 !important; color:#153c27 !important; }
.st-key-hero_order [data-testid="stButton"] button p, .st-key-cta_order [data-testid="stButton"] button p,
.st-key-hero_order [data-testid="stButton"] button[kind="primary"] p, .st-key-cta_order [data-testid="stButton"] button[kind="primary"] p { color:#153c27 !important; }

/* ---- butang hero (besar, rapat) ---- */
.st-key-herobtns [data-testid="stHorizontalBlock"] { gap:12px !important; flex-wrap:wrap !important; }
.st-key-herobtns [data-testid="stColumn"], .st-key-herobtns [data-testid="column"] { flex:0 0 auto !important; width:auto !important; min-width:0 !important; }
.st-key-herobtns button { min-height:60px !important; padding:0 38px !important; }
.st-key-herobtns button p { font-size:18px !important; white-space:nowrap !important; margin:0 !important; }

/* ---- panel gelap CTA ---- */
.st-key-cta_panel { background:#153c27; border-radius:28px; padding:56px 40px; text-align:center; align-items:center !important; }
.st-key-cta_panel [data-testid="stMarkdown"], .st-key-cta_panel [data-testid="stMarkdownContainer"] { text-align:center !important; }
.st-key-cta_panel [data-testid="stButton"] { display:flex; justify-content:center; }
.st-key-cta_order button { min-height:60px !important; padding:0 38px !important; }
.st-key-cta_order button p { font-size:18px !important; white-space:nowrap !important; margin:0 !important; }

/* ---- gambar ---- */
[data-testid="stImage"] img { border-radius:20px; }
.st-key-heroimg img { aspect-ratio:5/4; object-fit:cover; }
[class*="st-key-card_menu"] img { aspect-ratio:16/10; object-fit:cover; }
.st-key-aboutimg img { aspect-ratio:4/3; object-fit:cover; border-radius:24px; }
.ph { aspect-ratio:4/3; background:#dfe6cd; border-radius:24px; display:flex; align-items:center; justify-content:center; color:#28583a; font-weight:600; font-size:18px; }

/* ---- borang ---- */
[data-testid="stForm"] { background:#fff; border:0 !important; border-radius:28px; padding:36px; box-shadow:0 8px 28px rgba(21,60,39,.08); }
[data-baseweb="input"], [data-baseweb="base-input"], [data-baseweb="textarea"], [data-baseweb="select"] > div { background:#fff !important; border-radius:14px !important; }
[data-baseweb="input"], [data-baseweb="textarea"], [data-baseweb="select"] > div { border:1px solid #cfd6c0 !important; }
input, textarea { color:#20271f !important; }
[data-testid="stWidgetLabel"] p { font-weight:600; font-size:14px; }
[data-testid="stNumberInputStepDown"], [data-testid="stNumberInputStepUp"] { display:none !important; }

/* ---- admin: jadual tempahan ---- */
.st-key-card_orders { gap:0 !important; }
.st-key-ordercard, .st-key-orderhead, .st-key-ordertotal, [class*="st-key-orow"] { gap:0 !important; }
.st-key-orderhead, .st-key-ordertotal { background:#f4f1e4; }
.st-key-orderhead { border-radius:12px 12px 0 0; }
.st-key-ordertotal { border-radius:0 0 12px 12px; }
[class*="st-key-orow"] { border-bottom:1px solid #eee9d9; }
.st-key-orderhead [data-testid="stHorizontalBlock"], .st-key-ordertotal [data-testid="stHorizontalBlock"], [class*="st-key-orow"] [data-testid="stHorizontalBlock"] { gap:0 !important; align-items:stretch !important; }
.st-key-orderhead [data-testid="stColumn"], .st-key-ordertotal [data-testid="stColumn"], [class*="st-key-orow"] [data-testid="stColumn"] { padding:0 !important; }
.st-key-orderhead [data-testid="stColumn"] > [data-testid="stVerticalBlock"],
.st-key-ordertotal [data-testid="stColumn"] > [data-testid="stVerticalBlock"],
[class*="st-key-orow"] [data-testid="stColumn"] > [data-testid="stVerticalBlock"] { justify-content:center; height:100%; padding:14px 10px; gap:0 !important; }
.st-key-orderhead [data-testid="stColumn"] > [data-testid="stVerticalBlock"],
.st-key-ordertotal [data-testid="stColumn"] > [data-testid="stVerticalBlock"] { padding:14px 10px; }
.st-key-orderhead [data-testid="stColumn"]:first-child > [data-testid="stVerticalBlock"],
.st-key-ordertotal [data-testid="stColumn"]:first-child > [data-testid="stVerticalBlock"],
[class*="st-key-orow"] [data-testid="stColumn"]:first-child > [data-testid="stVerticalBlock"] { padding-left:20px; }
[class*="st-key-orow"] [data-testid="stColumn"]:first-child { background:#f4f1e4; }
.cell { font-size:16px; color:#20271f; line-height:1.4; }
.cell small { display:block; color:#566050; font-size:12px; margin-top:2px; }
.cname { font-weight:700; font-size:14px; letter-spacing:1.5px; color:#3d4a3a; }
.hub { display:inline-block; margin-left:10px; vertical-align:middle; background:#d6aa55; color:#153c27 !important; font-weight:800; font-size:15px; text-decoration:none !important; padding:11px 20px; border-radius:999px; white-space:nowrap; }
[class*="st-key-orow"] [data-testid="stButton"] button { min-height:0 !important; padding:8px 18px !important; line-height:1.25; }
[class*="st-key-orow"] [data-testid="stButton"] button p { font-size:15px; }
[class*="st-key-orow"] [data-testid="stButton"] button[kind="secondary"], [class*="st-key-orow"] [data-testid="stButton"] button[data-testid="stBaseButton-secondary"] { background:transparent !important; border:0 !important; color:#8a3a22 !important; padding:4px 8px !important; }

/* ---- admin: tetapan ---- */
.st-key-togglewrap label { width:100%; flex-direction:row-reverse; justify-content:space-between; align-items:center; }
.st-key-togglewrap label p { font-weight:800; font-size:18px; color:#153c27; }
</style>
""",
    unsafe_allow_html=True,
)


# =========================================================
# BAR ATAS
# =========================================================
def public_nav():
    with st.container(key="topnav"):
        c1, c2, c3 = st.columns([3.1, 4.6, 1.8], vertical_alignment="center")
        with c1:
            H(f'<span class="logo">{BRAND}</span>')
        with c2:
            with st.container(key="navtabs"):
                items = [("home", "Utama"), ("menu", "Menu & Tempah"), ("about", "Tentang & Soalan Lazim")]
                if st.session_state.admin_ok:
                    items.append(("admin", "Admin"))
                for col, (k, label) in zip(st.columns(len(items)), items):
                    col.button(label, key=f"nav_{k}", type="primary" if st.session_state.page == k else "secondary", on_click=go, args=(k,))
        with c3:
            badge = '<span class="pill">● Tempahan Dibuka</span>' if is_open else '<span class="pill off">● Tempahan Ditutup</span>'
            H(f'<div style="text-align:right">{badge}</div>')


def admin_nav():
    with st.container(key="topnav"):
        c1, c2 = st.columns([5, 1.1], vertical_alignment="center")
        with c1:
            H(f'<span class="logo">{BRAND} · Panel Admin</span>')
        if st.session_state.admin_ok:
            if c2.button("Log Keluar", key="adm_out", type="primary", width="stretch"):
                st.session_state.admin_ok = False
                st.session_state.page = "home"
                st.query_params.clear()
                st.rerun()


def footer():
    with st.container(key="sitefooter"):
        H(
            f"""<div style="display:flex;justify-content:space-between;align-items:center;gap:16px;flex-wrap:wrap">
            <div><div class="h3" style="font-size:20px">{BRAND}</div>
            <div class="mut" style="font-size:14px">Teluk Bahang, Pulau Pinang · WhatsApp 019-419 8139</div></div>
            <a class="btn g" href="https://wa.me/{WHATSAPP_NUMBER}" target="_blank">WhatsApp Kami</a></div>"""
        )


# =========================================================
# HALAMAN: UTAMA
# =========================================================
def page_home():
    space(40)
    left, right = st.columns([1.1, 1], gap="large", vertical_alignment="center")
    with left:
        H(
            f"""<div class="eb">RASA TRADISI TELUK BAHANG</div>
            <div class="h1">Nasi Lemak Daun Pisang, dari hati.</div>
            <p class="lead">Ringkas, sedap dan mengenyangkan. Tempah hari ini, ambil esok pagi pada harga mesra RM{PRICE:.2f} sebungkus.</p>"""
        )
        with st.container(key="herobtns"):
            b1, b2 = st.columns(2)
            b1.button("Tempah Sekarang", key="hero_order", type="primary", on_click=go, args=("menu",))
            b2.button("Lihat Menu", key="hero_menu", type="primary", on_click=go, args=("menu",))
    with right:
        with st.container(key="heroimg"):
            st.image(FOOD_IMAGE, width="stretch")

    space(24)
    H(
        f"""<div class="grid3">
        <div class="card"><div class="h3">Bungkus Daun Pisang</div><span class="mut">Sentuhan tradisi, wangi dan segar.</span></div>
        <div class="card"><div class="h3">Harga Mesra</div><span class="mut">Hanya RM{PRICE:.2f} sebungkus.</span></div>
        <div class="card"><div class="h3">Ambil Sendiri</div><span class="mut">Esok, {PICKUP_TIME}, Teluk Bahang.</span></div></div>"""
    )

    space(40)
    H('<div class="eb">CARA TEMPAH</div><div class="h2">Tiga langkah mudah</div>')
    space(8)
    H(
        f"""<div class="grid3">
        <div class="card"><div class="num">1</div><div class="h3">Pilih menu</div><span class="mut">Pilih nasi lemak dan bilangan bungkus.</span></div>
        <div class="card"><div class="num">2</div><div class="h3">Hantar ke WhatsApp</div><span class="mut">Tempahan terus sampai ke pemilik untuk pengesahan.</span></div>
        <div class="card"><div class="num">3</div><div class="h3">Ambil esok pagi</div><span class="mut">Datang ambil antara {PICKUP_TIME}.</span></div></div>"""
    )

    space(40)
    with st.container(key="cta_panel"):
        H(
            """<div class="h2" style="color:#fff;font-size:36px">Nikmati sarapan anda esok.</div>
            <p style="color:#e8efe2;margin:12px 0 8px">Jangan lupa buat preorder hari ini. Hanya RM2 sebungkus!</p>"""
        )
        st.button("Tempah Sekarang", key="cta_order", type="primary", on_click=go, args=("menu",))


# =========================================================
# HALAMAN: MENU & TEMPAH
# =========================================================
def page_menu():
    space(40)
    H(f'<div class="eb">MENU</div><div class="h2" style="font-size:40px">Pilih kegemaran anda</div><p class="mut" style="margin-top:8px">Setiap bungkus RM{PRICE:.2f}.</p>')
    cols = st.columns(2, gap="large")
    for i, (col, (name, desc)) in enumerate(zip(cols, MENU.items()), start=1):
        with col:
            with st.container(key=f"card_menu{i}"):
                st.image(FOOD_IMAGE, width="stretch")
                H(f'<div class="h3" style="font-size:24px;margin-top:6px">{name}</div><p class="mut">{desc}</p><b style="color:#153c27">RM{PRICE:.2f} / bungkus</b>')

    space(40)
    info, form_col = st.columns([0.8, 1.2], gap="large")
    with info:
        H(
            f"""<div class="eb">TEMPAHAN ONLINE</div><div class="h2" style="font-size:36px">Tempah nasi lemak anda</div>
            <p class="mut" style="margin:12px 0 20px">Pesanan dihantar terus ke WhatsApp pemilik untuk pengesahan.</p>
            <div class="panel"><b>Tarikh pickup:</b> Esok (dikemas kini automatik)<br><b>Waktu:</b> {PICKUP_TIME}<br><b>Alamat penuh:</b> diberikan selepas pengesahan</div>"""
        )
    with form_col:
        if not is_open:
            msg = escape(f'{settings["closed_reason"]} {settings["custom_message"]}'.strip())
            H(f'<div class="panel"><b>🌿 Tempahan ditutup sementara</b><br>{msg}</div>')
            return
        with st.form("booking_form"):
            c1, c2 = st.columns(2)
            customer = c1.text_input("Nama pelanggan", placeholder="Nama anda")
            phone = c2.text_input("Nombor telefon", placeholder="0123456789")
            c3, c4 = st.columns(2)
            chosen = c3.selectbox("Pilihan menu", ["Pilih menu"] + list(MENU.keys()))
            qty = c4.number_input("Kuantiti", min_value=1, max_value=MAX_QUANTITY, value=1, step=1)
            notes = st.text_input("Nota tambahan (pilihan)", placeholder="Jika ada permintaan tambahan")
            total = qty * PRICE
            H(f'<div class="panel" style="display:flex;justify-content:space-between;align-items:center"><b>Jumlah bayaran</b><b style="font-size:28px;color:#153c27">RM{total:.2f}</b></div>')
            submitted = st.form_submit_button("Hantar Tempahan Melalui WhatsApp →", type="primary", width="stretch")

        if submitted:
            digits = "".join(ch for ch in phone if ch.isdigit())
            if not customer.strip() or not phone.strip() or chosen == "Pilih menu":
                st.error("Sila lengkapkan nama, nombor telefon dan pilihan menu.")
            elif not 8 <= len(digits) <= 15:
                st.error("Sila masukkan nombor telefon yang sah.")
            else:
                order_id = None
                if db:
                    try:
                        order_id = create_order(
                            {
                                "customer_name": customer.strip(),
                                "phone": phone.strip(),
                                "menu": chosen,
                                "quantity": int(qty),
                                "total": float(total),
                                "pickup_date": PICKUP_DATE.isoformat(),
                                "notes": notes.strip() or None,
                                "status": "pending",
                            }
                        )["id"]
                    except Exception:
                        st.warning("Tempahan belum dapat disimpan dalam sistem, tetapi anda masih boleh hantar melalui WhatsApp.")
                ref = f"(No. tempahan: #{order_id})\n" if order_id else ""
                msg = (
                    "🍃 *TEMPAHAN HALINA NASI LEMAK DAUN PISANG*\n"
                    f"{ref}\n"
                    f"👤 Nama: {customer.strip()}\n"
                    f"📞 Telefon: {phone.strip()}\n\n"
                    f"🍚 Menu: {chosen}\n"
                    f"🔢 Kuantiti: {qty} bungkus\n"
                    f"💰 Jumlah: RM{total:.2f}\n\n"
                    f"📅 Tarikh tempahan: {TODAY.strftime('%d-%m-%Y')}\n"
                    f"📅 Tarikh pickup: {PICKUP_DATE.strftime('%d-%m-%Y')}\n"
                    f"🕗 Waktu pickup: {PICKUP_TIME}\n"
                    "📍 Kaedah: Self Pickup\n\n"
                    f"📝 Nota: {notes.strip() or 'Tiada'}\n\n"
                    "Mohon pengesahan tempahan. Terima kasih!"
                )
                st.session_state.last_order = f"https://wa.me/{WHATSAPP_NUMBER}?text={quote(msg)}"

        if st.session_state.last_order:
            st.success("Tempahan anda sudah disediakan. Tekan butang di bawah untuk hantar ke WhatsApp.")
            st.link_button("Buka WhatsApp untuk Hantar Tempahan", st.session_state.last_order, type="primary", width="stretch")


# =========================================================
# HALAMAN: TENTANG & SOALAN LAZIM
# =========================================================
def page_about():
    space(40)
    a1, a2 = st.columns(2, gap="large", vertical_alignment="center")
    with a1:
        if ABOUT_IMAGE:
            with st.container(key="aboutimg"):
                st.image(ABOUT_IMAGE, width="stretch")
        else:
            H('<div class="ph">Foto suasana / gerai</div>')
    with a2:
        H(
            """<div class="eb">CERITA HALINA</div><div class="h2" style="font-size:40px">Sarapan tradisi, dari hati.</div>
            <p class="mut" style="margin:16px 0">Halina Nasi Lemak Daun Pisang membawakan pilihan sarapan yang ringkas dan mesra untuk masyarakat sekitar Teluk Bahang.</p>
            <p class="mut">Kami percaya makanan yang sedap tidak semestinya mahal. Sebab itu setiap bungkus hanya RM2.</p>
            <div class="panel" style="margin-top:20px"><b>Terima kasih kerana menyokong perniagaan kecil tempatan.</b></div>"""
        )

    space(48)
    faqs = [
        ("Berapakah harga nasi lemak?", "Kedua-dua pilihan menu berharga RM2.00 sebungkus."),
        ("Bolehkah ambil pada hari yang sama?", "Tempahan untuk pengambilan keesokan hari. Sila preorder lebih awal."),
        ("Di mana lokasi pengambilan?", "Sekitar Pasar Teluk Bahang. Alamat penuh diberikan selepas pengesahan."),
        ("Pukul berapa boleh ambil?", f"Antara {PICKUP_TIME}."),
    ]
    cards = "".join(f'<div class="card" style="margin-bottom:12px;height:auto"><div class="h3" style="font-size:18px">{q}</div><span class="mut">{a}</span></div>' for q, a in faqs)
    H(f'<div style="max-width:860px;margin:0 auto"><div class="h2" style="font-size:36px;margin-bottom:20px">Soalan lazim</div>{cards}</div>')

    space(40)
    H(
        f"""<div style="background:#153c27;border-radius:28px;padding:40px;display:flex;justify-content:space-between;align-items:center;gap:24px;flex-wrap:wrap">
        <div><div class="h3" style="color:#fff;font-size:26px">{BRAND}</div>
        <p style="color:#e8efe2;margin:0">Berhampiran Pasar Teluk Bahang, Jalan Hassan Abbas, 11050 Teluk Bahang, Pulau Pinang.</p></div>
        <a class="btn" href="{MAPS_URL}" target="_blank">Lihat Peta →</a></div>"""
    )


# =========================================================
# HALAMAN: LOG MASUK ADMIN (buka dengan ?admin=1)
# =========================================================
def page_login():
    admin_nav()
    space(60)
    _, mid, _ = st.columns([1, 1.2, 1])
    with mid:
        with st.container(key="card_login"):
            H('<div class="eb">ADMIN</div><div class="h2" style="font-size:32px">Log masuk</div>')
            with st.form("login_form", border=False):
                pin = st.text_input("PIN admin", type="password")
                ok = st.form_submit_button("Log Masuk", type="primary", width="stretch")
            if ok:
                if pin == ADMIN_PIN:
                    st.session_state.admin_ok = True
                    st.session_state.page = "admin"
                    st.query_params.clear()
                    st.rerun()
                else:
                    st.error("PIN tidak betul.")
            if ADMIN_PIN == "1234":
                st.caption("⚠️ PIN masih 1234. Tukar ADMIN_PIN dalam secrets sebelum guna.")


# =========================================================
# HALAMAN: ADMIN
# =========================================================
ORDER_COLS = [14, 24, 16, 7, 11, 11, 12, 5]


def page_admin():
    admin_nav()
    space(40)
    H('<div class="eb">ADMIN</div><div class="h2" style="font-size:44px">Tempahan pelanggan</div><p class="mut" style="margin-top:10px;font-size:17px">Semak siapa yang tempah, hubungi mereka di WhatsApp dan kemas kini status.</p>')
    if not db:
        st.error("Database belum disambung. Tambah SUPABASE_URL dan SUPABASE_KEY dalam Streamlit secrets (lihat setup.sql).")
        return
    try:
        df = fetch_orders()
    except Exception as e:
        st.error(f"Gagal membaca tempahan: {e}")
        return
    if df.empty:
        df = pd.DataFrame(columns=["id", "created_at", "customer_name", "phone", "menu", "quantity", "total", "pickup_date", "notes", "status"])
    df["total"] = pd.to_numeric(df["total"]).fillna(0.0)
    df["quantity"] = pd.to_numeric(df["quantity"]).fillna(0).astype(int)

    cost_per_pack = float(settings.get("cost_per_pack") or 0)
    counted = df[df["status"].isin(["paid", "delivered"])]
    sales, packs = float(counted["total"].sum()), int(counted["quantity"].sum())
    cost = packs * cost_per_pack
    profit = sales - cost
    unpaid = float(df[df["status"] == "pending"]["total"].sum())

    space(8)
    H(
        f"""<div class="grid4">
        <div class="stat"><span>Jumlah tempahan</span><b>{len(df)}</b></div>
        <div class="stat"><span>Belum bayar</span><b>RM{unpaid:.2f}</b></div>
        <div class="stat"><span>Jualan (Paid + Delivered)</span><b>RM{sales:.2f}</b></div>
        <div class="stat hl"><span>Untung bersih</span><b>RM{profit:.2f}</b></div></div>"""
    )
    space(24)

    counts = df["status"].value_counts()
    flt = st.session_state.ofilter
    view = df if flt == "all" else df[df["status"] == flt]

    with st.container(key="card_orders"):
        with st.container(key="filtertabs"):
            opts = [("all", f"Semua ({len(df)})")] + [(k, f"{v} ({int(counts.get(k, 0))})") for k, v in STATUSES.items()]
            for col, (k, label) in zip(st.columns(len(opts)), opts):
                col.button(label, key=f"flt_{k}", type="primary" if flt == k else "secondary", on_click=set_filter, args=(k,))
        with st.container(key="orderhead"):
            for c, t in zip(st.columns(ORDER_COLS), ["PELANGGAN", "WHATSAPP", "MENU", "QTY", "JUMLAH", "STATUS", "TINDAKAN", ""]):
                c.markdown(f'<div class="th">{t}</div>', unsafe_allow_html=True)
        if view.empty:
            st.info("Tiada tempahan di sini.")
        with st.container(key="ordercard"):
            for _, o in view.iterrows():
                oid, status = int(o["id"]), o["status"]
                with st.container(key=f"orow_{oid}"):
                    c = st.columns(ORDER_COLS)
                    c[0].markdown(f'<div class="cname">{escape(str(o["customer_name"]))}</div>', unsafe_allow_html=True)
                    c[1].markdown(
                        f'<div class="cell">{escape(fmt_phone(o["phone"]))}<a class="hub" href="https://wa.me/{wa_number(o["phone"])}" target="_blank">Hubungi</a></div>',
                        unsafe_allow_html=True,
                    )
                    note = o.get("notes")
                    extra = f"<small>📝 {escape(str(note))}</small>" if pd.notna(note) and str(note).strip() else ""
                    c[2].markdown(f'<div class="cell">{escape(str(o["menu"]))}{extra}</div>', unsafe_allow_html=True)
                    c[3].markdown(f'<div class="cell">{int(o["quantity"])}</div>', unsafe_allow_html=True)
                    c[4].markdown(f'<div class="cell">RM{float(o["total"]):.2f}</div>', unsafe_allow_html=True)
                    c[5].markdown(f'<span class="st {STATUS_CLASS.get(status, "p")}">{STATUSES.get(status, status)}</span>', unsafe_allow_html=True)
                    if status == "pending" and c[6].button("Tandakan Paid", key=f"paid_{oid}", type="primary"):
                        set_status(oid, "paid"); st.rerun()
                    elif status == "paid" and c[6].button("Tandakan Hantar", key=f"del_{oid}", type="primary"):
                        set_status(oid, "delivered"); st.rerun()
                    elif status == "cancelled" and c[6].button("Pulihkan", key=f"res_{oid}"):
                        set_status(oid, "pending"); st.rerun()
                    if status in ("pending", "paid") and c[7].button("Batal", key=f"can_{oid}"):
                        set_status(oid, "cancelled"); st.rerun()
        with st.container(key="ordertotal"):
            tc = st.columns(ORDER_COLS)
            tc[0].markdown('<div class="cell"><b>Jumlah</b></div>', unsafe_allow_html=True)
            tc[3].markdown(f'<div class="cell"><b>{int(view["quantity"].sum())}</b></div>', unsafe_allow_html=True)
            tc[4].markdown(f'<div class="cell"><b>RM{float(view["total"].sum()):.2f}</b></div>', unsafe_allow_html=True)

    space(24)
    p1, p2 = st.columns(2, gap="large")
    with p1:
        with st.container(key="card_profit"):
            H('<div class="h3" style="font-size:28px">Kiraan untung</div><p class="mut" style="margin:6px 0 14px">Hanya tempahan Paid dan Delivered dikira.</p>')
            st.number_input("Kos sebungkus (RM)", min_value=0.0, value=cost_per_pack, step=0.05, format="%.2f", key="cost_input", on_change=save_cost)
            H(
                f"""<div style="display:flex;flex-direction:column;gap:12px;margin-top:14px">
                <div style="display:flex;justify-content:space-between;font-size:17px"><span>Jualan</span><b>RM{sales:.2f}</b></div>
                <div style="display:flex;justify-content:space-between;font-size:17px"><span>Kos ({packs} bungkus × RM{cost_per_pack:.2f})</span><b>RM{cost:.2f}</b></div>
                <div style="display:flex;justify-content:space-between;border-top:1px solid #e6e2d2;padding-top:14px;font-size:26px"><b>Untung bersih</b><b style="color:#153c27">RM{profit:.2f}</b></div></div>"""
            )
    with p2:
        with st.container(key="card_settings"):
            H('<div class="h3" style="font-size:28px">Tetapan tempahan</div><p class="mut" style="margin:6px 0 14px">Buka atau tutup tempahan di laman pelanggan.</p>')
            with st.container(key="togglewrap"):
                open_choice = st.toggle("Buka tempahan", value=is_open, key="toggle_open")
            reason = st.text_input("Sebab penutupan", value=settings["closed_reason"], key="reason_input")
            space(4)
            if st.button("Simpan Tetapan", key="save_settings", type="primary", width="stretch"):
                save_settings({"preorder_open": "true" if open_choice else "false", "closed_reason": reason.strip() or DEFAULT_REASON})
                st.rerun()
    space(40)


# =========================================================
# PAPAR HALAMAN
# =========================================================
page = st.session_state.page
if page == "admin" and not st.session_state.admin_ok:
    page = "home"

if page == "login":
    page_login()
elif page == "admin":
    page_admin()
else:
    public_nav()
    {"home": page_home, "menu": page_menu, "about": page_about}.get(page, page_home)()
    footer()
