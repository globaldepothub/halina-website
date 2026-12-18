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
HERO_BACKGROUND = "https://images.squarespace-cdn.com/content/v1/5a6bc416a9db092faf63baf0/1643673361389-OEXZO0ASH2L0VTEA868E/0C2A1010%2Bcopy.jpg?format=2000w"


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
    st.markdown(f'<div class="sp" style="--h:{px}px;height:var(--h)"></div>', unsafe_allow_html=True)


LOGO_HTML = '<span class="brand-lockup"><span class="brand-name">HALINA</span><span class="brand-tag">NASI LEMAK DAUN PISANG</span></span>'
ICON_LEAF = '<svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="#153c27" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M11 20A7 7 0 0 1 9.8 6.1C15.5 5 17 4.48 19 2c1 2 2 4.18 2 8 0 5.5-4.78 10-10 10Z"/><path d="M2 21c0-3 1.85-5.36 5.08-6C9.5 14.52 12 13 13 12"/></svg>'
ICON_COIN = '<svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="#153c27" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="9"/><path d="M12 7v10"/><path d="M15 9.5c0-1-1.3-1.8-3-1.8s-3 .8-3 1.8 1.3 1.6 3 2.2 3 1.2 3 2.3-1.3 1.8-3 1.8-3-.8-3-1.8"/></svg>'
ICON_PIN = '<svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="#153c27" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M20 10c0 6-8 12-8 12s-8-6-8-12a8 8 0 0 1 16 0Z"/><circle cx="12" cy="10" r="3"/></svg>'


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
@media (max-width:800px) { .grid3 { grid-template-columns:1fr; } .grid4 { grid-template-columns:repeat(2,1fr); } }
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
.brw { display:inline-flex; align-items:center; gap:10px; }
.mk, .mbr, .ic, .lm, .pt-m, .ad-m, .faq-m, .heroart, .wai, .qd { display:none; }
.ad-d, .pt-d, .ld { display:inline; }
.ftr { display:flex; justify-content:space-between; align-items:center; gap:16px; flex-wrap:wrap; }
.st-key-mnav { display:none; }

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

/* =========================================================
   TELEFON (<= 640px) - ikut mockup telefon (desktop tak berubah)
   ========================================================= */
