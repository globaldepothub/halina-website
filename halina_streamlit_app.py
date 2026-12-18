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


FOOD_IMAGE = find_image("halina-nasi-lemak.jpg", "halina-nasi-lemak(1).jpg") or FALLBACK_IMAGE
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


LOGO_HTML = f'<span class="brw"><span class="mk">H</span><span class="logo">Halina Nasi Lemak <br class="mbr">Daun Pisang</span></span>'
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


/* =========================================================
   HALAMAN MENU — kemasan premium moden
   ========================================================= */
.menu-intro { text-align:center; max-width:760px; margin:0 auto 30px; }
.menu-intro .eb { color:#a27a31; font-size:12px; font-weight:800; letter-spacing:4px; }
.menu-title { font-family:'Playfair Display',serif; color:#153c27; font-size:clamp(34px,4vw,48px)!important; line-height:1.12!important; margin:10px 0 12px; }
.menu-subtitle { max-width:590px; margin:0 auto!important; color:#687064!important; font-size:15px!important; }
.menu-intro-rule { display:flex; align-items:center; justify-content:center; gap:13px; margin:22px auto 0; color:#9a895e; }
.menu-intro-rule span { width:42px; height:1px; background:#d9cba9; }
.menu-intro-rule small { font-size:9px; letter-spacing:2.5px; font-weight:800; }
.st-key-card_menu1, .st-key-card_menu2 { background:#fff!important; border:1px solid #eee8d9!important; border-radius:26px!important; overflow:hidden!important; padding:0!important; box-shadow:0 12px 34px rgba(31,48,31,.07)!important; transition:transform .25s ease,box-shadow .25s ease; }
.st-key-card_menu1:hover, .st-key-card_menu2:hover { transform:translateY(-5px); box-shadow:0 20px 42px rgba(31,48,31,.12)!important; }
.st-key-card_menu1 [data-testid="stImage"], .st-key-card_menu2 [data-testid="stImage"] { margin:0!important; }
.st-key-card_menu1 img, .st-key-card_menu2 img { display:block; width:100%; height:270px; object-fit:cover; border-radius:0!important; }
.menu-card-copy { padding:22px 25px 24px; }
.menu-card-kicker { display:flex; align-items:center; gap:7px; color:#a27a31; font-size:10px; font-weight:800; letter-spacing:2.2px; margin-bottom:10px; }
.menu-card-kicker span { color:#d5ad59; font-size:14px; }
.menu-card-copy .mn-name { font-family:'Playfair Display',serif; font-size:25px!important; line-height:1.2!important; color:#183e2a; margin:0 0 9px!important; }
.menu-desc { color:#6c7369!important; font-size:14px!important; line-height:1.65!important; min-height:47px; margin:0!important; }
.menu-card-bottom { display:flex; align-items:center; justify-content:space-between; border-top:1px solid #eee9dd; padding-top:17px; margin-top:18px; }
.menu-card-bottom small { display:block; color:#9b9c8d; font-size:9px; font-weight:800; letter-spacing:1.5px; margin-bottom:3px; }
.menu-card-bottom strong { display:block; color:#173d29; font-size:24px; font-weight:800; letter-spacing:-.5px; }
.menu-card-bottom strong i { color:#81877b; font-size:12px; font-style:normal; font-weight:500; letter-spacing:0; }
.menu-leaf { width:40px; height:40px; display:grid; place-items:center; background:#f2f4e9; border-radius:50%; font-size:18px; }
.booking-heading { text-align:center; max-width:650px; margin:0 auto 24px; }
.booking-heading .h2 { color:#153c27; font-family:'Playfair Display',serif; font-size:36px!important; line-height:1.15!important; margin:7px 0; }
.booking-heading .mut { color:#6c7369!important; font-size:14px!important; }
.st-key-card_menu1 [data-testid="stVerticalBlock"], .st-key-card_menu2 [data-testid="stVerticalBlock"] { gap:0!important; }
@media(max-width:640px) {
 .menu-intro { margin:0 auto 22px; }
 .menu-intro .eb { font-size:10px; letter-spacing:3px; }
 .menu-title { font-size:34px!important; }
 .menu-subtitle { font-size:13px!important; padding:0 5px; }
 .menu-intro-rule { margin-top:16px; }
 .st-key-card_menu1, .st-key-card_menu2 { border-radius:22px!important; margin-bottom:16px; }
 .st-key-card_menu1 img, .st-key-card_menu2 img { height:205px; }
 .menu-card-copy { padding:18px 19px 20px; }
 .menu-card-copy .mn-name { font-size:21px!important; }
 .menu-desc { min-height:0; font-size:13px!important; }
 .menu-card-bottom { padding-top:14px; margin-top:14px; }
 .menu-card-bottom strong { font-size:22px; }
 .menu-leaf { width:36px; height:36px; }
 .booking-heading { margin-bottom:18px; }
 .booking-heading .h2 { font-size:29px!important; }
}

/* Kekalkan kemasan telefon pada hero dan butang */
@media(max-width:640px) {
 .st-key-heroimg { display:block!important; }
 .st-key-heroimg img { display:block!important; width:100%!important; height:260px!important; object-fit:cover!important; border-radius:24px!important; }
 .heroart { display:none!important; }
 .st-key-hero [data-testid="stHorizontalBlock"] { flex-direction:column-reverse!important; gap:18px!important; }
 .st-key-hero [data-testid="stColumn"], .st-key-hero [data-testid="column"] { width:100%!important; flex:1 1 100%!important; }
 .st-key-hero .h1 { font-size:clamp(34px,9vw,43px)!important; line-height:1.08!important; }
 .st-key-hero .lead { font-size:15px!important; line-height:1.55!important; }
 .st-key-herobtns [data-testid="stHorizontalBlock"] { flex-direction:column!important; gap:10px!important; }
 .st-key-herobtns [data-testid="stColumn"], .st-key-herobtns [data-testid="column"] { width:100%!important; flex:1 1 100%!important; }
 .st-key-herobtns button, .st-key-cta_order button { min-height:52px!important; height:auto!important; padding:11px 16px!important; border-radius:16px!important; }
 .st-key-herobtns button p, .st-key-cta_order button p { font-size:15px!important; line-height:1.25!important; white-space:normal!important; font-weight:700!important; }
 .st-key-herobtns button[kind="primary"], .st-key-cta_order button { background:linear-gradient(135deg,#e9c56f,#c99a3e)!important; color:#183b28!important; border:1px solid #c99a3e!important; box-shadow:0 7px 18px rgba(171,126,43,.22),inset 0 1px 0 rgba(255,255,255,.55)!important; }
 .st-key-herobtns button[kind="secondary"] { background:linear-gradient(135deg,#fff,#f2f5eb)!important; color:#153c27!important; border:1px solid #dce4d5!important; box-shadow:0 5px 14px rgba(28,57,37,.08)!important; }
}



/* =========================================================
   HALINA AFTER DARK — premium charcoal / gold visual refresh
   Public storefront + menu. Admin functions remain unchanged.
   ========================================================= */
@import url('https://fonts.googleapis.com/css2?family=Oswald:wght@500;600;700&family=DM+Sans:wght@400;500;600;700;800&display=swap');

:root {
  --night:#090a0a; --night2:#111313; --panel:#171a19; --panel2:#202321;
  --gold:#f2c21a; --gold2:#d9a900; --cream:#f5f1e8; --muted:#b8b7ae;
}
.stApp {
  background:
    radial-gradient(ellipse at 78% 6%, rgba(181,139,14,.12), transparent 32%),
    radial-gradient(ellipse at 5% 42%, rgba(255,255,255,.035), transparent 28%),
    linear-gradient(180deg,#090a0a 0%,#101211 48%,#080909 100%) !important;
  color:var(--cream) !important;
}
[data-testid="stMain"], [data-testid="stAppViewContainer"], .main { background:transparent !important; }
.block-container { max-width:1180px !important; padding-top:0 !important; }
p, label, [data-testid="stMarkdownContainer"] { color:var(--muted); }
.logo { color:var(--cream) !important; letter-spacing:.2px; }
.h1,.h2,.h3,.menu-title,.mn-name { color:var(--cream) !important; }
.h1,.h2,.menu-title { text-shadow:0 5px 28px rgba(0,0,0,.4); }
.h1 { font-family:'Oswald','DM Sans',sans-serif !important; text-transform:uppercase; letter-spacing:-1px; font-weight:700 !important; }
.h2 { font-family:'Oswald','DM Sans',sans-serif !important; text-transform:uppercase; letter-spacing:.2px; }
.h3 { color:var(--cream) !important; }
.eb,.menu-intro .eb,.menu-card-kicker { color:var(--gold) !important; letter-spacing:3px !important; }
.lead,.mut,.menu-subtitle,.menu-desc { color:#c3c1b8 !important; }
.st-key-topnav,.st-key-sitefooter {
  background:rgba(8,9,9,.94) !important; border-color:rgba(242,194,26,.2) !important;
  backdrop-filter:blur(16px);
}
.st-key-topnav { box-shadow:0 12px 34px rgba(0,0,0,.24); }
.st-key-navtabs button { color:#d2d0c8 !important; }
.st-key-navtabs button:hover { background:rgba(242,194,26,.1) !important; color:var(--gold) !important; }
.st-key-navtabs button[kind="primary"],.st-key-navtabs button[data-testid="stBaseButton-primary"] {
  background:var(--gold) !important; color:#111 !important; box-shadow:0 5px 18px rgba(242,194,26,.18) !important;
}
.st-key-navtabs button[kind="primary"] p,.st-key-navtabs button[data-testid="stBaseButton-primary"] p { color:#111 !important; }
.pill { background:rgba(242,194,26,.13) !important; color:var(--gold) !important; border:1px solid rgba(242,194,26,.35); }
.pill.off { background:rgba(210,70,50,.14) !important; color:#ff9b88 !important; border-color:rgba(210,70,50,.35); }

.card,[class*="st-key-card"],.stat,.panel,
.st-key-home_menu1,.st-key-home_menu2,
.st-key-card_menu1,.st-key-card_menu2 {
  background:linear-gradient(145deg,#1b1e1d,#111313) !important;
  color:var(--cream) !important; border:1px solid rgba(255,255,255,.09) !important;
  box-shadow:0 18px 48px rgba(0,0,0,.28) !important;
}
.st-key-card_menu1,.st-key-card_menu2 { border-color:rgba(242,194,26,.16) !important; }
.menu-card-copy { background:linear-gradient(180deg,#191c1b,#111313) !important; }
.menu-card-copy .mn-name { color:#fff !important; }
.menu-card-bottom { border-color:rgba(255,255,255,.12) !important; }
.menu-card-bottom strong { color:var(--gold) !important; }
.menu-card-bottom strong i,.menu-card-bottom small { color:#aaa79d !important; }
.menu-leaf { background:rgba(242,194,26,.13) !important; }
.menu-intro-rule { color:var(--gold) !important; }
.menu-intro-rule span { background:rgba(242,194,26,.45) !important; }
.st-key-home_menu1 img,.st-key-home_menu2 img,.st-key-card_menu1 img,.st-key-card_menu2 img,
.st-key-heroimg img,.st-key-home_story img,.st-key-aboutimg img {
  border:1px solid rgba(242,194,26,.2) !important; filter:saturate(1.06) contrast(1.04);
}
.st-key-heroimg img { box-shadow:0 25px 70px rgba(0,0,0,.55); }
.st-key-hero { padding-top:24px; }
.st-key-hero .h1 { font-size:clamp(3.2rem,6vw,5.8rem) !important; line-height:.98 !important; }
.st-key-hero .lead { max-width:510px; font-size:17px; }
.st-key-hero_order button,.st-key-cta_order button,
.st-key-herobtns button[kind="primary"],.st-key-herobtns button[data-testid="stBaseButton-primary"],
[data-testid="stFormSubmitButton"] button,[data-testid="stLinkButton"] a {
  background:linear-gradient(135deg,#ffe36a 0%,#efc21c 48%,#c99500 100%) !important;
  color:#111 !important; border:1px solid #f6d44c !important;
  box-shadow:0 10px 28px rgba(222,171,0,.2),inset 0 1px 0 rgba(255,255,255,.55) !important;
}
.st-key-hero_order button p,.st-key-cta_order button p,
.st-key-herobtns button[kind="primary"] p,.st-key-herobtns button[data-testid="stBaseButton-primary"] p,
[data-testid="stFormSubmitButton"] button p { color:#111 !important; }
.st-key-hero_menu button,.st-key-herobtns button[kind="secondary"] {
  background:rgba(255,255,255,.035) !important; color:#f6f2e8 !important;
  border:1px solid rgba(242,194,26,.55) !important; box-shadow:none !important;
}
.st-key-hero_menu button p,.st-key-herobtns button[kind="secondary"] p { color:#f6f2e8 !important; }
.st-key-cta_panel {
  background:
    radial-gradient(circle at 90% 10%,rgba(242,194,26,.16),transparent 30%),
    linear-gradient(125deg,#25251c,#111312 70%) !important;
  border:1px solid rgba(242,194,26,.35); box-shadow:0 24px 60px rgba(0,0,0,.38);
}
.st-key-cta_panel .h2 { color:#fff !important; }
.st-key-cta_panel p { color:#c9c5b7 !important; }
.pickup-highlight {
  background:linear-gradient(135deg,#f4cc34,#d5a800) !important; color:#15140d !important;
  box-shadow:0 18px 40px rgba(213,168,0,.13);
}
.pickup-highlight p,.pickup-highlight .h3 { color:#15140d !important; }
.ph { background:linear-gradient(135deg,#252a25,#101311) !important; color:var(--gold) !important; border:1px solid rgba(242,194,26,.25); }
.st-key-sitefooter { margin-top:64px !important; }
.st-key-sitefooter .h3 { color:var(--cream) !important; }
.st-key-sitefooter .mut { color:#aaa79d !important; }
[data-testid="stForm"] {
  background:linear-gradient(145deg,#1b1e1d,#111313) !important;
  border:1px solid rgba(242,194,26,.17) !important;
  box-shadow:0 18px 50px rgba(0,0,0,.3) !important;
}
[data-testid="stTextInput"] input,[data-testid="stTextArea"] textarea,
[data-testid="stNumberInput"] input,[data-testid="stSelectbox"] [data-baseweb="select"] > div {
  background:#0d0f0e !important; color:#f5f1e8 !important;
  border-color:rgba(255,255,255,.17) !important;
}
[data-testid="stTextInput"] label,[data-testid="stTextArea"] label,
[data-testid="stNumberInput"] label,[data-testid="stSelectbox"] label { color:#e2dfd4 !important; }
details { background:#171a19 !important; border:1px solid rgba(255,255,255,.1) !important; color:#f5f1e8 !important; }
details summary { color:#f5f1e8 !important; }
details div { color:#bbb8ad !important; }
.st-key-mnav {
  background:rgba(9,10,10,.96) !important; border-top:1px solid rgba(242,194,26,.25) !important;
  backdrop-filter:blur(18px);
}
.st-key-mnav button { color:#b9b6ac !important; }
.st-key-mnav button[kind="primary"],.st-key-mnav button[data-testid="stBaseButton-primary"] {
  background:rgba(242,194,26,.13) !important; color:var(--gold) !important;
  border:1px solid rgba(242,194,26,.28) !important;
}
.st-key-mnav button p { color:inherit !important; }
.st-key-mnav button[kind="primary"] p,.st-key-mnav button[data-testid="stBaseButton-primary"] p { color:var(--gold) !important; }

/* Keep the admin workspace legible with the same dark premium palette. */
.st-key-card_orders,.st-key-card_profit,.st-key-card_settings,.st-key-card_login {
  background:linear-gradient(145deg,#1b1e1d,#111313) !important;
  border:1px solid rgba(242,194,26,.16) !important; color:#f5f1e8 !important;
}
[data-testid="stDataFrame"],[data-testid="stTable"] { filter:invert(.88) hue-rotate(180deg); }
@media (max-width:800px) {
  .block-container { padding-left:18px !important; padding-right:18px !important; }
  .st-key-hero { padding-top:10px; }
  .st-key-hero .h1 { font-size:clamp(2.8rem,13vw,4rem) !important; }
  .st-key-hero .lead { font-size:15px !important; color:#c2bfb5 !important; }
  .st-key-topnav { background:rgba(8,9,9,.97) !important; }
  .st-key-mnav { padding-bottom:calc(12px + env(safe-area-inset-bottom)) !important; }
  .st-key-mnav button { min-width:70px !important; min-height:58px !important; }
  .st-key-card_menu1 img,.st-key-card_menu2 img { height:205px !important; }
  .st-key-cta_panel { padding:36px 20px !important; }
  .st-key-heroimg img { height:260px !important; }
  .st-key-sitefooter { background:transparent !important; }
}


/* =========================================================
   HALINA NOIR — full luxury visual system
   Inspired by moody teal glass, warm brass and editorial food photography.
   ========================================================= */
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700;800&family=Playfair+Display:wght@600;700;800&family=Manrope:wght@400;500;600;700;800&display=swap');

:root{
  --noir:#071315; --deep:#0b1d20; --teal:#123238; --glass:rgba(17,43,47,.76);
  --gold:#d6ad68; --gold-hi:#f0d39b; --copper:#b97858;
  --ivory:#f5efe5; --muted:#b9c2bd; --line:rgba(222,190,139,.2);
}
html,body,.stApp,[data-testid="stAppViewContainer"],[data-testid="stMain"]{
  background:#071315 !important; color:var(--ivory) !important;
}
.stApp{
  background:
    radial-gradient(ellipse at 12% 4%,rgba(32,93,91,.36),transparent 34%),
    radial-gradient(ellipse at 92% 25%,rgba(164,111,69,.12),transparent 30%),
    radial-gradient(ellipse at 48% 72%,rgba(21,66,67,.2),transparent 38%),
    linear-gradient(155deg,#071315 0%,#0a1b1e 46%,#071113 100%) !important;
  background-attachment:fixed !important;
}
.stApp:before{
  content:"";position:fixed;inset:0;pointer-events:none;z-index:0;opacity:.14;
  background-image:repeating-linear-gradient(115deg,transparent 0 7px,rgba(255,255,255,.018) 8px,transparent 9px 17px);
}
[data-testid="stMain"]>div, .block-container{position:relative;z-index:1}
.block-container{max-width:1240px!important;padding:0 42px 30px!important}
html,body,.stApp,button,input,textarea,select,p,label{font-family:'Manrope','DM Sans',sans-serif!important}
p{color:var(--muted);line-height:1.78}
.logo{font-family:'Playfair Display',serif!important;color:var(--ivory)!important;font-size:22px!important;letter-spacing:.15px}
.h1,.h2,.h3,.menu-title,.mn-name{
  font-family:'Playfair Display',serif!important;color:var(--ivory)!important;
  letter-spacing:-.5px;text-shadow:0 5px 24px rgba(0,0,0,.25)
}
.h1{font-size:clamp(3.3rem,6.5vw,6rem)!important;line-height:.99!important;font-weight:700!important}
.h2{font-size:clamp(2rem,4vw,3.1rem)!important;line-height:1.08!important;font-weight:700!important}
.h3{font-size:21px!important;color:var(--ivory)!important}
.eb,.menu-card-kicker,.menu-intro-rule small{
  color:var(--gold-hi)!important;font-size:10px!important;letter-spacing:3.4px!important;
  font-weight:800!important;text-transform:uppercase
}
.lead{color:#d1d8d1!important;font-size:18px!important;line-height:1.85!important;max-width:540px}
.mut,.menu-subtitle,.menu-desc{color:#b8c5bf!important}
.sp{position:relative}
.st-key-topnav,.st-key-sitefooter{
  background:rgba(6,18,20,.82)!important;border-color:var(--line)!important;
  backdrop-filter:blur(22px) saturate(135%)!important;
}
.st-key-topnav{
  border-bottom:1px solid var(--line)!important;
  box-shadow:0 14px 42px rgba(0,0,0,.22)!important;
  padding-top:17px!important;padding-bottom:17px!important;margin-bottom:10px!important
}
.st-key-sitefooter{border-top:1px solid var(--line)!important;padding-top:36px!important;padding-bottom:36px!important;margin-top:72px!important}
.mk{background:linear-gradient(145deg,#e7c98e,#9d7443)!important;color:#142224!important;box-shadow:0 6px 22px rgba(214,173,104,.2)}
.st-key-navtabs button{
  border:1px solid transparent!important;color:#d1d9d3!important;border-radius:999px!important;
  background:transparent!important;transition:all .25s ease!important
}
.st-key-navtabs button p{color:inherit!important;font-size:13px!important;letter-spacing:.2px!important}
.st-key-navtabs button:hover{background:rgba(255,255,255,.06)!important;border-color:var(--line)!important;color:var(--gold-hi)!important}
.st-key-navtabs button[kind="primary"],.st-key-navtabs button[data-testid="stBaseButton-primary"]{
  background:linear-gradient(135deg,#d8b77e,#a77d4d)!important;border:1px solid #e5c995!important;
  box-shadow:0 7px 24px rgba(179,133,75,.2)!important;color:#101d1e!important
}
.st-key-navtabs button[kind="primary"] p,.st-key-navtabs button[data-testid="stBaseButton-primary"] p{color:#101d1e!important}
.pill{background:rgba(50,118,93,.2)!important;border:1px solid rgba(119,185,151,.35)!important;color:#b8e0c7!important;font-size:11px!important;letter-spacing:.6px}
.pill.off{background:rgba(164,73,59,.16)!important;border-color:rgba(214,119,98,.32)!important;color:#efb6a8!important}

/* Main hero becomes a cinematic feature panel */
.st-key-hero{
  position:relative!important;overflow:hidden!important;
  padding:clamp(28px,5vw,68px)!important;
  border:1px solid rgba(226,193,143,.18)!important;border-radius:34px!important;
  background:
    radial-gradient(ellipse at 80% 12%,rgba(43,105,100,.34),transparent 43%),
    linear-gradient(118deg,rgba(11,29,32,.97),rgba(14,42,45,.84) 58%,rgba(8,23,26,.96))!important;
  box-shadow:0 35px 90px rgba(0,0,0,.36),inset 0 1px 0 rgba(255,255,255,.055)!important;
}
.st-key-hero:after{
  content:"HALINA  ·  TELUK BAHANG";position:absolute;right:34px;bottom:24px;
  font-size:9px;letter-spacing:4px;color:rgba(240,211,155,.42);font-weight:800;pointer-events:none
}
.st-key-hero .h1 span{color:var(--gold-hi)!important}
.st-key-hero .eb{margin-bottom:22px!important}
.st-key-heroimg{position:relative!important}
.st-key-heroimg:before{
  content:"";position:absolute;inset:-10px;z-index:0;border-radius:30px;
  border:1px solid rgba(228,195,143,.34);transform:rotate(2deg)
}
.st-key-heroimg img{
  position:relative;z-index:1;border-radius:25px!important;aspect-ratio:4/4.35!important;
  object-fit:cover!important;border:1px solid rgba(255,255,255,.15)!important;
  box-shadow:0 28px 70px rgba(0,0,0,.52)!important;filter:saturate(1.12) contrast(1.06)
}
.heroart{display:none!important}
.pchip{background:rgba(9,27,29,.92)!important;color:#f3e8d6!important;border:1px solid var(--line)!important;backdrop-filter:blur(12px)}
.pchip b{color:var(--gold-hi)!important}

/* Premium buttons */
[data-testid="stButton"] button,[data-testid="stFormSubmitButton"] button,
[data-testid="stDownloadButton"] button,[data-testid="stLinkButton"] a{
  border-radius:999px!important;min-height:49px!important;font-weight:800!important;
  letter-spacing:.15px!important;transition:transform .22s ease,box-shadow .22s ease,filter .22s ease!important
}
[data-testid="stButton"] button:hover,[data-testid="stFormSubmitButton"] button:hover,
[data-testid="stLinkButton"] a:hover{transform:translateY(-2px);filter:brightness(1.06)}
[data-testid="stButton"] button[kind="primary"],[data-testid="stButton"] button[data-testid="stBaseButton-primary"],
[data-testid="stFormSubmitButton"] button,[data-testid="stLinkButton"] a{
  background:linear-gradient(135deg,#f1d49d 0%,#d2a968 52%,#a77b4b 100%)!important;
  color:#142123!important;border:1px solid rgba(255,226,174,.72)!important;
  box-shadow:0 10px 28px rgba(177,132,73,.22),inset 0 1px 0 rgba(255,255,255,.55)!important
}
[data-testid="stButton"] button[kind="primary"] p,[data-testid="stButton"] button[data-testid="stBaseButton-primary"] p,
[data-testid="stFormSubmitButton"] button p{color:#142123!important}
.st-key-hero_menu button,.st-key-herobtns button[kind="secondary"]{
  background:rgba(255,255,255,.045)!important;color:#f1e8d9!important;
  border:1px solid rgba(226,193,143,.48)!important;box-shadow:none!important
}
.st-key-hero_menu button p,.st-key-herobtns button[kind="secondary"] p{color:#f1e8d9!important}
.st-key-herobtns button{min-height:56px!important;padding:0 24px!important}
.st-key-herobtns button p{font-size:14px!important;white-space:normal!important}

/* Content cards — glass surface, gold hairline */
.card,[class*="st-key-card"],.stat,.panel,
.st-key-home_menu1,.st-key-home_menu2,.st-key-card_menu1,.st-key-card_menu2{
  background:linear-gradient(145deg,rgba(24,54,56,.88),rgba(10,28,30,.94))!important;
  color:var(--ivory)!important;border:1px solid rgba(225,193,144,.17)!important;
  box-shadow:0 20px 52px rgba(0,0,0,.24),inset 0 1px 0 rgba(255,255,255,.035)!important;
  border-radius:24px!important
}
.panel{color:#d1d9d2!important}
.grid3.info{gap:14px!important}
.grid3.info .card{padding:20px!important}
.ic,.num,.ph{background:linear-gradient(145deg,#d6ad68,#966b43)!important;color:#102123!important}
.grid3.info .h3{color:#f5efe5!important}
.stat span{color:#b9c6bf!important}.stat b{color:var(--gold-hi)!important}
.stat.hl{background:linear-gradient(145deg,#244e4b,#102b2e)!important}
.pickup-highlight,.st-key-cta_panel{
  background:radial-gradient(circle at 85% 12%,rgba(219,179,112,.18),transparent 32%),linear-gradient(135deg,#1c4547,#0b2225 78%)!important;
  border:1px solid rgba(222,190,139,.28)!important;border-radius:30px!important;
  box-shadow:0 24px 62px rgba(0,0,0,.32)!important
}
.pickup-highlight .h3,.st-key-cta_panel .h2{color:#fff3df!important}
.pickup-highlight p,.st-key-cta_panel p{color:#cbd5cd!important}
.st-key-cta_panel{padding:54px 42px!important}
.st-key-cta_panel .h2{font-size:clamp(28px,4vw,42px)!important}
.st-key-cta_panel:before,.st-key-cta_panel:after{background:rgba(215,176,112,.07)!important}
.st-key-home_story img,.st-key-aboutimg img{border-radius:26px!important;border:1px solid var(--line)!important;box-shadow:0 22px 55px rgba(0,0,0,.35)!important}
.st-key-home_pickup .panel{background:rgba(255,255,255,.045)!important;border:1px solid var(--line)!important}

/* Menu showcase */
.menu-intro{max-width:760px;margin:0 auto 28px;text-align:center;padding:28px 0 8px}
.menu-intro .h2{font-size:clamp(2.4rem,5vw,4rem)!important}
.menu-subtitle{max-width:620px;margin:14px auto 22px!important}
.menu-intro-rule{display:flex;align-items:center;justify-content:center;gap:14px;color:var(--gold-hi)}
.menu-intro-rule span{height:1px;width:56px;background:linear-gradient(90deg,transparent,var(--gold))}
.menu-intro-rule span:last-child{transform:rotate(180deg)}
.st-key-card_menu1,.st-key-card_menu2{overflow:hidden!important;padding:0!important}
.st-key-card_menu1 img,.st-key-card_menu2 img{width:100%!important;aspect-ratio:16/10!important;object-fit:cover!important;border-radius:0!important;filter:saturate(1.12) contrast(1.04)}
.menu-card-copy{padding:22px 24px 24px!important;background:linear-gradient(180deg,rgba(23,52,54,.98),rgba(9,27,29,.98))!important}
.menu-card-kicker{display:flex;justify-content:space-between;margin-bottom:12px;color:var(--gold-hi)!important}
.menu-card-kicker span{color:var(--gold)!important}
.menu-card-copy .mn-name{font-size:25px!important;line-height:1.15!important}
.menu-card-copy .menu-desc{font-size:13px!important;line-height:1.7!important}
.menu-card-bottom{border-top:1px solid var(--line)!important;padding-top:17px!important;margin-top:18px!important}
.menu-card-bottom small{color:#aab8b0!important;letter-spacing:1.8px!important;font-size:9px!important}
.menu-card-bottom strong{display:block;color:var(--gold-hi)!important;font-family:'Playfair Display',serif!important;font-size:28px!important}
.menu-card-bottom strong i{font:500 12px 'Manrope',sans-serif!important;color:#b7c2bb!important}
.menu-leaf{background:rgba(213,173,104,.12)!important;border:1px solid rgba(213,173,104,.2)!important}
.booking-heading{margin:12px 0 24px!important}
.booking-heading .h2{font-size:clamp(2rem,4vw,3rem)!important}
.st-key-card_menu1:hover,.st-key-card_menu2:hover{transform:translateY(-4px);transition:transform .25s ease}

/* Booking form, inputs, accordions */
[data-testid="stForm"]{
  background:linear-gradient(145deg,rgba(24,54,56,.94),rgba(9,27,29,.98))!important;
  border:1px solid rgba(225,193,144,.2)!important;border-radius:26px!important;
  padding:30px!important;box-shadow:0 22px 55px rgba(0,0,0,.28)!important
}
[data-testid="stTextInput"] input,[data-testid="stTextArea"] textarea,
[data-testid="stNumberInput"] input,[data-testid="stSelectbox"] [data-baseweb="select"]>div,
[data-baseweb="input"],[data-baseweb="base-input"],[data-baseweb="textarea"]{
  background:#081719!important;color:#f5efe5!important;border-color:rgba(220,190,145,.25)!important;border-radius:13px!important
}
[data-testid="stWidgetLabel"] p,[data-testid="stTextInput"] label,[data-testid="stSelectbox"] label,
[data-testid="stNumberInput"] label{color:#e9dfce!important}
input,textarea{color:#f5efe5!important}
[data-testid="stForm"] .panel{background:rgba(214,173,104,.09)!important;border:1px solid rgba(214,173,104,.2)!important}
details,.faq-m{background:rgba(18,46,49,.82)!important;border:1px solid var(--line)!important;color:#f5efe5!important}
details summary{color:#f5efe5!important}
details div{color:#b9c5be!important}
.st-key-mnav{background:rgba(5,17,19,.96)!important;border-top:1px solid rgba(220,190,145,.24)!important;backdrop-filter:blur(20px)!important}
.st-key-mnav button{color:#aab8b0!important}
.st-key-mnav button[kind="primary"],.st-key-mnav button[data-testid="stBaseButton-primary"]{
  background:rgba(214,173,104,.14)!important;border:1px solid rgba(214,173,104,.25)!important;color:var(--gold-hi)!important
}
.st-key-mnav button p{color:inherit!important}
.st-key-mnav button[kind="primary"] p,.st-key-mnav button[data-testid="stBaseButton-primary"] p{color:var(--gold-hi)!important}
.st-key-sitefooter .h3{color:var(--ivory)!important}
.st-key-sitefooter .mut{color:#9eada6!important}
.hub{background:linear-gradient(135deg,#e8c88f,#b1804c)!important;color:#142123!important}
.st-key-orderhead,.st-key-ordertotal{background:rgba(214,173,104,.1)!important}
[class*="st-key-orow"]{border-color:rgba(255,255,255,.1)!important}
.cell,.cname{color:#eee5d7!important}
.st-key-togglewrap label p{color:var(--gold-hi)!important}
[data-testid="stDataFrame"],[data-testid="stTable"]{border:1px solid var(--line)!important;border-radius:14px!important;overflow:hidden}

/* Responsive refinement */
@media(max-width:800px){
  .block-container{padding:0 17px 112px!important}
  .st-key-topnav{padding:13px 18px!important}
  .logo{font-size:17px!important}
  .mk{width:39px!important;height:39px!important}
  .st-key-hero{padding:26px 20px 30px!important;border-radius:26px!important;margin-top:8px!important}
  .st-key-hero [data-testid="stHorizontalBlock"]{flex-direction:column-reverse!important;gap:25px!important}
  .st-key-hero [data-testid="stColumn"]{width:100%!important;flex:none!important}
  .st-key-heroimg{display:block!important}
  .st-key-heroimg img{display:block!important;width:100%!important;height:270px!important;aspect-ratio:4/3!important;object-fit:cover!important;border-radius:22px!important}
  .st-key-hero .h1{font-size:clamp(2.9rem,13vw,4.1rem)!important;line-height:.98!important}
  .st-key-hero .lead{font-size:15px!important;line-height:1.7!important;margin:13px 0 20px!important}
  .st-key-hero .eb{font-size:9px!important;letter-spacing:2.4px!important}
  .st-key-hero:after{font-size:7px;right:18px;bottom:14px;letter-spacing:2px}
  .st-key-herobtns [data-testid="stHorizontalBlock"]{flex-direction:column!important;gap:10px!important}
  .st-key-herobtns [data-testid="stColumn"]{width:100%!important;flex:none!important}
  .st-key-herobtns button{width:100%!important;min-height:52px!important}
  .st-key-herobtns button p{font-size:13px!important;white-space:normal!important}
  .st-key-hero_menu button p{font-size:13px!important}
  .grid3.info{grid-template-columns:1fr!important;gap:9px!important}
  .grid3.info .card{padding:16px!important}
  .st-key-home_menu1,.st-key-home_menu2{margin-bottom:15px!important}
  .st-key-card_menu1,.st-key-card_menu2{margin-bottom:16px!important}
  .st-key-card_menu1 img,.st-key-card_menu2 img{height:190px!important}
  .menu-card-copy{padding:18px!important}
  .menu-card-copy .mn-name{font-size:21px!important}
  .st-key-cta_panel{padding:36px 20px!important;border-radius:25px!important}
  .st-key-cta_panel .h2{font-size:29px!important}
  [data-testid="stForm"]{padding:19px!important}
  .st-key-mnav{padding:9px 10px calc(12px + env(safe-area-inset-bottom))!important}
  .st-key-mnav button{min-width:68px!important;min-height:58px!important;padding:0 9px!important;border-radius:16px!important}
  .st-key-mnav button p{font-size:11px!important}
  .st-key-sitefooter{margin-top:42px!important;padding:20px 18px 12px!important}
  .ftr{flex-direction:column!important;text-align:center!important;gap:14px!important}
  .ftr .btn{width:100%!important}
  .st-key-home_story [data-testid="stHorizontalBlock"],
  .st-key-home_pickup [data-testid="stHorizontalBlock"]{flex-direction:column!important;gap:22px!important}
  .st-key-home_story [data-testid="stColumn"],
  .st-key-home_pickup [data-testid="stColumn"]{width:100%!important}
}
@media(min-width:801px){
  .st-key-hero{min-height:540px}
  .st-key-hero [data-testid="stHorizontalBlock"]{gap:48px!important}
  .st-key-heroimg img{max-height:500px}
}


/* =========================================================
   HALINA — MIDNIGHT EMERALD (chosen concept 01)
   Deep forest-black, emerald glow, champagne gold, editorial food hero.
   ========================================================= */
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700;800&family=Playfair+Display:wght@600;700;800&display=swap');

:root{
  --he-bg:#050b0a; --he-panel:#0b1714; --he-panel2:#10221d;
  --he-emerald:#174a36; --he-gold:#e5b95f; --he-gold2:#c58e35;
  --he-ivory:#f8f1e5; --he-muted:#c2c6bb; --he-line:rgba(229,185,95,.24);
}
html,body,.stApp,[data-testid="stAppViewContainer"],[data-testid="stMain"]{
  background:var(--he-bg)!important;color:var(--he-ivory)!important;
}
.stApp{
  background:
    radial-gradient(ellipse at 76% 9%,rgba(30,94,62,.28),transparent 31%),
    radial-gradient(ellipse at 8% 44%,rgba(19,72,49,.19),transparent 35%),
    radial-gradient(ellipse at 84% 78%,rgba(138,91,35,.09),transparent 29%),
    linear-gradient(145deg,#040908 0%,#091511 48%,#050a09 100%)!important;
  background-attachment:fixed!important;
}
.stApp:before{
  content:"";position:fixed;inset:0;z-index:0;pointer-events:none;opacity:.12;
  background-image:repeating-linear-gradient(132deg,transparent 0 8px,rgba(255,255,255,.025) 9px,transparent 10px 19px);
}
[data-testid="stMain"]>div,.block-container{position:relative;z-index:1}
.block-container{max-width:1280px!important;padding:0 38px 36px!important}
html,body,.stApp,button,input,textarea,select,p,label{font-family:'DM Sans',sans-serif!important}
p{color:var(--he-muted);line-height:1.78}
.logo{font-family:'Playfair Display',serif!important;color:var(--he-gold)!important;font-size:23px!important;font-weight:700!important;letter-spacing:.15px}
.brw{gap:12px!important}
.mk{
  display:inline-flex!important;align-items:center;justify-content:center;
  width:42px;height:42px;border-radius:50%!important;
  color:#11180f!important;background:linear-gradient(145deg,#f5d98e,#c38c38)!important;
  border:1px solid rgba(255,232,174,.8);font-family:'Playfair Display',serif!important;font-size:22px!important;
  box-shadow:0 0 24px rgba(229,185,95,.18)
}
.h1,.h2,.h3,.menu-title,.mn-name{
  font-family:'Playfair Display',serif!important;color:var(--he-ivory)!important;
  text-shadow:0 6px 28px rgba(0,0,0,.32);letter-spacing:-.6px
}
.h1{font-size:clamp(3.2rem,6.6vw,6rem)!important;line-height:.98!important;font-weight:800!important}
.h1 span{color:var(--he-gold)!important}
.h2{font-size:clamp(2rem,4vw,3.2rem)!important;line-height:1.08!important}
.h3{color:var(--he-ivory)!important}
.eb{color:var(--he-gold)!important;font-size:11px!important;letter-spacing:3.4px!important;font-weight:800!important}
.lead{color:#d6d9cf!important;font-size:17px!important;line-height:1.85!important;max-width:550px}
.mut,.menu-subtitle,.menu-desc{color:#b8c2b8!important}

/* Floating glass navigation */
.st-key-topnav,.st-key-sitefooter{
  background:rgba(4,12,9,.86)!important;border-color:var(--he-line)!important;
  backdrop-filter:blur(20px) saturate(135%)!important;
}
.st-key-topnav{
  border-bottom:1px solid rgba(229,185,95,.13)!important;
  box-shadow:0 12px 40px rgba(0,0,0,.25)!important;
  padding-top:15px!important;padding-bottom:15px!important;margin-bottom:10px!important
}
.st-key-sitefooter{
  border-top:1px solid var(--he-line)!important;padding-top:36px!important;padding-bottom:36px!important;margin-top:72px!important
}
.st-key-navtabs [data-testid="stHorizontalBlock"]{gap:8px!important}
.st-key-navtabs button{
  border-radius:999px!important;min-height:42px!important;padding:0 17px!important;
  background:transparent!important;border:1px solid transparent!important;color:#e5e3d9!important;
  box-shadow:none!important;transition:all .2s ease!important
}
.st-key-navtabs button p{color:inherit!important;font-size:13px!important;letter-spacing:.25px!important;font-weight:600!important}
.st-key-navtabs button:hover{background:rgba(229,185,95,.08)!important;border-color:var(--he-line)!important;color:var(--he-gold)!important}
.st-key-navtabs button[kind="primary"],.st-key-navtabs button[data-testid="stBaseButton-primary"]{
  background:linear-gradient(135deg,#f1d48d,#d6a74f 58%,#b57d2d)!important;
  border:1px solid #f4dca0!important;color:#12170f!important;
  box-shadow:0 7px 24px rgba(198,145,54,.22)!important
}
.st-key-navtabs button[kind="primary"] p,.st-key-navtabs button[data-testid="stBaseButton-primary"] p{color:#12170f!important}
.pill{background:rgba(41,112,68,.18)!important;border:1px solid rgba(104,179,120,.34)!important;color:#c1e0bd!important;font-size:11px!important;letter-spacing:.5px}
.pill.off{background:rgba(150,58,42,.17)!important;border-color:rgba(215,113,88,.35)!important;color:#f0b5a5!important}

/* Cinematic hero: copy on left, food image on right */
.st-key-hero{
  position:relative!important;overflow:hidden!important;
  padding:clamp(34px,5vw,72px)!important;
  border:1px solid rgba(229,185,95,.19)!important;border-radius:30px!important;
  background:
    radial-gradient(ellipse at 77% 18%,rgba(26,91,58,.32),transparent 42%),
    linear-gradient(112deg,rgba(5,17,12,.98),rgba(8,34,23,.91) 58%,rgba(5,15,11,.96))!important;
  box-shadow:0 32px 85px rgba(0,0,0,.42),inset 0 1px 0 rgba(255,255,255,.04)!important
}
.st-key-hero:after{
  content:"HALINA  ·  RASA TRADISI TELUK BAHANG";
  position:absolute;right:30px;bottom:21px;pointer-events:none;
  color:rgba(229,185,95,.45);font-size:8px;font-weight:800;letter-spacing:3.2px
}
.st-key-hero [data-testid="stHorizontalBlock"]{gap:clamp(24px,4vw,56px)!important}
.st-key-hero .h1{max-width:620px}
.st-key-hero .lead{margin:20px 0 27px!important}
.st-key-heroimg{position:relative!important}
.st-key-heroimg:before{
  content:"";position:absolute;inset:-10px;z-index:0;border:1px solid rgba(229,185,95,.42);
  border-radius:30px;transform:rotate(1.5deg)
}
.st-key-heroimg img{
  position:relative;z-index:1;width:100%!important;aspect-ratio: .96!important;object-fit:cover!important;
  border-radius:24px!important;border:1px solid rgba(255,255,255,.15)!important;
  box-shadow:0 28px 72px rgba(0,0,0,.55)!important;filter:saturate(1.12) contrast(1.04)
}
.heroart{display:none!important}
.pchip{background:rgba(5,20,13,.9)!important;color:#f5e8cf!important;border:1px solid var(--he-line)!important;backdrop-filter:blur(14px)}
.pchip b{color:var(--he-gold)!important}

/* Gold call-to-action */
[data-testid="stButton"] button,[data-testid="stFormSubmitButton"] button,
[data-testid="stDownloadButton"] button,[data-testid="stLinkButton"] a{
  border-radius:999px!important;min-height:49px!important;font-weight:800!important;
  letter-spacing:.15px!important;transition:transform .22s ease,box-shadow .22s ease,filter .22s ease!important
}
[data-testid="stButton"] button:hover,[data-testid="stFormSubmitButton"] button:hover,
[data-testid="stLinkButton"] a:hover{transform:translateY(-2px);filter:brightness(1.06)}
[data-testid="stButton"] button[kind="primary"],[data-testid="stButton"] button[data-testid="stBaseButton-primary"],
[data-testid="stFormSubmitButton"] button,[data-testid="stLinkButton"] a{
  background:linear-gradient(135deg,#f6dc9a 0%,#e0b65e 52%,#bd8736 100%)!important;
  color:#11170f!important;border:1px solid rgba(255,232,178,.8)!important;
  box-shadow:0 10px 28px rgba(195,143,54,.23),inset 0 1px 0 rgba(255,255,255,.55)!important
}
[data-testid="stButton"] button[kind="primary"] p,[data-testid="stButton"] button[data-testid="stBaseButton-primary"] p,
[data-testid="stFormSubmitButton"] button p{color:#11170f!important}
.st-key-herobtns button{min-height:54px!important;padding:0 24px!important}
.st-key-herobtns button p{font-size:14px!important;white-space:normal!important}
.st-key-hero_menu button,.st-key-herobtns button[kind="secondary"]{
  background:rgba(255,255,255,.035)!important;color:#f5eddf!important;
  border:1px solid rgba(229,185,95,.55)!important;box-shadow:none!important
}
.st-key-hero_menu button p,.st-key-herobtns button[kind="secondary"] p{color:#f5eddf!important}

/* Feature tiles and menu cards */
.card,[class*="st-key-card"],.stat,.panel,
.st-key-home_menu1,.st-key-home_menu2,.st-key-card_menu1,.st-key-card_menu2{
  background:linear-gradient(145deg,rgba(17,43,29,.95),rgba(7,20,14,.98))!important;
  color:var(--he-ivory)!important;border:1px solid rgba(229,185,95,.17)!important;
  box-shadow:0 20px 52px rgba(0,0,0,.3),inset 0 1px 0 rgba(255,255,255,.035)!important;
  border-radius:22px!important
}
.panel{color:#d3d8ce!important}
.grid3.info{gap:14px!important}
.grid3.info .card{padding:20px!important}
.ic,.num,.ph{background:linear-gradient(145deg,#f0d28b,#b47e36)!important;color:#102016!important}
.grid3.info .h3{color:#fff5e5!important}
.stat span{color:#b8c2b8!important}.stat b{color:var(--he-gold)!important}
.stat.hl{background:linear-gradient(145deg,#174b34,#0b2117)!important}
.stat.hl span{color:#e9ecdf!important}.stat.hl b{color:#f0cb7d!important}
.pickup-highlight,.st-key-cta_panel{
  background:radial-gradient(circle at 85% 12%,rgba(229,185,95,.17),transparent 32%),linear-gradient(135deg,#17442e,#091b12 78%)!important;
  border:1px solid rgba(229,185,95,.28)!important;border-radius:28px!important;
  box-shadow:0 24px 62px rgba(0,0,0,.34)!important
}
.pickup-highlight .h3,.st-key-cta_panel .h2{color:#fff3df!important}
.pickup-highlight p,.st-key-cta_panel p{color:#cbd4c6!important}
.st-key-cta_panel{padding:50px 40px!important}
.st-key-home_story img,.st-key-aboutimg img{border-radius:24px!important;border:1px solid var(--he-line)!important;box-shadow:0 22px 55px rgba(0,0,0,.38)!important}
.st-key-home_pickup .panel{background:rgba(255,255,255,.035)!important;border:1px solid var(--he-line)!important}

/* Menu cards inherit the same dark-green editorial identity */
.menu-intro{max-width:760px;margin:0 auto 28px;text-align:center;padding:26px 0 8px}
.menu-intro .h2{font-size:clamp(2.4rem,5vw,4rem)!important}
.menu-subtitle{max-width:620px;margin:14px auto 22px!important}
.menu-intro-rule{color:var(--he-gold)!important}
.menu-intro-rule span{background:linear-gradient(90deg,transparent,var(--he-gold))!important}
.st-key-home_menu1,.st-key-home_menu2,.st-key-card_menu1,.st-key-card_menu2{overflow:hidden!important;padding:0!important}
.st-key-home_menu1 img,.st-key-home_menu2 img,.st-key-card_menu1 img,.st-key-card_menu2 img{
  width:100%!important;aspect-ratio:16/10!important;object-fit:cover!important;border-radius:0!important;
  filter:saturate(1.12) contrast(1.04)
}
.menu-card-copy{padding:22px 24px 24px!important;background:linear-gradient(180deg,#10291c,#07150e)!important}
.menu-card-copy .mn-name{color:#fff5e5!important}
.menu-card-copy .menu-desc{color:#bac6b8!important}
.menu-card-bottom{border-top:1px solid var(--he-line)!important}
.menu-card-bottom strong{color:var(--he-gold)!important}
.menu-card-bottom small{color:#aebaaa!important}
.menu-leaf{background:rgba(229,185,95,.12)!important;border:1px solid rgba(229,185,95,.2)!important}

/* Booking and form surfaces */
[data-testid="stForm"]{
  background:linear-gradient(145deg,#10291d,#07150e)!important;
  border:1px solid rgba(229,185,95,.2)!important;border-radius:24px!important;
  padding:28px!important;box-shadow:0 22px 55px rgba(0,0,0,.32)!important
}
[data-testid="stTextInput"] input,[data-testid="stTextArea"] textarea,
[data-testid="stNumberInput"] input,[data-testid="stSelectbox"] [data-baseweb="select"]>div,
[data-baseweb="input"],[data-baseweb="base-input"],[data-baseweb="textarea"]{
  background:#07120d!important;color:#f8f1e5!important;border-color:rgba(229,185,95,.25)!important;border-radius:12px!important
}
[data-testid="stWidgetLabel"] p,[data-testid="stTextInput"] label,[data-testid="stSelectbox"] label,
[data-testid="stNumberInput"] label{color:#e8dfce!important}
input,textarea{color:#f8f1e5!important}
details,.faq-m{background:rgba(12,34,23,.9)!important;border:1px solid var(--he-line)!important;color:#f8f1e5!important}
details summary{color:#f8f1e5!important}
details div{color:#bdc8ba!important}
.st-key-mnav{background:rgba(4,12,8,.97)!important;border-top:1px solid rgba(229,185,95,.25)!important;backdrop-filter:blur(20px)!important}
.st-key-mnav button{color:#b9c4b7!important}
.st-key-mnav button[kind="primary"],.st-key-mnav button[data-testid="stBaseButton-primary"]{
  background:rgba(229,185,95,.14)!important;border:1px solid rgba(229,185,95,.3)!important;color:#f0d18d!important
}
.st-key-mnav button p{color:inherit!important}
.st-key-mnav button[kind="primary"] p,.st-key-mnav button[data-testid="stBaseButton-primary"] p{color:#f0d18d!important}
.st-key-sitefooter .h3{color:var(--he-ivory)!important}
.st-key-sitefooter .mut{color:#aeb9ac!important}
[data-testid="stDataFrame"],[data-testid="stTable"]{border:1px solid var(--he-line)!important;border-radius:14px!important;overflow:hidden}

/* Mobile: preserve the visual hierarchy and keep the food photo first */
@media(max-width:800px){
  .block-container{padding:0 16px 112px!important}
  .st-key-topnav{padding:12px 16px!important}
  .logo{font-size:17px!important}
  .mk{width:36px!important;height:36px!important;font-size:19px!important}
  .st-key-hero{padding:24px 18px 30px!important;border-radius:24px!important;margin-top:8px!important}
  .st-key-hero [data-testid="stHorizontalBlock"]{flex-direction:column-reverse!important;gap:23px!important}
  .st-key-hero [data-testid="stColumn"]{width:100%!important;flex:none!important}
  .st-key-heroimg{display:block!important}
  .st-key-heroimg img{display:block!important;width:100%!important;height:260px!important;aspect-ratio:4/3!important;object-fit:cover!important;border-radius:19px!important}
  .st-key-hero .h1{font-size:clamp(2.7rem,12vw,3.8rem)!important;line-height:.98!important}
  .st-key-hero .lead{font-size:14px!important;line-height:1.7!important;margin:13px 0 20px!important}
  .st-key-hero .eb{font-size:9px!important;letter-spacing:2.2px!important}
  .st-key-hero:after{font-size:6px;right:14px;bottom:12px;letter-spacing:1.8px}
  .st-key-herobtns [data-testid="stHorizontalBlock"]{flex-direction:column!important;gap:9px!important}
  .st-key-herobtns [data-testid="stColumn"]{width:100%!important;flex:none!important}
  .st-key-herobtns button{width:100%!important;min-height:50px!important}
  .st-key-herobtns button p{font-size:13px!important;white-space:normal!important}
  .grid3.info{grid-template-columns:1fr!important;gap:9px!important}
  .grid3.info .card{padding:15px!important}
  .st-key-home_menu1,.st-key-home_menu2,.st-key-card_menu1,.st-key-card_menu2{margin-bottom:14px!important}
  .st-key-home_menu1 img,.st-key-home_menu2 img,.st-key-card_menu1 img,.st-key-card_menu2 img{height:185px!important}
  .st-key-cta_panel{padding:34px 18px!important;border-radius:23px!important}
  [data-testid="stForm"]{padding:18px!important}
  .st-key-mnav{padding:9px 10px calc(12px + env(safe-area-inset-bottom))!important}
  .st-key-mnav button{min-width:68px!important;min-height:56px!important;padding:0 8px!important;border-radius:15px!important}
  .st-key-mnav button p{font-size:10px!important}
  .st-key-sitefooter{margin-top:42px!important;padding:20px 16px 12px!important}
  .ftr{flex-direction:column!important;text-align:center!important;gap:14px!important}
  .st-key-home_story [data-testid="stHorizontalBlock"],.st-key-home_pickup [data-testid="stHorizontalBlock"]{flex-direction:column!important;gap:20px!important}
  .st-key-home_story [data-testid="stColumn"],.st-key-home_pickup [data-testid="stColumn"]{width:100%!important}
}
@media(min-width:801px){
  .st-key-hero{min-height:560px}
  .st-key-heroimg img{max-height:500px}
}


/* =========================================================
   HALINA — pixel direction: supplied hero reference
   ========================================================= */
.stApp{
 background:
  radial-gradient(ellipse at 78% 36%,rgba(30,83,55,.24),transparent 39%),
  radial-gradient(ellipse at 42% 95%,rgba(14,53,39,.18),transparent 40%),
  linear-gradient(115deg,#020907 0%,#06130e 54%,#030907 100%)!important;
}
.block-container{max-width:1420px!important;padding:0 30px 34px!important}
.st-key-topnav{
 background:rgba(1,9,6,.78)!important;border:0!important;border-bottom:1px solid rgba(220,177,83,.08)!important;
 box-shadow:none!important;backdrop-filter:blur(18px)!important;padding:10px 4px!important;margin-bottom:0!important
}
.halina-brand{display:flex;align-items:center;gap:10px;white-space:nowrap}
.brand-mark{
 width:55px;height:55px;display:flex;align-items:center;justify-content:center;
 color:#e6bd67;font-size:43px;line-height:1;
 text-shadow:0 0 18px rgba(229,185,95,.24)
}
.brand-words{display:flex;flex-direction:column;line-height:.88}
.brand-words i{font-family:'Playfair Display',serif;font-size:37px;font-weight:700;color:#e8c778;font-style:italic;letter-spacing:-1.4px}
.brand-words small{font-family:'DM Sans',sans-serif;font-size:17px;color:#f5f0e6;letter-spacing:-.4px;margin-top:7px}
.st-key-navtabs [data-testid="stHorizontalBlock"]{gap:8px!important;justify-content:center!important}
.st-key-navtabs button{min-height:42px!important;padding:0 12px!important;background:transparent!important;border:0!important;border-radius:0!important;box-shadow:none!important}
.st-key-navtabs button p{font-size:14px!important;color:#f0eee6!important;font-weight:600!important}
.st-key-navtabs button[kind="primary"],.st-key-navtabs button[data-testid="stBaseButton-primary"]{
 background:transparent!important;border:0!important;box-shadow:none!important;position:relative!important
}
.st-key-navtabs button[kind="primary"]:after,.st-key-navtabs button[data-testid="stBaseButton-primary"]:after{
 content:"";position:absolute;bottom:3px;left:25%;width:50%;height:2px;background:#e6bd67;border-radius:3px
}
.st-key-navtabs button[kind="primary"] p,.st-key-navtabs button[data-testid="stBaseButton-primary"] p{color:#e6bd67!important}
.st-key-topnav_order button,[data-testid="stButton"] button[key="topnav_order"]{
 background:linear-gradient(135deg,#f6d98f,#e3b84f 55%,#c58b2d)!important;color:#171307!important;
 border:1px solid #f8df9c!important;border-radius:999px!important;min-height:48px!important;
 box-shadow:0 8px 26px rgba(213,166,65,.2),inset 0 1px 0 rgba(255,255,255,.6)!important
}
.st-key-topnav_order button p{color:#171307!important;font-size:13px!important;font-weight:800!important}
.st-key-hero{
 margin-top:0!important;padding:46px 12px 44px!important;min-height:570px!important;
 border:0!important;border-radius:0!important;box-shadow:none!important;overflow:hidden!important;
 background:
  radial-gradient(ellipse at 78% 45%,rgba(28,82,48,.18),transparent 43%),
  linear-gradient(100deg,rgba(1,10,7,.96) 0%,rgba(3,17,11,.88) 50%,rgba(2,10,7,.38) 100%)!important
}
.st-key-hero [data-testid="stHorizontalBlock"]{gap:18px!important}
.st-key-hero [data-testid="stColumn"]:first-child{flex:0 0 48%!important;width:48%!important}
.st-key-hero [data-testid="stColumn"]:last-child{flex:1 1 52%!important;width:52%!important}
.st-key-hero .eb{font-size:14px!important;letter-spacing:3.3px!important;color:#e5b95f!important;margin-bottom:22px!important}
.st-key-hero .h1{font-size:clamp(3.4rem,6.4vw,5.8rem)!important;line-height:1.02!important;letter-spacing:-2px!important;max-width:620px!important}
.st-key-hero .h1 span{color:#e5b95f!important}
.st-key-hero .lead{font-size:17px!important;line-height:1.45!important;color:#e4e5dc!important;max-width:490px!important;margin:20px 0 26px!important}
.st-key-heroimg{position:relative!important;margin-right:-24px!important}
.st-key-heroimg:before{display:none!important}
.st-key-heroimg img{
 width:100%!important;height:505px!important;max-height:unset!important;aspect-ratio:1/1!important;
 object-fit:cover!important;border:0!important;border-radius:0!important;
 filter:saturate(1.08) contrast(1.04)!important;
 -webkit-mask-image:linear-gradient(90deg,transparent 0%,#000 12%,#000 100%);
 mask-image:linear-gradient(90deg,transparent 0%,#000 12%,#000 100%);
 box-shadow:none!important
}
.st-key-hero .heroart{display:none!important}
.st-key-hero:after{display:none!important}
.st-key-herobtns [data-testid="stHorizontalBlock"]{gap:16px!important}
.st-key-herobtns button{min-height:55px!important;padding:0 22px!important}
.st-key-herobtns button p{font-size:14px!important;font-weight:800!important;white-space:nowrap!important}
.st-key-herobtns button[kind="primary"],.st-key-herobtns button[data-testid="stBaseButton-primary"]{
 background:linear-gradient(135deg,#f5d98d,#e2b44c 58%,#c88e31)!important;border:1px solid #f8df9c!important;
 color:#171307!important;box-shadow:0 8px 25px rgba(216,170,67,.2),inset 0 1px 0 rgba(255,255,255,.55)!important
}
.st-key-herobtns button[kind="primary"] p,.st-key-herobtns button[data-testid="stBaseButton-primary"] p{color:#171307!important}
.st-key-herobtns button[kind="secondary"]{background:rgba(4,12,8,.35)!important;border:1px solid rgba(220,177,83,.65)!important;box-shadow:none!important}
.st-key-herobtns button[kind="secondary"] p{color:#f4efe4!important}
.hero-trust{display:flex;align-items:center;gap:30px;margin-top:48px;color:#f1eee4}
.hero-trust>div{display:flex;align-items:center;gap:10px;font-size:13px;line-height:1.2}
.hero-trust b{display:flex;align-items:center;justify-content:center;width:42px;height:42px;border:1px solid #c99d48;border-radius:50%;color:#e5bd67;font-size:23px;font-weight:500}
.st-key-mnav{background:rgba(2,10,7,.97)!important;border-top:1px solid rgba(220,177,83,.2)!important}
@media(max-width:800px){
 .block-container{padding:0 16px 110px!important}
 .st-key-topnav{padding:10px 2px!important}
 .st-key-topnav [data-testid="stHorizontalBlock"]{align-items:center!important;gap:6px!important}
 .st-key-topnav [data-testid="stColumn"]:nth-child(1){flex:1.2!important;width:auto!important}
 .st-key-topnav [data-testid="stColumn"]:nth-child(2){display:none!important}
 .st-key-topnav [data-testid="stColumn"]:nth-child(3){flex:1!important;width:auto!important}
 .brand-mark{width:34px;height:38px;font-size:29px}
 .brand-words i{font-size:25px}
 .brand-words small{font-size:11px;margin-top:5px}
 .st-key-topnav_order button{min-height:41px!important;padding:0 12px!important}
 .st-key-topnav_order button p{font-size:11px!important}
 .st-key-hero{padding:18px 0 26px!important;min-height:unset!important}
 .st-key-hero [data-testid="stHorizontalBlock"]{flex-direction:column-reverse!important;gap:16px!important}
 .st-key-hero [data-testid="stColumn"]{width:100%!important;flex:1 1 100%!important}
 .st-key-heroimg{margin:0 -16px!important}
 .st-key-heroimg img{
  height:300px!important;aspect-ratio:1.15!important;object-fit:cover!important;
  -webkit-mask-image:linear-gradient(180deg,#000 0%,#000 78%,transparent 100%)!important;
  mask-image:linear-gradient(180deg,#000 0%,#000 78%,transparent 100%)!important
 }
 .st-key-hero .eb{font-size:10px!important;letter-spacing:2.2px!important;margin:2px 0 14px!important}
 .st-key-hero .h1{font-size:clamp(2.8rem,13vw,4rem)!important;line-height:.98!important;letter-spacing:-1.5px!important}
 .st-key-hero .lead{font-size:14px!important;line-height:1.55!important;margin:14px 0 19px!important}
 .st-key-herobtns [data-testid="stHorizontalBlock"]{flex-direction:row!important;gap:9px!important}
 .st-key-herobtns [data-testid="stColumn"]{width:50%!important;flex:1 1 50%!important}
 .st-key-herobtns button{width:100%!important;min-height:49px!important;padding:0 8px!important}
 .st-key-herobtns button p{font-size:11px!important}
 .hero-trust{gap:13px;margin-top:26px;justify-content:space-between}
 .hero-trust>div{gap:6px;font-size:10px}
 .hero-trust b{width:32px;height:32px;font-size:17px}
}
@media(min-width:801px) and (max-width:1100px){
 .st-key-hero .h1{font-size:4rem!important}
 .st-key-heroimg img{height:430px!important}
 .hero-trust{gap:18px}
}


/* FIX: render hero food image as a self-contained HTML image.
   Avoid Streamlit st.image wrapper sizing/mask issues in the previous build. */
.st-key-hero [data-testid="column"]:first-child{flex:0 0 47%!important;width:47%!important;min-width:0!important}
.st-key-hero [data-testid="column"]:last-child{flex:1 1 53%!important;width:53%!important;min-width:0!important}
.st-key-heroimg{display:block!important;width:100%!important;min-width:0!important;overflow:visible!important}
.st-key-heroimg .hero-food-image{
 display:block!important;visibility:visible!important;opacity:1!important;
 width:100%!important;height:530px!important;max-height:none!important;
 object-fit:cover!important;object-position:center!important;
 border:0!important;border-radius:0!important;box-shadow:none!important;
 -webkit-mask-image:none!important;mask-image:none!important;
 filter:saturate(1.1) contrast(1.04)!important
}
@media(max-width:800px){
 .st-key-hero [data-testid="column"]{width:100%!important;flex:1 1 100%!important;min-width:0!important}
 .st-key-heroimg .hero-food-image{height:300px!important;object-fit:cover!important;object-position:center 48%!important;
  -webkit-mask-image:linear-gradient(180deg,#000 0%,#000 82%,transparent 100%)!important;
  mask-image:linear-gradient(180deg,#000 0%,#000 82%,transparent 100%)!important}
}


/* FINAL RESPONSIVE FIX — hero image and mobile layout */
.st-key-heroimg { display:block!important; width:100%!important; min-width:0!important; }
.st-key-heroimg [data-testid="stImage"],
.st-key-heroimg [data-testid="stImageContainer"] { display:block!important; width:100%!important; }
.st-key-heroimg img {
  display:block!important; visibility:visible!important; opacity:1!important;
  width:100%!important; height:500px!important; object-fit:cover!important;
  object-position:center!important; border-radius:22px!important;
  -webkit-mask-image:none!important; mask-image:none!important;
}
@media (min-width:801px) {
  .st-key-hero [data-testid="stHorizontalBlock"] { display:flex!important; flex-direction:row!important; flex-wrap:nowrap!important; align-items:center!important; gap:36px!important; }
  .st-key-hero [data-testid="stColumn"] { min-width:0!important; }
  .st-key-hero [data-testid="stColumn"]:first-child { flex:1 1 48%!important; width:48%!important; }
  .st-key-hero [data-testid="stColumn"]:last-child { flex:1 1 52%!important; width:52%!important; }
}
@media (max-width:800px) {
  .block-container { padding-left:16px!important; padding-right:16px!important; padding-bottom:112px!important; }
  .st-key-hero [data-testid="stHorizontalBlock"] { display:flex!important; flex-direction:column!important; flex-wrap:nowrap!important; gap:18px!important; }
  .st-key-hero [data-testid="stColumn"] { width:100%!important; min-width:0!important; flex:1 1 100%!important; }
  .st-key-heroimg { margin:0!important; }
  .st-key-heroimg img { height:250px!important; max-height:250px!important; border-radius:20px!important; object-fit:cover!important; object-position:center 48%!important; }
  .st-key-hero .h1 { font-size:clamp(34px,9vw,43px)!important; line-height:1.08!important; letter-spacing:-.7px!important; overflow-wrap:anywhere!important; }
  .st-key-hero .lead { font-size:15px!important; line-height:1.55!important; margin:12px 0 18px!important; }
  .st-key-herobtns [data-testid="stHorizontalBlock"] { flex-direction:column!important; flex-wrap:nowrap!important; gap:10px!important; }
  .st-key-herobtns [data-testid="stColumn"] { width:100%!important; flex:1 1 100%!important; }
  .st-key-herobtns [data-testid="stButton"], .st-key-herobtns button { width:100%!important; min-width:0!important; }
  .st-key-herobtns button { min-height:50px!important; height:auto!important; padding:10px 14px!important; border-radius:15px!important; white-space:normal!important; }
  .st-key-herobtns button p { font-size:14px!important; line-height:1.25!important; white-space:normal!important; overflow-wrap:anywhere!important; margin:0!important; }
  .hero-trust { gap:10px!important; justify-content:space-between!important; flex-wrap:wrap!important; margin-top:22px!important; }
  .hero-trust>div { gap:6px!important; font-size:10px!important; }
  .hero-trust b { width:30px!important; height:30px!important; font-size:16px!important; flex:none!important; }
  .st-key-topnav_order button { padding:0 10px!important; }
  .st-key-topnav_order button p { font-size:11px!important; white-space:normal!important; line-height:1.2!important; }
}

/* FINAL OVERRIDE — kemas untuk telefon tanpa mengubah desktop */
@media (max-width:800px){
  .block-container{padding-left:18px!important;padding-right:18px!important;padding-bottom:120px!important;overflow-x:hidden!important}
  .st-key-hero{padding:18px 0 24px!important;min-height:0!important}
  .st-key-hero [data-testid="stHorizontalBlock"]{display:flex!important;flex-direction:column!important;flex-wrap:nowrap!important;align-items:stretch!important;gap:0!important}
  .st-key-hero [data-testid="stColumn"]{width:100%!important;min-width:0!important;max-width:100%!important;flex:0 0 100%!important}
  .st-key-hero .h1{font-size:clamp(36px,10vw,46px)!important;line-height:1.04!important;letter-spacing:-1.1px!important;overflow-wrap:normal!important;text-align:center!important}
  .st-key-hero .lead{font-size:14px!important;line-height:1.65!important;margin:12px auto 18px!important;max-width:100%!important;text-align:center!important}
  .st-key-hero .eb{text-align:center!important}
  .st-key-hero [data-testid="stColumn"]:has(.heroart),.st-key-hero .st-key-heroimg{display:none!important}
  .st-key-hero [data-testid="stColumn"]:first-child{width:100%!important;max-width:100%!important;flex:1 1 100%!important}
  .st-key-hero [data-testid="stHorizontalBlock"]:first-child{justify-content:center!important}
  .st-key-herobtns{width:100%!important}
  .st-key-herobtns [data-testid="stHorizontalBlock"]{display:flex!important;flex-direction:row!important;flex-wrap:nowrap!important;gap:9px!important}
  .st-key-herobtns [data-testid="stColumn"]{width:50%!important;min-width:0!important;flex:1 1 50%!important}
  .st-key-herobtns [data-testid="stButton"],.st-key-herobtns button{width:100%!important;min-width:0!important}
  .st-key-herobtns button{min-height:48px!important;height:48px!important;padding:0 5px!important;border-radius:14px!important;white-space:nowrap!important;box-shadow:0 5px 16px rgba(0,0,0,.22)!important}
  .st-key-herobtns button p{font-size:clamp(10px,2.8vw,12px)!important;line-height:1!important;white-space:nowrap!important;overflow:visible!important;word-break:normal!important;margin:0!important}
  .st-key-herobtns button[kind="primary"],.st-key-herobtns button[data-testid="stBaseButton-primary"]{background:linear-gradient(135deg,#f4d58b,#c99b42)!important;border:1px solid #f4d58b!important}
  .st-key-herobtns button[kind="primary"] p,.st-key-herobtns button[data-testid="stBaseButton-primary"] p{color:#171307!important;font-weight:800!important}
  .st-key-herobtns button[kind="secondary"]{background:rgba(7,22,15,.9)!important;border:1px solid #d6ad5a!important}
  .st-key-herobtns button[kind="secondary"] p{color:#f7edda!important;font-weight:750!important}
  .hero-trust{display:flex!important;gap:12px!important;justify-content:center!important;flex-wrap:nowrap!important;margin:20px auto 0!important;text-align:center!important}
  .hero-trust>div{gap:5px!important;font-size:9px!important;white-space:nowrap!important;justify-content:center!important;text-align:center!important}
  .hero-trust b{width:29px!important;height:29px!important;font-size:15px!important;flex:0 0 29px!important}
  .st-key-topnav_order button p{font-size:10px!important;white-space:nowrap!important}
  [data-testid="stBottom"]{z-index:20!important}
}


/* HALINA MOBILE CTA — centered, polished premium buttons */
@media (max-width:800px){
  .st-key-herobtns{
    width:min(100%,360px)!important;
    max-width:360px!important;
    margin:24px auto 0!important;
    padding:0!important;
  }
  .st-key-herobtns [data-testid="stHorizontalBlock"]{
    display:flex!important;
    flex-direction:column!important;
    align-items:center!important;
    justify-content:center!important;
    flex-wrap:nowrap!important;
    gap:13px!important;
    width:100%!important;
  }
  .st-key-herobtns [data-testid="stColumn"]{
    display:flex!important;
    flex:0 0 100%!important;
    width:100%!important;
    min-width:0!important;
    max-width:100%!important;
    justify-content:center!important;
  }
  .st-key-herobtns [data-testid="stVerticalBlock"]{
    width:100%!important;
    align-items:stretch!important;
  }
  .st-key-herobtns [data-testid="stButton"]{width:100%!important;margin:0!important}
  .st-key-herobtns button{
    display:flex!important;
    align-items:center!important;
    justify-content:center!important;
    width:100%!important;
    min-width:0!important;
    min-height:59px!important;
    height:59px!important;
    padding:0 20px!important;
    border-radius:18px!important;
    font-family:'Manrope','DM Sans',sans-serif!important;
    font-size:14px!important;
    font-weight:850!important;
    letter-spacing:.65px!important;
    line-height:1.2!important;
    white-space:normal!important;
    transition:transform .2s ease,box-shadow .2s ease!important;
  }
  .st-key-herobtns button p{
    margin:0!important;
    width:100%!important;
    text-align:center!important;
    font-size:14px!important;
    line-height:1.2!important;
    font-weight:850!important;
    letter-spacing:.65px!important;
    white-space:normal!important;
    overflow-wrap:normal!important;
  }
  .st-key-herobtns button[kind="primary"],
  .st-key-herobtns button[data-testid="stBaseButton-primary"]{
    color:#142017!important;
    background:linear-gradient(112deg,#f7dfaa 0%,#e5bd70 48%,#c28c43 100%)!important;
    border:1px solid rgba(255,235,194,.95)!important;
    box-shadow:0 12px 30px rgba(210,165,83,.27),inset 0 1px 0 rgba(255,255,255,.72)!important;
  }
  .st-key-herobtns button[kind="primary"] p,
  .st-key-herobtns button[data-testid="stBaseButton-primary"] p{color:#142017!important}
  .st-key-herobtns button[kind="secondary"],
  .st-key-herobtns button[data-testid="stBaseButton-secondary"]{
    color:#f8edda!important;
    background:linear-gradient(135deg,rgba(23,66,45,.92),rgba(8,28,19,.98))!important;
    border:1px solid rgba(225,185,105,.72)!important;
    box-shadow:0 9px 24px rgba(0,0,0,.22),inset 0 1px 0 rgba(255,255,255,.08)!important;
  }
  .st-key-herobtns button[kind="secondary"] p,
  .st-key-herobtns button[data-testid="stBaseButton-secondary"] p{color:#f8edda!important}
  .st-key-herobtns button:active{transform:scale(.985)!important}
}


/* FINAL PHONE POLISH — top booking button + centered home sections */
@media (max-width:800px){
  /* Top navigation booking button: give the label room to wrap neatly */
  .st-key-topnav [data-testid="stColumn"]:nth-child(3){
    flex:0 0 142px!important;width:142px!important;min-width:142px!important;
  }
  .st-key-topnav_order,[data-testid="stButton"]:has(button[key="topnav_order"]){width:100%!important;min-width:0!important}
  .st-key-topnav_order [data-testid="stButton"],
  .st-key-topnav_order button,[data-testid="stButton"] button[key="topnav_order"]{
    display:flex!important;align-items:center!important;justify-content:center!important;
    width:100%!important;min-width:0!important;min-height:52px!important;height:auto!important;
    padding:8px 10px!important;border-radius:16px!important;
    background:linear-gradient(125deg,#f6dfa8 0%,#dfb65f 55%,#bd873a 100%)!important;
    border:1px solid rgba(255,238,198,.9)!important;
    box-shadow:0 8px 22px rgba(210,165,83,.24),inset 0 1px 0 rgba(255,255,255,.65)!important;
    white-space:normal!important;overflow:visible!important;
  }
  .st-key-topnav_order button p,[data-testid="stButton"] button[key="topnav_order"] p{
    width:100%!important;margin:0!important;text-align:center!important;
    color:#171307!important;font-size:11px!important;font-weight:850!important;
    line-height:1.25!important;letter-spacing:.1px!important;
    white-space:normal!important;overflow-wrap:break-word!important;word-break:normal!important;
  }

  /* MENU KAMI heading and menu card copy */
  .st-key-home_menu_intro{text-align:center!important;width:100%!important}
  .st-key-home_menu_intro .eb,.st-key-home_menu_intro .h2,
  .st-key-home_menu_intro p{text-align:center!important;margin-left:auto!important;margin-right:auto!important}
  .st-key-home_menu1,.st-key-home_menu2{text-align:center!important}
  .st-key-home_menu1 .h3,.st-key-home_menu2 .h3,
  .st-key-home_menu1 p,.st-key-home_menu2 p,
  .st-key-home_menu1 b,.st-key-home_menu2 b{text-align:center!important}
  .st-key-home_menu1 [data-testid="stButton"],
  .st-key-home_menu2 [data-testid="stButton"]{max-width:240px!important;margin:10px auto 0!important}

  /* CERITA HALINA */
  .st-key-home_story [data-testid="stColumn"]{text-align:center!important}
  .st-key-home_story .eb,.st-key-home_story .h2,
  .st-key-home_story p,.st-key-home_story .panel{text-align:center!important}
  .st-key-home_story .panel{padding:16px 18px!important}

  /* CARA PENGAMBILAN and Self Pickup */
  .st-key-home_pickup [data-testid="stColumn"]{text-align:center!important}
  .st-key-home_pickup .eb,.st-key-home_pickup .h2,
  .st-key-home_pickup p,.st-key-home_pickup .panel,
  .st-key-home_pickup .pickup-highlight{text-align:center!important}
  .st-key-home_pickup .panel,.st-key-home_pickup .pickup-highlight{
    padding:18px!important;margin-left:auto!important;margin-right:auto!important;
  }
}


/* MOBILE CTA: keep both hero actions side by side */
@media (max-width:800px){
  .st-key-herobtns{width:100%!important;max-width:420px!important;margin:22px auto 0!important}
  .st-key-herobtns [data-testid="stHorizontalBlock"]{display:flex!important;flex-direction:row!important;flex-wrap:nowrap!important;align-items:stretch!important;justify-content:center!important;gap:10px!important;width:100%!important}
  .st-key-herobtns [data-testid="stColumn"]{display:flex!important;flex:1 1 0!important;width:50%!important;min-width:0!important;max-width:50%!important}
  .st-key-herobtns [data-testid="stVerticalBlock"]{width:100%!important}
  .st-key-herobtns [data-testid="stButton"]{width:100%!important;margin:0!important}
  .st-key-herobtns button{width:100%!important;min-width:0!important;height:auto!important;min-height:58px!important;padding:9px 7px!important;border-radius:15px!important;display:flex!important;align-items:center!important;justify-content:center!important}
  .st-key-herobtns button p{font-size:clamp(11px,3.2vw,13px)!important;line-height:1.2!important;letter-spacing:0!important;font-weight:800!important;text-align:center!important;white-space:normal!important;overflow-wrap:anywhere!important;margin:0!important}
}


/* FINAL MOBILE HERO BUTTON POLISH: tighter gap + matching premium style */
@media (max-width:800px){
  .st-key-herobtns{max-width:420px!important;margin:22px auto 0!important}
  .st-key-herobtns [data-testid="stHorizontalBlock"]{display:flex!important;flex-direction:row!important;flex-wrap:nowrap!important;gap:6px!important;justify-content:center!important;width:100%!important}
  .st-key-herobtns [data-testid="stColumn"],.st-key-herobtns [data-testid="column"]{display:flex!important;flex:1 1 0!important;width:50%!important;min-width:0!important;max-width:50%!important}
  .st-key-herobtns [data-testid="stVerticalBlock"],.st-key-herobtns [data-testid="stButton"]{width:100%!important}
  .st-key-herobtns button,.st-key-herobtns button[kind="primary"],.st-key-herobtns button[kind="secondary"],.st-key-herobtns button[data-testid="stBaseButton-primary"],.st-key-herobtns button[data-testid="stBaseButton-secondary"]{width:100%!important;min-width:0!important;min-height:58px!important;height:auto!important;padding:9px 6px!important;border-radius:15px!important;background:linear-gradient(135deg,#e9c56f,#c99a3e)!important;border:1px solid #c99a3e!important;color:#183b28!important;box-shadow:0 7px 18px rgba(171,126,43,.22),inset 0 1px 0 rgba(255,255,255,.55)!important}
  .st-key-herobtns button p,.st-key-herobtns button[kind="primary"] p,.st-key-herobtns button[kind="secondary"] p,.st-key-herobtns button[data-testid="stBaseButton-primary"] p,.st-key-herobtns button[data-testid="stBaseButton-secondary"] p{font-size:clamp(11px,3.1vw,13px)!important;line-height:1.2!important;letter-spacing:0!important;font-weight:800!important;text-align:center!important;white-space:normal!important;overflow-wrap:anywhere!important;color:#183b28!important;margin:0!important}
}


/* PHONE: remove the two hero buttons; refine the top booking button */
@media (max-width:800px){
  .st-key-herobtns{display:none!important}
  .st-key-topnav [data-testid="stColumn"]:nth-child(3){
    flex:0 0 112px!important;width:112px!important;min-width:112px!important;max-width:112px!important;
  }
  .st-key-topnav_order,.st-key-topnav_order [data-testid="stButton"],.st-key-topnav_order button{
    width:100%!important;min-width:0!important;max-width:112px!important;
  }
  .st-key-topnav_order button{
    min-height:40px!important;height:40px!important;padding:0 8px!important;border-radius:12px!important;
    background:linear-gradient(135deg,#f1d28d 0%,#d6aa55 100%)!important;
    border:1px solid #c99a48!important;
    box-shadow:0 4px 11px rgba(171,126,43,.18),inset 0 1px 0 rgba(255,255,255,.65)!important;
  }
  .st-key-topnav_order button p{
    margin:0!important;font-size:10px!important;line-height:1.1!important;font-weight:800!important;
    letter-spacing:.1px!important;color:#183b28!important;white-space:normal!important;text-align:center!important;
  }
}

/* CTA: butang Tempah Sekarang lebih kemas, kecil dan teks kekal sebaris */
.st-key-cta_panel [data-testid="stButton"]{
  display:flex!important;justify-content:center!important;width:100%!important;
}
.st-key-cta_order,
.st-key-cta_order [data-testid="stButton"]{
  width:auto!important;max-width:max-content!important;margin:8px auto 0!important;
}
.st-key-cta_order button{
  display:inline-flex!important;width:auto!important;min-width:0!important;
  min-height:44px!important;height:44px!important;padding:0 25px!important;
  border-radius:13px!important;
}
.st-key-cta_order button p{
  white-space:nowrap!important;overflow-wrap:normal!important;
  font-size:14px!important;line-height:1!important;font-weight:800!important;
  margin:0!important;
}
@media(max-width:800px){
  .st-key-cta_order,.st-key-cta_order [data-testid="stButton"]{
    width:auto!important;max-width:max-content!important;
  }
  .st-key-cta_order button{
    width:auto!important;min-width:0!important;max-width:max-content!important;
    min-height:42px!important;height:42px!important;padding:0 21px!important;
    border-radius:12px!important;
  }
  .st-key-cta_order button p{
    white-space:nowrap!important;font-size:13px!important;line-height:1!important;
  }
}



/* MOBILE FINAL OVERRIDE: compact, centered CTA with a single-line label */
@media screen and (max-width: 800px) {
  .st-key-cta_panel [data-testid="stButton"],
  .st-key-cta_order,
  .st-key-cta_order [data-testid="stButton"] {
    display: flex !important;
    flex: 0 0 auto !important;
    width: max-content !important;
    min-width: 0 !important;
    max-width: 100% !important;
    margin: 10px auto 0 !important;
    justify-content: center !important;
    align-items: center !important;
  }
  .st-key-cta_order button,
  .st-key-cta_panel [data-testid="stButton"] button {
    display: inline-flex !important;
    flex: 0 0 auto !important;
    align-items: center !important;
    justify-content: center !important;
    width: auto !important;
    min-width: max-content !important;
    max-width: calc(100vw - 64px) !important;
    height: 40px !important;
    min-height: 40px !important;
    padding: 0 17px !important;
    margin: 0 auto !important;
    border-radius: 11px !important;
    box-sizing: border-box !important;
  }
  .st-key-cta_order button p,
  .st-key-cta_panel [data-testid="stButton"] button p {
    display: block !important;
    width: auto !important;
    max-width: none !important;
    margin: 0 !important;
    padding: 0 !important;
    font-size: 12px !important;
    line-height: 1 !important;
    font-weight: 800 !important;
    letter-spacing: 0 !important;
    white-space: nowrap !important;
    word-break: keep-all !important;
    overflow-wrap: normal !important;
    text-align: center !important;
  }
}

/* FINAL FIX — HEADER TOP BOOKING BUTTON ONLY */
.st-key-topnav_order [data-testid="stButton"]{width:auto!important;max-width:100%!important;margin-left:auto!important}
.st-key-topnav_order button{
  width:auto!important;min-width:0!important;max-width:100%!important;
  min-height:43px!important;height:43px!important;padding:0 17px!important;
  border-radius:999px!important;white-space:nowrap!important;
}
.st-key-topnav_order button p{
  margin:0!important;font-size:12px!important;line-height:1!important;
  font-weight:800!important;white-space:nowrap!important;word-break:keep-all!important;
  overflow-wrap:normal!important;text-align:center!important;
}
@media(max-width:800px){
  .st-key-topnav{padding:8px 0!important}
  .st-key-topnav [data-testid="stHorizontalBlock"]{
    display:flex!important;flex-direction:row!important;flex-wrap:nowrap!important;
    align-items:center!important;gap:6px!important;
  }
  .st-key-topnav [data-testid="stColumn"]:nth-child(1){
    display:flex!important;flex:1 1 54%!important;width:54%!important;
    min-width:0!important;max-width:54%!important;
  }
  .st-key-topnav [data-testid="stColumn"]:nth-child(2){display:none!important}
  .st-key-topnav [data-testid="stColumn"]:nth-child(3){
    display:flex!important;flex:0 0 46%!important;width:46%!important;
    min-width:0!important;max-width:46%!important;justify-content:flex-end!important;
  }
  .halina-brand{gap:6px!important;min-width:0!important}
  .brand-mark{width:34px!important;height:38px!important;font-size:29px!important;flex:0 0 34px!important}
  .brand-words i{font-size:clamp(24px,7vw,30px)!important;letter-spacing:-1px!important}
  .brand-words small{font-size:12px!important;margin-top:5px!important}
  .st-key-topnav_order,.st-key-topnav_order [data-testid="stButton"]{
    display:flex!important;width:auto!important;max-width:100%!important;
    min-width:0!important;margin:0 0 0 auto!important;
  }
  .st-key-topnav_order button{
    display:inline-flex!important;align-items:center!important;justify-content:center!important;
    width:auto!important;min-width:0!important;max-width:100%!important;
    min-height:37px!important;height:37px!important;padding:0 11px!important;
    border-radius:999px!important;white-space:nowrap!important;
  }
  .st-key-topnav_order button p{
    font-size:clamp(10px,2.8vw,11px)!important;line-height:1!important;
    white-space:nowrap!important;word-break:keep-all!important;overflow-wrap:normal!important;
  }
}


/* HALINA MENU MOBILE FIX: center product image and price */
.st-key-card_menu1 [data-testid="stImage"],
.st-key-card_menu2 [data-testid="stImage"]{
  display:flex!important;width:100%!important;max-width:100%!important;
  justify-content:center!important;align-items:center!important;margin:0 auto!important;
}
.st-key-card_menu1 [data-testid="stImage"] > div,
.st-key-card_menu2 [data-testid="stImage"] > div{
  width:100%!important;max-width:100%!important;margin:0 auto!important;
}
.st-key-card_menu1 [data-testid="stImage"] img,
.st-key-card_menu2 [data-testid="stImage"] img{
  display:block!important;width:100%!important;max-width:100%!important;
  height:205px!important;object-fit:cover!important;object-position:center center!important;
  margin:0 auto!important;
}
.st-key-card_menu1 .menu-card-bottom,
.st-key-card_menu2 .menu-card-bottom{
  display:flex!important;justify-content:center!important;align-items:center!important;
  text-align:center!important;
}
.st-key-card_menu1 .menu-card-bottom > div,
.st-key-card_menu2 .menu-card-bottom > div{
  width:100%!important;text-align:center!important;margin:0 auto!important;
}
.st-key-card_menu1 .menu-card-bottom small,
.st-key-card_menu2 .menu-card-bottom small,
.st-key-card_menu1 .menu-card-bottom strong,
.st-key-card_menu2 .menu-card-bottom strong{
  text-align:center!important;margin-left:auto!important;margin-right:auto!important;
}
.st-key-card_menu1 .menu-card-bottom .menu-leaf,
.st-key-card_menu2 .menu-card-bottom .menu-leaf{display:none!important;}
@media(max-width:800px){
  .st-key-card_menu1 [data-testid="stImage"],
  .st-key-card_menu2 [data-testid="stImage"]{width:100%!important;}
  .st-key-card_menu1 [data-testid="stImage"] img,
  .st-key-card_menu2 [data-testid="stImage"] img{
    width:100%!important;max-width:100%!important;height:205px!important;
    object-fit:cover!important;object-position:center center!important;
  }
  .st-key-card_menu1 .menu-card-bottom,
  .st-key-card_menu2 .menu-card-bottom{justify-content:center!important;}
}

/* HALINA LAST-MILE FIX: top header button, price chip, pickup card */
.pchip{
  left:50%!important;right:auto!important;transform:translateX(-50%)!important;
  justify-content:center!important;text-align:center!important;
}
.st-key-home_pickup .pickup-highlight{
  margin-top:14px!important;
}
@media(max-width:800px){
  /* Reserve enough real width for the complete header label. */
  .st-key-topnav [data-testid="stHorizontalBlock"]{
    display:flex!important;flex-wrap:nowrap!important;align-items:center!important;gap:8px!important;
  }
  .st-key-topnav [data-testid="stColumn"]:nth-child(1){
    flex:1 1 auto!important;width:auto!important;min-width:0!important;max-width:none!important;
  }
  .st-key-topnav [data-testid="stColumn"]:nth-child(2){display:none!important}
  .st-key-topnav [data-testid="stColumn"]:nth-child(3){
    display:flex!important;flex:0 0 154px!important;width:154px!important;
    min-width:154px!important;max-width:154px!important;justify-content:flex-end!important;
  }
  .st-key-topnav_order,
  .st-key-topnav_order [data-testid="stButton"]{
    display:flex!important;width:154px!important;min-width:154px!important;
    max-width:154px!important;margin:0!important;
  }
  .st-key-topnav_order button{
    display:flex!important;align-items:center!important;justify-content:center!important;
    width:154px!important;min-width:154px!important;max-width:154px!important;
    height:40px!important;min-height:40px!important;padding:0 10px!important;
    box-sizing:border-box!important;white-space:nowrap!important;overflow:visible!important;
  }
  .st-key-topnav_order button p{
    display:block!important;width:auto!important;max-width:none!important;
    margin:0!important;padding:0!important;font-size:11px!important;
    line-height:1!important;font-weight:850!important;letter-spacing:0!important;
    white-space:nowrap!important;word-break:keep-all!important;
    overflow-wrap:normal!important;text-align:center!important;
  }
  .pchip{left:50%!important;transform:translateX(-50%)!important;}
  .st-key-home_pickup .pickup-highlight{margin-top:16px!important;}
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
        c1, c2, c3 = st.columns([2.8, 4.2, 1.8], vertical_alignment="center")
        with c1:
            H('<div class="halina-brand"><span class="brand-mark">✿</span><span class="brand-words"><i>Halina</i><small>Nasi Lemak</small></span></div>')
        with c2:
            with st.container(key="navtabs"):
                items = [("home", "Utama"), ("menu", "Menu"), ("about", "Tentang Kami"), ("about", "Lokasi")]
                if st.session_state.admin_ok:
                    items.append(("admin", "Admin"))
                nav_cols = st.columns(len(items))
                for idx, (col, (k, label)) in enumerate(zip(nav_cols, items)):
                    col.button(label, key=f"nav_{k}_{idx}", type="primary" if st.session_state.page == k and idx < 3 else "secondary", on_click=go, args=(k,))
        with c3:
            st.button("Tempah Sekarang", key="topnav_order", type="primary", on_click=go, args=("menu",), use_container_width=True)
    with st.container(key="mnav"):
        mitems = [("home", "Utama"), ("menu", "Menu"), ("about", "Tentang")]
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
    # Hero utama: kandungan diadaptasi daripada laman rujukan Halina.
    space(24)
    with st.container(key="hero"):
        left, right = st.columns([1.05, 1], gap="large", vertical_alignment="center")
        with left:
            H(f'<div class="eb">RASA TRADISI · KUALITI PREMIUM</div><div class="h1">Nasi Lemak<br><span style="color:#e5b95f">Daun Pisang.</span></div><p class="lead">Nasi lemak ringkas, sedap dan mengenyangkan. Disediakan dengan penuh kasih untuk anda nikmati bersama keluarga.</p>')
            with st.container(key="herobtns"):
                b1, b2 = st.columns(2)
                b1.button("🛒  Buat Tempahan", key="hero_order", type="primary", on_click=go, args=("menu",))
                b2.button("♜  Lihat Menu", key="hero_menu", type="secondary", on_click=go, args=("menu",))
            H('<div class="hero-trust"><div><b>✧</b><span>Resipi<br>Tradisi</span></div><div><b>❀</b><span>Bahan<br>Segar</span></div><div><b>✥</b><span>100% Halal</span></div></div>')
        with right:
            H(f'<div class="heroart" aria-label="Ilustrasi nasi lemak"><svg viewBox="0 0 342 339" role="img" xmlns="http://www.w3.org/2000/svg"><circle cx="75" cy="52" r="88" fill="#58a34f" opacity=".55"/><ellipse cx="215" cy="203" rx="142" ry="74" fill="#faf7ed"/><ellipse cx="216" cy="204" rx="91" ry="43" fill="#b92720"/><ellipse cx="211" cy="149" rx="49" ry="30" fill="#f2bd4d"/></svg><span class="pchip"><b>RM{PRICE:.2f}</b> / bungkus</span></div>')
            with st.container(key="heroimg"):
                st.image(FOOD_IMAGE, width="stretch")

    space(24)
    H(f'<div class="grid3 info"><div class="card"><span class="ic">{ICON_LEAF}</span><div><div class="h3">Bungkus Daun Pisang</div><span class="mut">Sentuhan tradisi</span></div></div><div class="card"><span class="ic">{ICON_COIN}</span><div><div class="h3">Harga Mesra</div><span class="mut">Hanya RM{PRICE:.2f} sebungkus</span></div></div><div class="card"><span class="ic">{ICON_PIN}</span><div><div class="h3">Preorder Mudah</div><span class="mut">Ambil sendiri esok pagi</span></div></div></div>')

    space(48)
    with st.container(key="home_menu_intro"):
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
    space(28)
    H(f'''<div class="menu-intro"><div class="eb">DARI DAPUR HALINA</div><div class="h2 menu-title">Menu Pilihan Kami</div><p class="mut menu-subtitle">Ringkas, menyelerakan dan dibungkus dengan sentuhan tradisi. Pilih sarapan kegemaran anda.</p><div class="menu-intro-rule"><span></span><small>NASI LEMAK · DAUN PISANG</small><span></span></div></div>''')
    cols = st.columns(2, gap="large")
    for i, (col, (name, desc)) in enumerate(zip(cols, MENU.items()), start=1):
        with col:
            with st.container(key=f"card_menu{i}"):
                st.image(FOOD_IMAGE, width="stretch")
                H(f'''<div class="menu-card-copy"><div class="menu-card-kicker">HALINA SIGNATURE <span>✦</span></div><div class="h3 mn-name">{name}</div><p class="mut menu-desc">{desc}</p><div class="menu-card-bottom"><div><small>HARGA BERMULA</small><strong>RM{PRICE:.2f}<i> / bungkus</i></strong></div><span class="menu-leaf">🍃</span></div></div>''')

    space(34)
    H('<div class="booking-heading"><div class="eb">MUDAH & CEPAT</div><div class="h2">Tempahan Online</div><p class="mut">Isi maklumat ringkas di bawah. Kami akan sahkan pesanan melalui WhatsApp.</p></div>')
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
    {"home": page_home, "menu": page_menu, "about": page_about}.get(page, page_home)()
    footer()