@media (max-width:640px) {
  .block-container { padding:0 24px 120px !important; }
  .sp { height:calc(var(--h) * .8) !important; }
  p { line-height:1.6; }

  /* skala tulisan */
  .h1 { line-height:1.1 !important; }
  .h2 { font-size:1.8rem !important; line-height:1.2 !important; }
  .h3 { line-height:1.3 !important; }
  .eb { font-size:13px; letter-spacing:3px; }
  .mut { font-size:15.6px !important; line-height:1.5; }
  .lead { font-size:18px !important; line-height:1.6 !important; margin:14px 0 8px !important; max-width:none; }
  .panel { padding:16px 18px; border-radius:20px; line-height:2; font-size:13px; }
  .panel.pn15 { font-size:15px; line-height:1.5; }
  .panel.tot { font-size:15px; line-height:1.5; }
  .panel.tot b:last-child { font-size:24px !important; }

  /* bar atas */
  .st-key-topnav { padding:16px 24px !important; margin-bottom:0; }
  .st-key-topnav [data-testid="stHorizontalBlock"] { flex-direction:row !important; flex-wrap:nowrap !important; align-items:center !important; gap:8px !important; }
  .st-key-topnav [data-testid="stColumn"], .st-key-topnav [data-testid="column"] { width:auto !important; min-width:0 !important; flex:0 0 auto !important; }
  .st-key-topnav [data-testid="stColumn"]:first-child { flex:1 1 auto !important; }
  [data-testid="stColumn"]:has(.st-key-navtabs) { display:none !important; }
  .brw { gap:12px; }
  .mk { display:inline-flex; width:44px; height:44px; border-radius:50%; background:#153c27; color:#d6aa55; font-family:'Playfair Display',serif; font-weight:800; font-size:20px; align-items:center; justify-content:center; flex:none; }
  .mbr, .ad-m { display:inline; }
  .ad-d, .pt-d { display:none; }
  .pt-m { display:inline; }
  .logo { font-size:18px; line-height:1.25; white-space:normal; }
  .ad-m small { font-family:'Playfair Display',serif; font-weight:700; font-size:15.6px; color:#566050; }
  .pill { font-size:15px; padding:5px 16px; }
  .st-key-topnav [data-testid="stButton"] button { min-height:45px !important; padding:0 22px !important; }
  .st-key-topnav [data-testid="stButton"] button p { font-size:16px !important; line-height:1.25 !important; }

  /* bar tab bawah */
  .st-key-mnav { display:flex !important; position:fixed; left:0; right:0; bottom:0; z-index:1000; background:#fff; border-top:1px solid #eee9d9; padding:10px 12px calc(14px + env(safe-area-inset-bottom)); }
  .st-key-mnav [data-testid="stHorizontalBlock"] { flex-direction:row !important; flex-wrap:nowrap !important; gap:0 !important; justify-content:space-around; align-items:center; }
  .st-key-mnav [data-testid="stColumn"], .st-key-mnav [data-testid="column"] { flex:1 1 0 !important; width:auto !important; min-width:0 !important; display:flex; justify-content:center; }
  .st-key-mnav [data-testid="stColumn"] > [data-testid="stVerticalBlock"] { align-items:center; width:auto; }
  .st-key-mnav [data-testid="stButton"] { width:auto; }
  .st-key-mnav button { width:auto !important; min-width:82px; min-height:64px !important; padding:0 16px !important; border-radius:20px !important; background:transparent !important; border:0 !important; box-shadow:none !important; color:#566050 !important; display:flex; flex-direction:column; align-items:center; justify-content:center; gap:3px; }
  .st-key-mnav button::before { content:""; width:24px; height:24px; background:currentColor; -webkit-mask:var(--ico) center / contain no-repeat; mask:var(--ico) center / contain no-repeat; }
  .st-key-mnav button p { font-size:13px !important; font-weight:700 !important; line-height:1.2 !important; margin:0 !important; color:inherit !important; }
  .st-key-mnav button[kind="primary"], .st-key-mnav button[data-testid="stBaseButton-primary"] { background:#153c27 !important; color:#fff !important; }
  .st-key-mnav_home { --ico:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='black' stroke-width='2' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpath d='M5 12l-2 0l9 -9l9 9l-2 0'/%3E%3Cpath d='M5 12v7a2 2 0 0 0 2 2h10a2 2 0 0 0 2 -2v-7'/%3E%3Cpath d='M9 21v-6a2 2 0 0 1 2 -2h2a2 2 0 0 1 2 2v6'/%3E%3C/svg%3E"); }
  .st-key-mnav_menu { --ico:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='black' stroke-width='2' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpath d='M5 3v4a3 3 0 0 0 6 0v-4'/%3E%3Cpath d='M8 10v11'/%3E%3Cpath d='M19 3v12h-5c-.023 -3.681 .184 -7.406 5 -12z'/%3E%3Cpath d='M19 15v6'/%3E%3C/svg%3E"); }
  .st-key-mnav_about { --ico:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='black' stroke-width='2' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpath d='M3 12a9 9 0 1 0 18 0a9 9 0 0 0 -18 0'/%3E%3Cpath d='M12 9h.01'/%3E%3Cpath d='M11 12h1v4h1'/%3E%3C/svg%3E"); }
  .st-key-mnav_admin { --ico:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='black' stroke-width='2' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpath d='M12 3a12 12 0 0 0 8.5 3a12 12 0 0 1 -8.5 15a12 12 0 0 1 -8.5 -15a12 12 0 0 0 8.5 -3'/%3E%3C/svg%3E"); }

  /* utama: gambar dahulu, butang penuh lebar */
  .st-key-hero [data-testid="stHorizontalBlock"] { flex-direction:column-reverse !important; flex-wrap:nowrap !important; gap:32px !important; }
  .st-key-hero [data-testid="stColumn"] { width:100% !important; min-width:0 !important; flex:none !important; }
  .st-key-heroimg { display:none !important; }
  .heroart { display:block; position:relative; border-radius:28px; overflow:hidden; aspect-ratio:342 / 339; background:#3f8c3a; }
  .heroart svg { position:absolute; inset:0; width:100%; height:100%; display:block; }
  .pchip { position:absolute; left:17px; bottom:17px; height:48px; display:flex; align-items:center; gap:6px; background:#fff; color:#566050; border-radius:999px; padding:0 27px 0 19px; font-size:15.6px; font-weight:500; line-height:1; white-space:nowrap; }
  .pchip b { font-family:'Playfair Display',serif; font-weight:800; font-size:20px; color:#153c27; }
  .st-key-heroimg { position:relative; }
  .st-key-heroimg img { aspect-ratio:342 / 339 !important; height:auto; width:100%; border-radius:28px; }
  .st-key-herobtns [data-testid="stHorizontalBlock"] { flex-direction:column !important; gap:16px !important; }
  .st-key-herobtns [data-testid="stColumn"], .st-key-herobtns [data-testid="column"] { width:100% !important; flex:none !important; }
  .st-key-herobtns button { width:100% !important; min-height:60px !important; padding:0 !important; }
  .st-key-herobtns button p, .st-key-cta_order button p { font-size:20px !important; font-weight:800 !important; }
  .st-key-herobtns [data-testid="stButton"] { width:100%; }
  .st-key-hero_menu [data-testid="stButton"] button, .st-key-hero_menu [data-testid="stButton"] button[kind="primary"], .st-key-hero_menu [data-testid="stButton"] button[data-testid="stBaseButton-primary"] { background:transparent !important; border:1.5px solid #153c27 !important; color:#153c27 !important; }
  .st-key-hero_menu [data-testid="stButton"] button p, .st-key-hero_menu [data-testid="stButton"] button[kind="primary"] p { color:#153c27 !important; }

  /* kad maklumat jadi satu kad */
  .grid3.info { gap:0; background:#fff; border:1px solid #eee9d9; border-radius:28px; padding:10px 24px; }
  .grid3.info .card { display:flex; align-items:center; gap:16px; background:none; box-shadow:none; border-radius:0; padding:16px 0; height:auto; }
  .grid3.info .card + .card { border-top:1px solid #eee9d9; }
  .grid3.info .h3 { font-size:18px !important; margin:0 0 4px; }
  .ic { display:flex; width:48px; height:48px; border-radius:50%; background:#edf1df; align-items:center; justify-content:center; flex:none; }

  /* langkah: garis masa */
  .grid3.steps { display:block; border-left:2px solid #d6e0c2; margin-left:19px; padding-left:35px; }
  .grid3.steps .card { position:relative; background:none; box-shadow:none; border-radius:0; padding:0 0 20px; height:auto; }
  .grid3.steps .card:last-child { padding-bottom:0; }
  .grid3.steps .num { position:absolute; left:-56px; top:0; width:40px; height:40px; margin:0; font-size:17px; }
  .grid3.steps .h3 { padding-top:6px; }

  /* panel CTA */
  .st-key-cta_panel { position:relative; overflow:hidden; border-radius:28px; padding:44px 30px 44px; }
  .st-key-cta_panel::before, .st-key-cta_panel::after { content:""; position:absolute; border-radius:50%; background:#1d4d33; }
  .st-key-cta_panel::before { right:-40px; top:-40px; width:140px; height:140px; }
  .st-key-cta_panel::after { left:-30px; bottom:-50px; width:130px; height:130px; }
  .st-key-cta_panel > div { position:relative; z-index:1; }
  .st-key-cta_panel p { font-size:18px; }
  .st-key-cta_panel [data-testid="stButton"], .st-key-cta_order button { width:100% !important; }
  .st-key-cta_order button { min-height:60px !important; padding:0 !important; }

  /* footer */
  .st-key-sitefooter { background:transparent; border-top:0; padding-top:0; padding-bottom:8px; margin-top:16px; padding-left:24px !important; padding-right:24px !important; }
  .ftr { flex-direction:column; text-align:center; gap:16px; }
  .ftr .mut { font-size:15.6px !important; }
  .ftr .btn.g { width:100%; background:transparent; border:1.5px solid #153c27; color:#153c27 !important; min-height:52px; font-size:20px; gap:10px; }
  .wai { display:inline-block; }

  /* menu */
  [class*="st-key-card_menu"] { flex-direction:row !important; align-items:flex-start !important; gap:14px !important; padding:14px; border-radius:24px; margin-bottom:12px; }
  [class*="st-key-card_menu"] > div:first-child { flex:0 0 92px; width:92px; max-width:92px; }
  [class*="st-key-card_menu"] > div:last-child { flex:1; min-width:0; }
  [class*="st-key-card_menu"] img { width:92px !important; height:92px; aspect-ratio:1 !important; border-radius:20px; }
  [class*="st-key-card_menu"] .mn-name { font-size:17px !important; margin-top:0 !important; }
  [class*="st-key-card_menu"] .mut { font-size:13px; margin:4px 0 6px; }
  [data-testid="stForm"] { padding:22px; border-radius:24px; }
  [data-testid="stForm"] [data-testid="stNumberInputStepDown"], [data-testid="stForm"] [data-testid="stNumberInputStepUp"] { display:flex !important; }
  [data-testid="stForm"] [data-testid="stFormSubmitButton"] button { min-height:56px; }

  /* tentang */
  .ph { aspect-ratio:auto; height:200px; border-radius:28px; }
  .st-key-aboutimg img { border-radius:28px; }
  .faq-d { display:none; }
  .faq-m { display:block; background:#fff; border:1px solid #eee9d9; border-radius:24px; padding:4px 18px; }
  .faq-m details { padding:14px 0; }
  .faq-m details + details { border-top:1px solid #eee9d9; }
  .faq-m summary { list-style:none; cursor:pointer; display:flex; justify-content:space-between; align-items:center; gap:12px; font-weight:700; font-size:15px; }
  .faq-m summary::-webkit-details-marker { display:none; }
  .faq-m summary::after { content:""; width:8px; height:8px; border-right:2px solid #153c27; border-bottom:2px solid #153c27; transform:rotate(45deg); flex:none; margin-right:4px; }
  .faq-m details[open] summary::after { transform:rotate(-135deg); }
  .faq-m details div { margin-top:6px; font-size:13px; color:#566050; }
  .mapb { flex-direction:column; align-items:stretch !important; padding:28px 24px !important; border-radius:28px !important; gap:16px !important; }
  .mapb .btn { width:100%; min-height:44px; }


  /* admin */
  .grid4 { grid-template-columns:repeat(3,minmax(0,1fr)); gap:10px; }
  .stat { padding:18px 16px; border-radius:28px; box-shadow:none; border:1px solid #eee9d9; }
  .stat span { font-size:14px; line-height:1.6; }
  .stat b { font-size:20px; margin-top:2px; line-height:1.2; }
  .stat.hl { grid-column:1 / -1; order:-1; padding:26px; border:0; }
  .stat.hl span { font-size:15.6px; }
  .stat.hl b { font-size:38px; margin-top:4px; }
  .ld { display:none; }
  .lm { display:inline; }
  .st-key-card_orders { background:transparent !important; box-shadow:none !important; padding:0 !important; }
  .st-key-filtertabs [data-testid="stHorizontalBlock"] { flex-wrap:nowrap !important; overflow-x:auto; justify-content:flex-start; }
  .st-key-orderhead { display:none !important; }
  .st-key-ordercard { gap:16px !important; }
  [class*="st-key-orow"] { background:#fff; border:1px solid #eee9d9 !important; border-radius:24px; padding:22px; }
  [class*="st-key-orow"] [data-testid="stHorizontalBlock"] { display:grid !important; grid-template-columns:1fr auto auto; row-gap:13px; column-gap:10px; align-items:center !important; }
  [class*="st-key-orow"] [data-testid="stColumn"], [class*="st-key-orow"] [data-testid="column"] { width:auto !important; min-width:0 !important; flex:none !important; background:transparent !important; }
  [class*="st-key-orow"] [data-testid="stColumn"]:has(> [data-testid="stVerticalBlock"]:empty) { display:none !important; }
  [class*="st-key-orow"] [data-testid="stColumn"] > [data-testid="stVerticalBlock"] { padding:0 !important; height:auto; }
  [class*="st-key-orow"] [data-testid="stColumn"]:nth-child(1) { grid-column:1 / 2; grid-row:1; }
  [class*="st-key-orow"] [data-testid="stColumn"]:nth-child(6) { grid-column:2 / 4; grid-row:1; justify-self:end; }
  [class*="st-key-orow"] [data-testid="stColumn"]:nth-child(2) { grid-column:1 / 4; grid-row:2; }
  [class*="st-key-orow"] [data-testid="stColumn"]:nth-child(3) { grid-column:1 / 3; grid-row:3; align-self:start; }
  [class*="st-key-orow"] [data-testid="stColumn"]:nth-child(5) { grid-column:3 / 4; grid-row:3; justify-self:end; align-self:start; }
  [class*="st-key-orow"] [data-testid="stColumn"]:nth-child(4) { display:none !important; }
  [class*="st-key-orow"] [data-testid="stColumn"]:nth-child(7) { grid-column:1 / 3; grid-row:4; }
  [class*="st-key-orow"] [data-testid="stColumn"]:nth-child(8) { grid-column:3 / 4; grid-row:4; }
  [class*="st-key-orow"] [data-testid="stButton"], [class*="st-key-orow"] [data-testid="stButton"] button { width:100%; }
  [class*="st-key-orow"] [data-testid="stButton"] button { min-height:52px !important; padding:0 18px !important; }
  [class*="st-key-orow"] [data-testid="stButton"] button p { font-size:20px; font-weight:800; white-space:nowrap; }
  [class*="st-key-orow"] [data-testid="stButton"] button[kind="secondary"], [class*="st-key-orow"] [data-testid="stButton"] button[data-testid="stBaseButton-secondary"] { border:1.5px solid #e6c9bf !important; color:#8a3a22 !important; background:transparent !important; }
  [class*="st-key-orow"] [data-testid="stButton"] button[kind="secondary"] p { font-size:17.6px; }
  .cname { font-size:17.6px; letter-spacing:0; color:#20271f; line-height:1.4; }
  .cell { font-size:15.6px; color:#566050; line-height:1.5; }
  .cell.ph2 { display:flex; justify-content:space-between; align-items:center; font-size:18px; color:#20271f; }
  .hub { margin-left:0; font-size:17px; padding:5px 14px; line-height:1.6; }
  .qd { display:inline; }
  .cell.tt { font-weight:700; color:#20271f; padding-right:7px; text-align:right; }
  .cell.tq::after { content:" bungkus ·"; font-weight:400; }
  .st .st, .st { font-size:15px; padding:5px 14px; }
  .st-key-ordertotal { background:#edf1df; border-radius:24px; padding:15px 22px; margin-top:12px; }
  .st-key-ordertotal [data-testid="stHorizontalBlock"] { display:grid !important; grid-template-columns:1fr auto auto; column-gap:6px; align-items:center !important; }
  .st-key-ordertotal [data-testid="stColumn"], .st-key-ordertotal [data-testid="column"] { width:auto !important; min-width:0 !important; flex:none !important; }
  .st-key-ordertotal [data-testid="stColumn"] > [data-testid="stVerticalBlock"] { padding:0 !important; }
  .st-key-ordertotal [data-testid="stColumn"]:nth-child(2), .st-key-ordertotal [data-testid="stColumn"]:nth-child(3), .st-key-ordertotal [data-testid="stColumn"]:nth-child(6), .st-key-ordertotal [data-testid="stColumn"]:nth-child(7), .st-key-ordertotal [data-testid="stColumn"]:nth-child(8) { display:none !important; }
  .st-key-ordertotal .cell { font-size:17.6px; color:#20271f; }
  .st-key-card_profit, .st-key-card_settings, .st-key-card_login { padding:22px; border-radius:24px; }
  .st-key-card_profit .h3, .st-key-card_settings .h3 { font-size:19px !important; }
}


/* =========================================================
   HALINA LANDING HERO — meniru website rujukan
   ========================================================= */
.stApp { background:#f8f5eb; }
.block-container { max-width:1160px !important; padding:0 32px !important; }
.st-key-topnav {
  position:absolute !important; top:0; left:0; z-index:50;
  width:100vw !important; max-width:100vw !important;
  margin:0 !important; padding:18px max(28px, calc((100vw - 1332px)/2)) !important;
  background:transparent !important; border:0 !important;
  box-sizing:border-box !important;
}
.st-key-topnav [data-testid="stHorizontalBlock"] { align-items:center !important; gap:18px !important; }
.brand-lockup { display:flex; flex-direction:column; line-height:1; color:#fff; }
.brand-name { font-family:'Playfair Display',serif; font-size:27px; font-weight:800; letter-spacing:-.8px; color:#fff; }
.brand-tag { color:#d9b15d; font-size:9px; letter-spacing:3px; font-weight:800; margin-top:7px; white-space:nowrap; }
.st-key-navtabs [data-testid="stHorizontalBlock"] { justify-content:flex-end !important; gap:10px !important; }
.st-key-navtabs button { background:transparent !important; color:#fff !important; border:0 !important; border-radius:999px !important; min-height:42px !important; padding:0 13px !important; transition:transform .28s cubic-bezier(.2,.8,.2,1), background .28s ease, box-shadow .28s ease !important; }
.st-key-navtabs button p { color:#fff !important; font-weight:700 !important; font-size:15px !important; }
.st-key-navtabs button:hover { transform:translateY(-3px) scale(1.09) !important; background:rgba(255,255,255,.13) !important; box-shadow:0 8px 22px rgba(0,0,0,.18) !important; }
.st-key-navtabs button:active { transform:scale(.96) !important; }
.st-key-navtabs button[kind="primary"], .st-key-navtabs button[data-testid="stBaseButton-primary"] { background:rgba(255,255,255,.14) !important; }
.st-key-topnav [data-testid="stColumn"]:last-child { display:flex; justify-content:flex-end; }
.st-key-topnav [data-testid="stColumn"]:last-child [data-testid="stMarkdownContainer"] { display:none; }
.st-key-topnav [data-testid="stColumn"]:last-child [data-testid="stButton"] { width:100%; }
.st-key-topnav [data-testid="stColumn"]:last-child button { background:#dfb653 !important; border:1px solid #dfb653 !important; color:#17291d !important; min-height:48px !important; padding:0 25px !important; transition:transform .25s ease, box-shadow .25s ease !important; }
.st-key-topnav [data-testid="stColumn"]:last-child button p { color:#17291d !important; white-space:nowrap !important; }
.st-key-topnav [data-testid="stColumn"]:last-child button:hover { transform:scale(1.07) !important; box-shadow:0 10px 25px rgba(0,0,0,.24) !important; }
.st-key-hero {
  width:100vw !important; max-width:100vw !important;
  margin-left:calc(50% - 50vw) !important; margin-right:calc(50% - 50vw) !important;
  position:relative !important; isolation:isolate; overflow:visible !important;
  min-height:94vh; box-sizing:border-box;
  padding:170px max(28px, calc((100vw - 1332px)/2)) 110px !important;
  display:flex; flex-direction:column; justify-content:center;
  background:#071b10 !important;
  color:#fff !important;
}
.st-key-hero::before {
  content:""; position:absolute; inset:0; z-index:-1; pointer-events:none;
  background-image:linear-gradient(90deg,rgba(3,18,10,.88) 0%,rgba(3,18,10,.76) 48%,rgba(3,18,10,.43) 100%),url('https://images.squarespace-cdn.com/content/v1/5a6bc416a9db092faf63baf0/1643673361389-OEXZO0ASH2L0VTEA868E/0C2A1010%2Bcopy.jpg?format=2000w');
  background-position:center center; background-size:cover; background-repeat:no-repeat;
}
.st-key-hero > div { position:relative; z-index:1; }
.st-key-hero .h1 { text-shadow:0 3px 24px rgba(0,0,0,.32); }
.st-key-hero .eb, .st-key-hero .lead { text-shadow:0 2px 12px rgba(0,0,0,.72); }
.st-key-hero .lead { max-width:560px; }
.st-key-hero [data-testid="stHorizontalBlock"] { width:100%; max-width:1332px; margin:0 auto; }
.st-key-hero [data-testid="stColumn"]:first-child { flex:0 0 min(680px,58%) !important; width:min(680px,58%) !important; }
.st-key-hero [data-testid="stColumn"]:last-child { display:none !important; }
.st-key-hero .eb { color:#dfb653 !important; font-size:12px; letter-spacing:4px; margin-bottom:26px; }
.st-key-hero .eb:before { content:''; display:inline-block; width:32px; height:2px; background:#dfb653; vertical-align:middle; margin-right:12px; }
.st-key-hero .h1 { font-size:clamp(58px,6vw,92px) !important; line-height:1.02 !important; letter-spacing:-2.5px; color:#fff !important; }
.st-key-hero .lead { color:rgba(255,255,255,.88) !important; font-size:18px !important; line-height:1.9 !important; max-width:530px; margin:24px 0 30px !important; }
.st-key-herobtns [data-testid="stHorizontalBlock"] { justify-content:flex-start !important; gap:14px !important; }
.st-key-herobtns button { min-height:60px !important; padding:0 32px !important; transition:transform .25s ease, box-shadow .25s ease !important; }
.st-key-herobtns button:hover { transform:translateY(-3px) scale(1.045) !important; box-shadow:0 12px 28px rgba(0,0,0,.25) !important; }
.st-key-hero_menu button, .st-key-hero_menu button[kind="primary"], .st-key-hero_menu button[data-testid="stBaseButton-primary"] { background:rgba(255,255,255,.10) !important; border:1px solid rgba(255,255,255,.75) !important; color:#fff !important; }
.st-key-hero_menu button p, .st-key-hero_menu button[kind="primary"] p { color:#fff !important; }
.hero-bottom-label { position:absolute; bottom:28px; left:max(28px,calc((100vw - 1332px)/2)); color:rgba(255,255,255,.84); font-size:11px; letter-spacing:2px; text-transform:uppercase; }
/* Smooth zoom hover for menu choices/cards */
.st-key-home_menu1, .st-key-home_menu2, [class*="st-key-card_menu"] { transition:transform .32s cubic-bezier(.2,.8,.2,1), box-shadow .32s ease !important; transform-origin:center; }
.st-key-home_menu1:hover, .st-key-home_menu2:hover, [class*="st-key-card_menu"]:hover { transform:translateY(-7px) scale(1.035) !important; box-shadow:0 18px 38px rgba(21,60,39,.18) !important; }
.st-key-home_menu1 button, .st-key-home_menu2 button, [class*="st-key-card_menu"] button { transition:transform .25s ease, box-shadow .25s ease !important; }
.st-key-home_menu1 button:hover, .st-key-home_menu2 button:hover, [class*="st-key-card_menu"] button:hover { transform:scale(1.055) !important; box-shadow:0 8px 20px rgba(21,60,39,.2) !important; }
@media (min-width:641px) {
 .st-key-mnav { display:none !important; }
}
@media (max-width:640px) {
 .block-container { padding:0 0 100px !important; }
 .st-key-topnav { position:absolute !important; padding:18px 22px !important; background:transparent !important; }
 .st-key-topnav [data-testid="stHorizontalBlock"] { flex-direction:row !important; }
 .st-key-topnav [data-testid="stColumn"]:first-child { flex:1 1 auto !important; }
 .st-key-topnav [data-testid="stColumn"]:last-child { display:none !important; }
 .brand-name { font-size:24px; }
 .brand-tag { font-size:8px; letter-spacing:2.2px; }
 .st-key-hero { min-height:92svh !important; padding:190px 24px 105px !important; background:#071b10 !important; }
 .st-key-hero::before { background-image:linear-gradient(90deg,rgba(3,18,10,.88),rgba(3,18,10,.70)),url('https://images.squarespace-cdn.com/content/v1/5a6bc416a9db092faf63baf0/1643673361389-OEXZO0ASH2L0VTEA868E/0C2A1010%2Bcopy.jpg?format=1500w') !important; background-position:58% center !important; }
 .st-key-hero [data-testid="stHorizontalBlock"] { display:block !important; }
 .st-key-hero [data-testid="stColumn"]:first-child { width:100% !important; max-width:100% !important; }
 .st-key-hero .eb { font-size:10px !important; letter-spacing:2.6px !important; margin-bottom:22px !important; }
 .st-key-hero .h1 { font-size:clamp(48px,13vw,66px) !important; line-height:1.03 !important; letter-spacing:-1.8px !important; }
 .st-key-hero .lead { font-size:15px !important; line-height:1.85 !important; margin:20px 0 26px !important; max-width:100% !important; }
 .st-key-hero .h1 { line-height:1.12 !important; margin-bottom:8px !important; }
 .st-key-hero .eb { line-height:1.6 !important; }
 .st-key-herobtns [data-testid="stHorizontalBlock"] { display:flex !important; flex-direction:row !important; flex-wrap:wrap !important; gap:10px !important; }
 .st-key-herobtns [data-testid="stColumn"] { width:auto !important; flex:1 1 auto !important; }
 .st-key-herobtns button { width:100% !important; min-height:52px !important; padding:0 16px !important; }
 .st-key-herobtns button p { font-size:14px !important; }
 .hero-bottom-label { left:24px; right:24px; bottom:24px; font-size:9px; letter-spacing:1.2px; }
 .st-key-mnav { display:flex !important; }
 .st-key-heroimg, .heroart { display:none !important; }
}

/* Penyesuaian visual daripada kod laman rujukan Halina */
.heroart { display:none; }
.pickup-highlight { background:#d6aa55; color:#20271f; border-radius:22px; padding:28px; line-height:1.8; }
.st-key-home_story, .st-key-home_pickup { width:100%; }
.st-key-home_story img { border-radius:22px; }
.st-key-home_menu1, .st-key-home_menu2 { background:#fff; border:1px solid #eee9d9; border-radius:22px; padding:16px; }
.st-key-home_menu1 img, .st-key-home_menu2 img { border-radius:16px; aspect-ratio:16/10; object-fit:cover; }
@media (max-width:640px) {
 .heroart { display:block; }
 .st-key-hero [data-testid="stHorizontalBlock"] { flex-direction:column-reverse !important; }
 .st-key-home_story [data-testid="stHorizontalBlock"], .st-key-home_pickup [data-testid="stHorizontalBlock"] { flex-direction:column !important; gap:20px !important; }
 .st-key-home_story [data-testid="stColumn"], .st-key-home_pickup [data-testid="stColumn"] { width:100% !important; flex:none !important; }
 .st-key-home_menu1, .st-key-home_menu2 { padding:14px; margin-bottom:12px; }
 .pickup-highlight { padding:24px 20px; border-radius:24px; }
}

/* FIX: pastikan header dan bahagian hero tidak terpotong di bahagian atas */
[data-testid="stAppViewContainer"] > .main,
[data-testid="stMain"] { padding-top:0 !important; margin-top:0 !important; }
.block-container { padding-top:0 !important; }
.st-key-topnav {
  top:0 !important; left:0 !important; right:0 !important;
  z-index:999 !important; transform:none !important;
  min-height:76px;
}
.st-key-topnav [data-testid="stVerticalBlock"] { overflow:visible !important; }
.st-key-hero {
  min-height:100svh !important;
  padding-top:clamp(170px, 19vh, 220px) !important;
  padding-bottom:100px !important;
  overflow:visible !important;
  background-position:center 48% !important;
}
.st-key-hero [data-testid="stMarkdownContainer"] { overflow:visible !important; }
@media (max-width:640px) {
  .st-key-topnav { min-height:76px !important; padding-top:18px !important; padding-bottom:12px !important; }
  .st-key-hero {
    min-height:100svh !important;
    padding:190px 24px 105px !important;
    background-position:58% center !important;
  }
  .st-key-hero .eb { margin-top:0 !important; }
  .st-key-hero .h1 { overflow:visible !important; padding-bottom:3px; }
}


/* FIX NAV: pastikan semua pautan header kelihatan pada desktop dan telefon */
.st-key-topnav { display:block !important; }
.st-key-topnav > div > [data-testid="stVerticalBlock"] > [data-testid="stHorizontalBlock"] {
  display:flex !important; flex-wrap:nowrap !important; align-items:center !important;
}
.st-key-topnav [data-testid="stColumn"] { min-width:0 !important; }
.st-key-navtabs { display:block !important; visibility:visible !important; opacity:1 !important; width:100% !important; }
.st-key-navtabs [data-testid="stHorizontalBlock"] {
  display:flex !important; flex-wrap:nowrap !important; overflow:visible !important;
  justify-content:flex-end !important; align-items:center !important; gap:clamp(2px, .8vw, 12px) !important;
}
.st-key-navtabs [data-testid="stColumn"] { flex:0 1 auto !important; width:auto !important; min-width:max-content !important; }
.st-key-navtabs [data-testid="stButton"], .st-key-navtabs [data-testid="stButton"] button { width:auto !important; }
.st-key-navtabs [data-testid="stButton"] button { padding-left:clamp(7px,1vw,14px) !important; padding-right:clamp(7px,1vw,14px) !important; }
@media (max-width:640px) {
  .st-key-topnav {
    position:absolute !important; top:0 !important; left:0 !important; right:0 !important;
    display:block !important; padding:12px 16px 10px !important;
    background:linear-gradient(180deg,rgba(3,18,10,.72),rgba(3,18,10,.18)) !important;
    min-height:0 !important;
  }
  .st-key-topnav > div > [data-testid="stVerticalBlock"] > [data-testid="stHorizontalBlock"] {
    display:flex !important; flex-wrap:wrap !important; gap:5px 8px !important;
    align-items:center !important;
  }
  .st-key-topnav [data-testid="stColumn"]:first-child {
    order:1 !important; flex:1 1 calc(55% - 8px) !important; width:auto !important;
  }
  .st-key-topnav [data-testid="stColumn"]:has(.st-key-navtabs) {
    display:block !important; visibility:visible !important; order:3 !important;
    flex:1 1 100% !important; width:100% !important; max-width:100% !important;
  }
  .st-key-topnav [data-testid="stColumn"]:last-child {
    display:flex !important; order:2 !important; flex:0 0 auto !important;
    width:auto !important; margin-left:auto !important;
  }
  .st-key-navtabs { width:100% !important; margin-top:2px !important; }
  .st-key-navtabs [data-testid="stHorizontalBlock"] {
    display:flex !important; flex-wrap:nowrap !important; overflow-x:auto !important;
    overflow-y:visible !important; justify-content:space-between !important;
    gap:4px !important; padding:2px 0 5px !important;
    scrollbar-width:none !important;
  }
  .st-key-navtabs [data-testid="stHorizontalBlock"]::-webkit-scrollbar { display:none !important; }
  .st-key-navtabs [data-testid="stColumn"] { flex:0 0 auto !important; min-width:max-content !important; }
  .st-key-navtabs button { min-height:38px !important; padding:0 10px !important; }
  .st-key-navtabs button p { font-size:13px !important; white-space:nowrap !important; }
  .st-key-topnav [data-testid="stColumn"]:last-child button {
    min-height:40px !important; padding:0 13px !important; border-radius:999px !important;
  }
  .st-key-topnav [data-testid="stColumn"]:last-child button p {
    font-size:12px !important; white-space:nowrap !important;
  }
  .st-key-hero { padding-top:210px !important; }
}
@media (min-width:641px) {
  .st-key-topnav [data-testid="stColumn"]:has(.st-key-navtabs) { display:block !important; }
}


/* =========================================================
   FINAL OVERRIDES — header + hero sejajar dengan laman rujukan
   Elakkan peraturan responsif lama bercanggah antara satu sama lain.
   ========================================================= */
.st-key-topnav {
  position:absolute !important; top:0 !important; left:0 !important; right:0 !important;
  z-index:1000 !important; width:100vw !important; max-width:100vw !important;
  box-sizing:border-box !important; margin:0 !important;
  padding:18px max(24px, calc((100vw - 1332px)/2)) !important;
  background:linear-gradient(180deg,rgba(2,16,9,.62),rgba(2,16,9,0)) !important;
  border:0 !important; overflow:visible !important;
}
.st-key-topnav [data-testid="stHorizontalBlock"] {
  display:flex !important; flex-wrap:nowrap !important; align-items:center !important;
  gap:clamp(8px,1.4vw,22px) !important; overflow:visible !important;
}
.st-key-topnav [data-testid="stColumn"] { min-width:0 !important; overflow:visible !important; }
.st-key-topnav [data-testid="stColumn"]:first-child { flex:0 0 25% !important; }
.st-key-topnav [data-testid="stColumn"]:has(.st-key-navtabs) { display:block !important; flex:1 1 auto !important; min-width:0 !important; }
.st-key-topnav [data-testid="stColumn"]:last-child { display:flex !important; flex:0 0 auto !important; }
.st-key-navtabs { display:block !important; visibility:visible !important; opacity:1 !important; width:100% !important; }
.st-key-navtabs [data-testid="stHorizontalBlock"] {
  display:flex !important; flex-wrap:nowrap !important; justify-content:flex-end !important;
  align-items:center !important; gap:clamp(2px,.7vw,12px) !important; overflow:visible !important;
}
.st-key-navtabs [data-testid="stColumn"] { flex:0 0 auto !important; width:auto !important; min-width:max-content !important; }
.st-key-navtabs button { white-space:nowrap !important; transition:transform .25s ease,background .25s ease,box-shadow .25s ease !important; }
.st-key-navtabs button:hover { transform:translateY(-2px) scale(1.06) !important; }
.st-key-hero {
  position:relative !important; isolation:isolate !important; z-index:0 !important;
  width:100vw !important; max-width:100vw !important;
  margin-left:calc(50% - 50vw) !important; margin-right:calc(50% - 50vw) !important;
  min-height:100svh !important; box-sizing:border-box !important;
  padding:190px max(24px,calc((100vw - 1332px)/2)) 110px !important;
  display:flex !important; justify-content:center !important; overflow:hidden !important;
  background:#071b10 !important;
}
.st-key-hero::before {
  content:"" !important; position:absolute !important; inset:0 !important; z-index:-1 !important;
  background-image:linear-gradient(90deg,rgba(3,18,10,.78) 0%,rgba(3,18,10,.55) 48%,rgba(3,18,10,.20) 100%),url('https://images.squarespace-cdn.com/content/v1/5a6bc416a9db092faf63baf0/1643673361389-OEXZO0ASH2L0VTEA868E/0C2A1010%2Bcopy.jpg?format=2000w') !important;
  background-position:center center !important; background-size:cover !important; background-repeat:no-repeat !important;
}
.st-key-hero > div { position:relative; z-index:1; }
.st-key-hero [data-testid="stHorizontalBlock"] { width:100% !important; max-width:1332px !important; margin:0 auto !important; }
.st-key-hero [data-testid="stColumn"]:first-child { flex:0 0 min(680px,58%) !important; width:min(680px,58%) !important; }
.st-key-hero [data-testid="stColumn"]:last-child { display:none !important; }
.st-key-hero .eb { color:#dfb653 !important; }
.st-key-hero .h1 { color:#fff !important; line-height:1.06 !important; text-shadow:0 3px 24px rgba(0,0,0,.42) !important; }
.st-key-hero .lead { color:#fff !important; text-shadow:0 2px 12px rgba(0,0,0,.9) !important; }
.hero-bottom-label { z-index:2 !important; }
@media (max-width:640px) {
  .block-container { padding:0 0 100px !important; }
  .st-key-topnav {
    position:absolute !important; top:0 !important; left:0 !important; right:0 !important;
    padding:12px 16px 8px !important; min-height:0 !important;
    background:linear-gradient(180deg,rgba(2,16,9,.78),rgba(2,16,9,.22)) !important;
  }
  .st-key-topnav > div > [data-testid="stVerticalBlock"] > [data-testid="stHorizontalBlock"] {
    display:flex !important; flex-wrap:wrap !important; align-items:center !important;
    gap:3px 8px !important; overflow:visible !important;
  }
  .st-key-topnav [data-testid="stColumn"]:first-child {
    display:block !important; order:1 !important; flex:1 1 calc(58% - 8px) !important; width:auto !important;
  }
  .st-key-topnav [data-testid="stColumn"]:has(.st-key-navtabs) {
    display:block !important; order:3 !important; flex:1 1 100% !important; width:100% !important;
  }
  .st-key-topnav [data-testid="stColumn"]:last-child {
    display:flex !important; order:2 !important; flex:0 0 auto !important; width:auto !important; margin-left:auto !important;
  }
  .brand-name { font-size:23px !important; }
  .brand-tag { font-size:7px !important; letter-spacing:2px !important; }
  .st-key-navtabs { margin-top:2px !important; }
  .st-key-navtabs [data-testid="stHorizontalBlock"] {
    display:flex !important; flex-wrap:nowrap !important; overflow-x:auto !important;
    overflow-y:visible !important; justify-content:space-between !important;
    gap:2px !important; padding:2px 0 5px !important; scrollbar-width:none !important;
  }
  .st-key-navtabs [data-testid="stHorizontalBlock"]::-webkit-scrollbar { display:none !important; }
  .st-key-navtabs [data-testid="stColumn"] { display:block !important; flex:0 0 auto !important; min-width:max-content !important; }
  .st-key-navtabs button { min-height:36px !important; padding:0 8px !important; }
  .st-key-navtabs button p { font-size:12px !important; white-space:nowrap !important; }
  .st-key-topnav [data-testid="stColumn"]:last-child button { min-height:40px !important; padding:0 12px !important; }
  .st-key-topnav [data-testid="stColumn"]:last-child button p { font-size:11px !important; white-space:nowrap !important; }
  .st-key-hero {
    min-height:100svh !important; padding:190px 24px 105px !important;
    display:block !important; overflow:hidden !important;
  }
  .st-key-hero::before {
    background-image:linear-gradient(90deg,rgba(3,18,10,.80),rgba(3,18,10,.58)),url('https://images.squarespace-cdn.com/content/v1/5a6bc416a9db092faf63baf0/1643673361389-OEXZO0ASH2L0VTEA868E/0C2A1010%2Bcopy.jpg?format=1500w') !important;
    background-position:58% center !important;
  }
  .st-key-hero [data-testid="stHorizontalBlock"] { display:block !important; width:100% !important; }
  .st-key-hero [data-testid="stColumn"]:first-child { display:block !important; width:100% !important; max-width:100% !important; }
  .st-key-hero [data-testid="stColumn"]:last-child { display:none !important; }
  .st-key-hero .eb { font-size:10px !important; letter-spacing:2.2px !important; margin:0 0 18px !important; }
  .st-key-hero .h1 { font-size:clamp(44px,12vw,62px) !important; line-height:1.10 !important; letter-spacing:-1.5px !important; margin:0 0 10px !important; overflow:visible !important; }
  .st-key-hero .lead { font-size:15px !important; line-height:1.75 !important; margin:16px 0 24px !important; max-width:100% !important; }
  .st-key-herobtns [data-testid="stHorizontalBlock"] { display:flex !important; flex-direction:row !important; flex-wrap:wrap !important; gap:9px !important; }
  .st-key-herobtns [data-testid="stColumn"] { display:block !important; flex:1 1 calc(50% - 9px) !important; width:auto !important; }
  .st-key-herobtns button { width:100% !important; min-height:50px !important; padding:0 10px !important; }
  .st-key-herobtns button p { font-size:13px !important; white-space:nowrap !important; }
  .hero-bottom-label { left:24px !important; right:24px !important; bottom:20px !important; font-size:8px !important; letter-spacing:1px !important; }
}



/* FINAL MOBILE OVERRIDES: susun atur telefon stabil, tiada teks bertindih */
@media (max-width: 640px) {
  html, body, .stApp { overflow-x:hidden !important; }
  .block-container { width:100% !important; max-width:100% !important; padding:0 0 112px !important; }
  [data-testid="stMainBlockContainer"] { padding-left:0 !important; padding-right:0 !important; }
  .st-key-topnav {
    position:absolute !important; top:0 !important; left:0 !important; right:0 !important;
    width:100% !important; min-height:72px !important; padding:16px 20px !important;
    background:transparent !important; z-index:1000 !important;
  }
  .st-key-topnav [data-testid="stHorizontalBlock"] { display:flex !important; flex-direction:row !important; align-items:center !important; }
  .st-key-topnav [data-testid="stColumn"] { min-width:0 !important; }
  .st-key-topnav [data-testid="stColumn"]:nth-child(2),
  .st-key-topnav [data-testid="stColumn"]:last-child { display:none !important; }
  .brand-lockup { align-items:flex-start; }
  .brand-name { font-size:25px !important; line-height:1.05 !important; }
  .brand-tag { font-size:8px !important; letter-spacing:1.8px !important; white-space:normal !important; }

  /* Hero: satu kolum, ruang header jelas, teks mengalir normal */
  .st-key-hero {
    display:block !important; width:100% !important; max-width:100% !important;
    min-height: min(780px, 100svh) !important; height:auto !important;
    margin:0 !important; padding:150px 24px 88px !important;
    box-sizing:border-box !important; overflow:hidden !important;
  }
  .st-key-hero::before { inset:0 !important; background-position:60% center !important; }
  .st-key-hero [data-testid="stHorizontalBlock"] {
    display:flex !important; flex-direction:column !important; flex-wrap:nowrap !important;
    width:100% !important; max-width:100% !important; margin:0 !important; gap:0 !important;
  }
  .st-key-hero [data-testid="stColumn"],
  .st-key-hero [data-testid="column"] {
    display:block !important; flex:0 0 100% !important; width:100% !important;
    max-width:100% !important; min-width:0 !important;
  }
  .st-key-hero [data-testid="stColumn"]:last-child { display:none !important; }
  .st-key-hero .eb { display:block !important; font-size:10px !important; letter-spacing:2px !important; line-height:1.6 !important; margin:0 0 18px !important; }
  .st-key-hero .eb:before { width:20px !important; margin-right:8px !important; }
  .st-key-hero .h1 {
    display:block !important; font-size:clamp(43px, 12vw, 58px) !important;
    line-height:1.08 !important; letter-spacing:-1.2px !important;
    margin:0 0 18px !important; padding:0 !important; overflow:visible !important;
    white-space:normal !important; overflow-wrap:normal !important;
  }
  .st-key-hero .lead {
    display:block !important; max-width:100% !important; font-size:15px !important;
    line-height:1.65 !important; margin:0 0 24px !important;
    white-space:normal !important; overflow-wrap:break-word !important;
  }
  .st-key-herobtns { width:100% !important; }
  .st-key-herobtns [data-testid="stHorizontalBlock"] { display:flex !important; flex-direction:column !important; gap:12px !important; }
  .st-key-herobtns [data-testid="stColumn"] { width:100% !important; flex:0 0 100% !important; }
  .st-key-herobtns [data-testid="stButton"], .st-key-herobtns button { width:100% !important; }
  .st-key-herobtns button { min-height:54px !important; padding:0 16px !important; }
  .st-key-herobtns button p { font-size:15px !important; line-height:1.3 !important; white-space:normal !important; }
  .hero-bottom-label { position:static !important; margin-top:32px !important; font-size:9px !important; line-height:1.5 !important; letter-spacing:1px !important; }

  /* Kandungan lain: satu kolum dan jarak konsisten */
  .st-key-home_story [data-testid="stHorizontalBlock"],
  .st-key-home_pickup [data-testid="stHorizontalBlock"],
  .st-key-cta_panel [data-testid="stHorizontalBlock"] {
    display:flex !important; flex-direction:column !important; gap:18px !important;
  }
  .st-key-home_story [data-testid="stColumn"],
  .st-key-home_pickup [data-testid="stColumn"] { width:100% !important; flex:0 0 100% !important; min-width:0 !important; }
  .st-key-home_menu1, .st-key-home_menu2, [class*="st-key-card_menu"] {
    display:block !important; width:100% !important; box-sizing:border-box !important;
    padding:16px !important; margin:0 0 16px !important; transform:none !important;
  }
  .st-key-home_menu1 img, .st-key-home_menu2 img, [class*="st-key-card_menu"] img {
    display:block !important; width:100% !important; height:auto !important;
    aspect-ratio:16/10 !important; object-fit:cover !important;
  }
  .st-key-home_menu1 .h3, .st-key-home_menu2 .h3, [class*="st-key-card_menu"] .mn-name {
    font-size:19px !important; line-height:1.3 !important; overflow-wrap:anywhere !important;
  }
  .st-key-cta_panel { padding:32px 22px !important; }
  .st-key-cta_panel .h2 { font-size:27px !important; line-height:1.2 !important; }
  .st-key-sitefooter { padding-left:20px !important; padding-right:20px !important; }

  /* Bottom navigation: empat pilihan sama lebar */
  .st-key-mnav {
    display:flex !important; position:fixed !important; left:0 !important; right:0 !important; bottom:0 !important;
    width:100% !important; z-index:2000 !important; box-sizing:border-box !important;
    padding:8px 6px calc(8px + env(safe-area-inset-bottom)) !important;
    background:#fff !important; border-top:1px solid #e8e3d6 !important;
    box-shadow:0 -5px 18px rgba(20,40,25,.08) !important;
  }
  .st-key-mnav [data-testid="stHorizontalBlock"] { display:flex !important; flex-direction:row !important; flex-wrap:nowrap !important; gap:2px !important; justify-content:space-around !important; }
  .st-key-mnav [data-testid="stColumn"] { display:flex !important; flex:1 1 25% !important; width:25% !important; min-width:0 !important; justify-content:center !important; }
  .st-key-mnav [data-testid="stVerticalBlock"] { align-items:center !important; }
  .st-key-mnav [data-testid="stButton"], .st-key-mnav button { width:100% !important; }
  .st-key-mnav button { min-width:0 !important; min-height:58px !important; padding:4px 2px !important; border-radius:14px !important; gap:2px !important; }
  .st-key-mnav button p { font-size:11px !important; line-height:1.2 !important; white-space:nowrap !important; }
  .st-key-mnav button::before { width:20px !important; height:20px !important; }

  /* Elak teks/komponen panjang pecah keluar skrin */
  .h1, .h2, .h3, .mut, .lead, .panel, .pickup-highlight, .card, .stat {
    max-width:100% !important; overflow-wrap:break-word !important; word-break:normal !important;
  }
  .grid3, .grid4 { grid-template-columns:1fr !important; gap:14px !important; }
  [data-testid="stForm"] { padding:20px 16px !important; }
}

</style>
""".replace("__PRICE__", f"{PRICE:.2f}"),
    unsafe_allow_html=True,
)


# =========================================================
# BAR ATAS
# =========================================================
def public_nav():
    with st.container(key="topnav"):
        c1, c2, c3 = st.columns([2.5, 5.0, 1.8], vertical_alignment="center")
        with c1:
            H(LOGO_HTML)
        with c2:
            with st.container(key="navtabs"):
                items = [("menu", "Menu"), ("about", "Tentang Kami"), ("location", "Lokasi")]
                if st.session_state.admin_ok:
                    items.append(("admin", "Admin"))
                for idx, (col, (k, label)) in enumerate(zip(st.columns(len(items)), items)):
                    col.button(label, key=f"nav_{k}_{idx}", type="primary" if st.session_state.page == k else "secondary", on_click=go, args=(k,))
        with c3:
            st.button("Tempah Sekarang", key="nav_book_now", type="primary", on_click=go, args=("menu",), use_container_width=True)
    with st.container(key="mnav"):
        mitems = [("home", "Utama"), ("menu", "Menu"), ("about", "Tentang"), ("location", "Lokasi")]
        if st.session_state.admin_ok:
            mitems.append(("admin", "Admin"))
        for col, (k, label) in zip(st.columns(len(mitems)), mitems):
            col.button(label, key=f"mnav_{k}", type="primary" if st.session_state.page == k else "secondary", on_click=go, args=(k,))


def admin_nav():
    with st.container(key="topnav"):
        c1, c2 = st.columns([5, 1.1], vertical_alignment="center")
        with c1:
            H('<span class="brw"><span class="mk">H</span><span class="logo"><span class="ad-d">Halina Nasi Lemak Daun Pisang · Panel Admin</span><span class="ad-m">Panel Admin<br><small>Halina Nasi Lemak</small></span></span></span>')
        if st.session_state.admin_ok:
            if c2.button("Log Keluar", key="adm_out", type="primary", width="stretch"):
                st.session_state.admin_ok = False
                st.session_state.page = "home"
                st.query_params.clear()
                st.rerun()


def footer():
    with st.container(key="sitefooter"):
        H(
            f"""<div class="ftr">
            <div><div class="h3" style="font-size:20px">{BRAND}</div>
            <div class="mut" style="font-size:14px">Teluk Bahang, Pulau Pinang · WhatsApp 019-419 8139</div></div>
            <a class="btn g" href="https://wa.me/{WHATSAPP_NUMBER}" target="_blank"><span class="wai">◉ </span>WhatsApp Kami</a></div>"""
        )


# =========================================================
# HALAMAN: UTAMA
# =========================================================
def page_home():
    # Hero utama: full-screen visual seperti website rujukan Halina.
    with st.container(key="hero"):
        left, right = st.columns([1.05, 1], gap="large", vertical_alignment="center")
        with left:
            H(f'<div class="eb">RASA TRADISI TELUK BAHANG</div><div class="h1">Nasi Lemak<br><span style="color:#dfb653">Daun Pisang.</span></div><p class="lead">Nasi lemak ringkas, sedap dan mengenyangkan. Disediakan dengan penuh kasih untuk anda nikmati bersama keluarga.</p>')
            with st.container(key="herobtns"):
                b1, b2 = st.columns(2)
                b1.button("🍃 Buat Tempahan", key="hero_order", type="primary", on_click=go, args=("menu",))
                b2.button("Lihat Menu", key="hero_menu", type="secondary", on_click=go, args=("menu",))
        with right:
            H(f'<div class="heroart" aria-label="Ilustrasi nasi lemak"><svg viewBox="0 0 342 339" role="img" xmlns="http://www.w3.org/2000/svg"><circle cx="75" cy="52" r="88" fill="#58a34f" opacity=".55"/><ellipse cx="215" cy="203" rx="142" ry="74" fill="#faf7ed"/><ellipse cx="216" cy="204" rx="91" ry="43" fill="#b92720"/><ellipse cx="211" cy="149" rx="49" ry="30" fill="#f2bd4d"/></svg><span class="pchip"><b>RM{PRICE:.2f}</b> / bungkus</span></div>')
            with st.container(key="heroimg"):
                st.image(FOOD_IMAGE, width="stretch")
        H('<div class="hero-bottom-label">HALINA NASI LEMAK · TELUK BAHANG · PULAU PINANG</div>')

    space(42)
    H(f'<div class="grid3 info"><div class="card"><span class="ic">{ICON_LEAF}</span><div><div class="h3">Bungkus Daun Pisang</div><span class="mut">Sentuhan tradisi</span></div></div><div class="card"><span class="ic">{ICON_COIN}</span><div><div class="h3">Harga Mesra</div><span class="mut">Hanya RM{PRICE:.2f} sebungkus</span></div></div><div class="card"><span class="ic">{ICON_PIN}</span><div><div class="h3">Preorder Mudah</div><span class="mut">Ambil sendiri esok pagi</span></div></div></div>')

    space(48)
    H(f'<div class="eb">MENU KAMI</div><div class="h2">Ringkas, Sedap & Menyelerakan</div><p class="mut" style="margin:8px 0 18px">Pilih nasi lemak kegemaran anda. Setiap bungkus hanya RM{PRICE:.2f}.</p>')
    cols = st.columns(2, gap="large")
    menu_images = [FOOD_IMAGE, FALLBACK_IMAGE]
    for i, (col, (name, desc)) in enumerate(zip(cols, MENU.items()), start=1):
        with col:
            with st.container(key=f"home_menu{i}"):
                st.image(menu_images[i-1], width="stretch")
                H(f'<div class="h3" style="font-size:20px;margin-top:8px">{escape(name)}</div><p class="mut">{escape(desc)}</p><b style="color:#153c27">RM{PRICE:.2f} / bungkus</b>')
                st.button("Pilih Menu", key=f"home_choose_{i}", type="primary", on_click=go, args=("menu",), width="stretch")

    space(48)
    with st.container(key="home_story"):
        a, b = st.columns(2, gap="large", vertical_alignment="center")
        with a:
            if ABOUT_IMAGE:
                st.image(ABOUT_IMAGE, width="stretch")
            else:
                H('<div class="ph">🍃 Halina Nasi Lemak Daun Pisang</div>')
        with b:
            H('<div class="eb">CERITA HALINA</div><div class="h2">Sarapan Tradisi, Dari Hati.</div><p class="mut" style="margin:14px 0">Halina Nasi Lemak Daun Pisang membawakan pilihan sarapan yang ringkas dan mesra untuk masyarakat sekitar Teluk Bahang.</p><p class="mut">Kami percaya makanan yang sedap tidak semestinya mahal. Sebab itu kami menyediakan pilihan nasi lemak pada harga RM2 sebungkus.</p><div class="panel pn15" style="margin-top:18px">Terima kasih kerana menyokong perniagaan kecil tempatan. 💚</div>')

    space(48)
    with st.container(key="home_pickup"):
        x, y = st.columns(2, gap="large", vertical_alignment="center")
        with x:
            H(f'<div class="eb">CARA PENGAMBILAN</div><div class="h2">Tempah Hari Ini,<br>Ambil Esok Pagi.</div><p class="mut" style="margin:12px 0">Buat preorder lebih awal supaya pesanan anda dapat disediakan untuk pengambilan pada keesokan hari.</p><div class="panel"><b>🕗 {PICKUP_TIME}</b><br>Waktu pengambilan<br><br><b>📍 Teluk Bahang</b><br>Pengambilan sendiri</div>')
        with y:
            H('<div class="pickup-highlight"><div class="h3" style="font-size:26px">Self Pickup</div><p>Pengambilan dibuat di rumah pemilik. Alamat penuh akan diberikan melalui WhatsApp selepas tempahan disahkan.</p><p style="margin-top:12px"><b>Perhatian:</b> Tempahan hari ini adalah untuk pengambilan esok, antara 8:00 pagi hingga 10:00 pagi.</p></div>')

    space(42)
    with st.container(key="cta_panel"):
        H('<div class="h2" style="color:#fff;font-size:36px">Nikmati Sarapan Anda Esok.</div><p style="color:#e8efe2;margin:12px 0 8px">Jangan lupa buat preorder hari ini. Hanya RM2 sebungkus!</p>')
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
                H(f'<div class="h3 mn-name" style="font-size:24px;margin-top:6px">{name}</div><p class="mut">{desc}</p><b style="color:#153c27">RM{PRICE:.2f} / bungkus</b>')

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
            H(f'<div class="panel tot" style="display:flex;justify-content:space-between;align-items:center"><b>Jumlah bayaran</b><b style="font-size:28px;color:#153c27">RM{total:.2f}</b></div>')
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
            <div class="panel pn15" style="margin-top:20px"><b>Terima kasih kerana menyokong perniagaan kecil tempatan.</b></div>"""
        )

    space(48)
    faqs = [
        ("Berapakah harga nasi lemak?", "Kedua-dua pilihan menu berharga RM2.00 sebungkus."),
        ("Bolehkah ambil pada hari yang sama?", "Tempahan untuk pengambilan keesokan hari. Sila preorder lebih awal."),
        ("Di mana lokasi pengambilan?", "Sekitar Pasar Teluk Bahang. Alamat penuh diberikan selepas pengesahan."),
        ("Pukul berapa boleh ambil?", f"Antara {PICKUP_TIME}."),
    ]
    cards = "".join(f'<div class="card" style="margin-bottom:12px;height:auto"><div class="h3" style="font-size:18px">{q}</div><span class="mut">{a}</span></div>' for q, a in faqs)
    acc = "".join(f'<details{" open" if i == 0 else ""}><summary>{q}</summary><div>{a}</div></details>' for i, (q, a) in enumerate(faqs))
    H(f'<div style="max-width:860px;margin:0 auto"><div class="h2" style="font-size:36px;margin-bottom:20px">Soalan lazim</div><div class="faq-d">{cards}</div><div class="faq-m">{acc}</div></div>')

    space(40)
    H(
        f"""<div class="mapb" style="background:#153c27;border-radius:28px;padding:40px;display:flex;justify-content:space-between;align-items:center;gap:24px;flex-wrap:wrap">
        <div><div class="h3" style="color:#fff;font-size:26px">{BRAND}</div>
        <p style="color:#e8efe2;margin:0">Berhampiran Pasar Teluk Bahang, Jalan Hassan Abbas, 11050 Teluk Bahang, Pulau Pinang.</p></div>
        <a class="btn" href="{MAPS_URL}" target="_blank">Lihat Peta →</a></div>"""
    )


# =========================================================
# HALAMAN: LOKASI
# =========================================================
def page_location():
    space(48)
    H(f'''<div class="eb">LOKASI KAMI</div><div class="h2">Singgah untuk ambil pesanan anda.</div><p class="mut" style="margin:12px 0 24px">Halina Nasi Lemak Daun Pisang · Berhampiran Pasar Teluk Bahang, Jalan Hassan Abbas, 11050 Teluk Bahang, Pulau Pinang, Malaysia.</p><div class="panel"><b>Waktu pengambilan</b><br>{PICKUP_TIME}<br><br><b>Kaedah</b><br>Self Pickup. Alamat penuh diberikan melalui WhatsApp selepas tempahan disahkan.</div>''')
    space(20)
    st.link_button("Buka lokasi dalam Google Maps →", MAPS_URL, type="primary", width="stretch")
    space(24)
    st.link_button("Hubungi melalui WhatsApp", f"https://wa.me/{WHATSAPP_NUMBER}", width="stretch")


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
        <div class="stat"><span><span class="ld">Jumlah tempahan</span><span class="lm">Tempahan</span></span><b>{len(df)}</b></div>
        <div class="stat"><span>Belum bayar</span><b>RM{unpaid:.2f}</b></div>
        <div class="stat"><span><span class="ld">Jualan (Paid + Delivered)</span><span class="lm">Jualan</span></span><b>RM{sales:.2f}</b></div>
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
                        f'<div class="cell ph2"><span>{escape(fmt_phone(o["phone"]))}</span><a class="hub" href="https://wa.me/{wa_number(o["phone"])}" target="_blank">Hubungi</a></div>',
                        unsafe_allow_html=True,
                    )
                    note = o.get("notes")
                    extra = f"<small>📝 {escape(str(note))}</small>" if pd.notna(note) and str(note).strip() else ""
                    c[2].markdown(f'<div class="cell">{escape(str(o["menu"]))}{extra}</div>', unsafe_allow_html=True)
                    c[3].markdown(f'<div class="cell qty">{int(o["quantity"])}</div>', unsafe_allow_html=True)
                    c[4].markdown(f'<div class="cell tt">RM{float(o["total"]):.2f}</div>', unsafe_allow_html=True)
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
            tc[3].markdown(f'<div class="cell tq"><b>{int(view["quantity"].sum())}</b></div>', unsafe_allow_html=True)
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
    {"home": page_home, "menu": page_menu, "about": page_about, "location": page_location}.get(page, page_home)()
    footer()
