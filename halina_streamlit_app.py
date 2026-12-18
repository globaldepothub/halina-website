import os
from datetime import datetime, timedelta
from urllib.parse import quote
from zoneinfo import ZoneInfo

import pandas as pd
import streamlit as st

# =========================================================
# HALINA NASI LEMAK DAUN PISANG - VERSI BARU (TAB + ADMIN)
# =========================================================

st.set_page_config(
    page_title="Halina Nasi Lemak Daun Pisang",
    page_icon="🍃",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# ---------- Tetapan asas (ubah di sini) ----------
WHATSAPP_NUMBER = "6019418139"  # kod negara + nombor, tanpa +
PRICE = 2.00
MAX_QUANTITY = 100
PICKUP_TIME = "8:00 pagi – 10:00 pagi"
LOCAL_IMAGE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "halina-nasi-lemak.jpg")
FALLBACK_IMAGE = "https://images.unsplash.com/photo-1519708227418-c8fd9a32b7a2?auto=format&fit=crop&w=1000&q=85"

MENU = {
    "Nasi Lemak Ikan Bilis Telur": "Nasi lemak bersama ikan bilis dan telur. Pilihan ringkas untuk sarapan pagi anda.",
    "Nasi Lemak Ikan": "Nasi lemak dengan pilihan ikan untuk melengkapkan sarapan anda.",
}

STATUSES = {
    "pending": "Pending",
    "paid": "Paid",
    "delivered": "Delivered",
    "cancelled": "Batal",
}
CLOSED_REASONS = [
    "Tempahan telah penuh buat masa ini.",
    "Kami bercuti buat sementara waktu.",
    "Tempahan ditutup atas sebab kecemasan.",
    "Kami mempunyai urusan keluarga.",
    "Tempahan ditutup buat sementara waktu.",
]
DAYS = ["Isnin", "Selasa", "Rabu", "Khamis", "Jumaat", "Sabtu", "Ahad"]
MONTHS = ["Januari", "Februari", "Mac", "April", "Mei", "Jun", "Julai", "Ogos", "September", "Oktober", "November", "Disember"]


def secret(name, default=None):
    try:
        return st.secrets[name]
    except Exception:
        return default


ADMIN_PIN = secret("ADMIN_PIN", "1234")


def fmt_date(d):
    return f"{DAYS[d.weekday()]}, {d.day} {MONTHS[d.month - 1]} {d.year}"


NOW = datetime.now(ZoneInfo("Asia/Kuala_Lumpur"))
TODAY = NOW.date()
PICKUP_DATE = TODAY + timedelta(days=1)
PICKUP_LABEL = fmt_date(PICKUP_DATE)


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

DEFAULT_SETTINGS = {
    "preorder_open": "true",
    "closed_reason": CLOSED_REASONS[0],
    "custom_message": "",
    "cost_per_pack": "0.00",
}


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
    data = db.table("orders").select("*").order("created_at", desc=True).execute().data
    return pd.DataFrame(data)


def set_status(order_id, status):
    db.table("orders").update({"status": status}).eq("id", order_id).execute()


def wa_number(phone):
    d = "".join(c for c in phone if c.isdigit())
    if d.startswith("0"):
        d = "60" + d[1:]
    return d


def show_food_image():
    st.image(LOCAL_IMAGE if os.path.exists(LOCAL_IMAGE) else FALLBACK_IMAGE, use_container_width=True)


# ---------- Session ----------
st.session_state.setdefault("admin_logged_in", False)
st.session_state.setdefault("last_order", None)
settings = load_settings()
is_open = settings["preorder_open"] == "true"

# ---------- CSS ----------
st.markdown(
    """
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;600;800&family=Playfair+Display:wght@700;800&display=swap');
html, body, [class*="css"] { font-family:'DM Sans',sans-serif; }
.stApp { background:#faf7ed; color:#20271f; }
.block-container { max-width:1160px; padding-top:4.5rem !important; padding-bottom:3rem; }
h1,h2,h3,h4 { font-family:'Playfair Display',serif !important; color:#153c27; }
footer, #MainMenu { visibility:hidden; }
.logo { font-family:'Playfair Display',serif; font-weight:800; font-size:26px; color:#153c27; }
.pill { display:inline-block; background:#e3f0d8; color:#1d4a2b; font-weight:700; font-size:13px; padding:8px 14px; border-radius:999px; }
.pill.off { background:#f6dcd3; color:#7a2410; }
.eb { font-size:12px; font-weight:800; letter-spacing:2.5px; color:#7a5a12; margin-bottom:6px; }
.mut { color:#566050; }
.hero-title { font-family:'Playfair Display',serif; font-size:clamp(2.4rem,5vw,3.8rem); line-height:1.05; color:#153c27; font-weight:800; margin:0 0 16px 0; }
.card { background:#fff; border-radius:20px; padding:22px; box-shadow:0 8px 28px rgba(21,60,39,.08); height:100%; }
.card h4 { margin:0 0 6px 0; font-size:20px; }
.num { width:40px; height:40px; border-radius:50%; background:#153c27; color:#fff; font-weight:800; display:flex; align-items:center; justify-content:center; margin-bottom:12px; }
.panel { background:#edf1df; border-radius:16px; padding:16px 20px; line-height:1.9; }
.dark { background:#153c27; color:#fff; border-radius:24px; padding:36px; text-align:center; }
.dark h2 { color:#fff !important; margin:0 0 8px 0; }
.dark p { color:#e8efe2; }
.stat { background:#fff; border-radius:20px; padding:18px 22px; box-shadow:0 8px 28px rgba(21,60,39,.08); }
.stat span { color:#566050; font-size:14px; }
.stat b { display:block; font-family:'Playfair Display',serif; font-size:30px; color:#153c27; }
.stat.hl { background:#153c27; } .stat.hl span { color:#e8efe2; } .stat.hl b { color:#d6aa55; }
.st { display:inline-block; font-weight:700; font-size:13px; padding:5px 12px; border-radius:999px; }
.st-pending { background:#fdebc8; color:#6b3f00; } .st-paid { background:#d9e8ff; color:#123a7a; }
.st-delivered { background:#dcefd4; color:#1d4a2b; } .st-cancelled { background:#e8e6df; color:#3d3d38; }
.stTabs [data-baseweb="tab-list"] { gap:8px !important; flex-wrap:wrap; border-bottom:0 !important; }
.stTabs button[data-baseweb="tab"] { border-radius:999px !important; padding:10px 20px !important; height:auto !important; min-height:44px; background:transparent; color:#28583a !important; }
.stTabs button[data-baseweb="tab"] p { font-size:15px; font-weight:600; margin:0; color:inherit !important; }
.stTabs button[data-baseweb="tab"]:hover { background:#e3f0d8 !important; }
.stTabs button[data-baseweb="tab"][aria-selected="true"] { background:#153c27 !important; color:#fff !important; }
.stTabs [data-baseweb="tab-highlight"], .stTabs [data-baseweb="tab-border"] { display:none !important; }
[data-testid="stImage"] img { border-radius:20px; }
.stButton > button, .stLinkButton > a, .stFormSubmitButton > button, .stDownloadButton > button { border-radius:999px !important; font-weight:800 !important; }
.stButton > button[kind="primary"], .stFormSubmitButton > button[kind="primary"], .stLinkButton > a[kind="primary"] { background:#153c27 !important; border-color:#153c27 !important; color:#fff !important; }
</style>
""",
    unsafe_allow_html=True,
)

# ---------- Header ----------
h1, h2 = st.columns([3, 2], vertical_alignment="center")
with h1:
    st.markdown('<span class="logo">🍃 Halina</span> <span class="mut">Nasi Lemak Daun Pisang</span>', unsafe_allow_html=True)
with h2:
    badge = '<span class="pill">● Tempahan Dibuka</span>' if is_open else '<span class="pill off">● Tempahan Ditutup</span>'
    st.markdown(f'<div style="text-align:right">{badge}</div>', unsafe_allow_html=True)

tab_names = ["Utama", "Menu & Tempah", "Tentang & Soalan Lazim"]
if st.session_state.admin_logged_in:
    tab_names.append("Admin")
tabs = st.tabs(tab_names)

# =========================================================
# TAB 1 - UTAMA
# =========================================================
with tabs[0]:
    st.write("")
    left, right = st.columns([1.1, 1], gap="large", vertical_alignment="center")
    with left:
        st.markdown(
            '<div class="eb">RASA TRADISI TELUK BAHANG</div>'
            '<div class="hero-title">Nasi Lemak Daun Pisang, dari hati.</div>'
            '<p class="mut" style="font-size:18px;max-width:480px">Ringkas, sedap dan mengenyangkan. '
            "Tempah hari ini, ambil esok pagi pada harga mesra RM2.00 sebungkus.</p>",
            unsafe_allow_html=True,
        )
        st.caption("Pergi ke tab **Menu & Tempah** untuk buat tempahan.")
    with right:
        show_food_image()

    st.write("")
    f1, f2, f3 = st.columns(3)
    for col, title, text in [
        (f1, "Bungkus Daun Pisang", "Sentuhan tradisi, wangi dan segar."),
        (f2, "Harga Mesra", "Hanya RM2.00 sebungkus."),
        (f3, "Ambil Sendiri", f"Esok, {PICKUP_TIME}, Teluk Bahang."),
    ]:
        col.markdown(f'<div class="card"><h4>{title}</h4><span class="mut">{text}</span></div>', unsafe_allow_html=True)

    st.write("")
    st.markdown('<div class="eb">CARA TEMPAH</div>', unsafe_allow_html=True)
    st.markdown("## Tiga langkah mudah")
    s1, s2, s3 = st.columns(3)
    for col, n, title, text in [
        (s1, 1, "Pilih menu", "Pilih nasi lemak dan bilangan bungkus."),
        (s2, 2, "Hantar ke WhatsApp", "Tempahan terus sampai ke pemilik untuk pengesahan."),
        (s3, 3, "Ambil esok pagi", f"Datang ambil antara {PICKUP_TIME}."),
    ]:
        col.markdown(f'<div class="card"><div class="num">{n}</div><h4>{title}</h4><span class="mut">{text}</span></div>', unsafe_allow_html=True)

    st.write("")
    st.markdown(
        '<div class="dark"><h2>Nikmati sarapan anda esok.</h2><p>Jangan lupa buat preorder hari ini. Hanya RM2 sebungkus!</p></div>',
        unsafe_allow_html=True,
    )

# =========================================================
# TAB 2 - MENU & TEMPAH
# =========================================================
with tabs[1]:
    st.write("")
    st.markdown('<div class="eb">MENU</div>', unsafe_allow_html=True)
    st.markdown("## Pilih kegemaran anda")
    st.markdown('<p class="mut">Setiap bungkus RM2.00.</p>', unsafe_allow_html=True)
    mc = st.columns(2, gap="large")
    for col, (name, desc) in zip(mc, MENU.items()):
        with col:
            show_food_image()
            st.markdown(f"### {name}")
            st.write(desc)
            st.markdown('<b style="color:#153c27">RM2.00 / bungkus</b>', unsafe_allow_html=True)

    st.write("")
    info, form_col = st.columns([0.8, 1.2], gap="large")
    with info:
        st.markdown('<div class="eb">TEMPAHAN ONLINE</div>', unsafe_allow_html=True)
        st.markdown("## Tempah nasi lemak anda")
        st.write("Pesanan anda disimpan dan dihantar terus ke WhatsApp pemilik untuk pengesahan.")
        st.markdown(
            f'<div class="panel">📅 Tarikh pickup: <b>{PICKUP_LABEL}</b><br>🕗 Waktu: <b>{PICKUP_TIME}</b><br>'
            "📍 Alamat penuh diberikan selepas pengesahan.</div>",
            unsafe_allow_html=True,
        )

    with form_col:
        st.markdown("### Borang Tempahan")
        if is_open:
            with st.form("booking_form"):
                c1, c2 = st.columns(2)
                customer = c1.text_input("Nama pelanggan *", placeholder="Nama anda")
                phone = c2.text_input("Nombor telefon *", placeholder="Contoh: 0123456789")
                c3, c4 = st.columns(2)
                selected_menu = c3.selectbox("Pilihan menu *", ["-- Pilih menu --"] + list(MENU.keys()))
                quantity = c4.number_input("Kuantiti *", min_value=1, max_value=MAX_QUANTITY, value=1, step=1)
                notes = st.text_area("Nota tambahan (pilihan)", placeholder="Jika ada permintaan tambahan...")
                total = quantity * PRICE
                st.markdown(
                    f'<div class="panel" style="display:flex;justify-content:space-between;align-items:center">'
                    f'<b>Jumlah bayaran</b><b style="font-size:26px;color:#153c27">RM{total:.2f}</b></div>',
                    unsafe_allow_html=True,
                )
                submitted = st.form_submit_button("Hantar Tempahan Melalui WhatsApp →", type="primary", use_container_width=True)

            if submitted:
                digits = "".join(ch for ch in phone if ch.isdigit())
                if not customer.strip() or not phone.strip() or selected_menu == "-- Pilih menu --":
                    st.error("Sila lengkapkan nama, nombor telefon dan pilihan menu.")
                elif not 8 <= len(digits) <= 15:
                    st.error("Sila masukkan nombor telefon yang sah.")
                else:
                    order_id = None
                    if db:
                        try:
                            saved = create_order(
                                {
                                    "customer_name": customer.strip(),
                                    "phone": phone.strip(),
                                    "menu": selected_menu,
                                    "quantity": int(quantity),
                                    "total": float(total),
                                    "pickup_date": PICKUP_DATE.isoformat(),
                                    "notes": notes.strip() or None,
                                    "status": "pending",
                                }
                            )
                            order_id = saved["id"]
                        except Exception:
                            st.warning("Tempahan belum dapat disimpan dalam sistem, tetapi anda masih boleh hantar melalui WhatsApp.")
                    ref = f"(No. tempahan: #{order_id})\n" if order_id else ""
                    message = (
                        "🍃 *TEMPAHAN HALINA NASI LEMAK DAUN PISANG*\n"
                        f"{ref}\n"
                        f"👤 Nama: {customer.strip()}\n"
                        f"📞 Telefon: {phone.strip()}\n\n"
                        f"🍚 Menu: {selected_menu}\n"
                        f"🔢 Kuantiti: {quantity} bungkus\n"
                        f"💰 Jumlah: RM{total:.2f}\n\n"
                        f"📅 Tarikh tempahan: {TODAY.strftime('%d-%m-%Y')}\n"
                        f"📅 Tarikh pickup: {PICKUP_DATE.strftime('%d-%m-%Y')}\n"
                        f"🕗 Waktu pickup: {PICKUP_TIME}\n"
                        "📍 Kaedah: Self Pickup\n\n"
                        f"📝 Nota: {notes.strip() or 'Tiada'}\n\n"
                        "Mohon pengesahan tempahan. Terima kasih!"
                    )
                    st.session_state.last_order = {"url": f"https://wa.me/{WHATSAPP_NUMBER}?text={quote(message)}", "id": order_id}

            if st.session_state.last_order:
                st.success("Tempahan anda sudah disediakan. Tekan butang di bawah untuk hantar ke WhatsApp.")
                st.link_button("Buka WhatsApp untuk Hantar Tempahan", st.session_state.last_order["url"], type="primary", use_container_width=True)
        else:
            st.warning("🌿 Tempahan ditutup sementara")
            st.write(f"{settings['closed_reason']} {settings['custom_message']}".strip())

# =========================================================
# TAB 3 - TENTANG & SOALAN LAZIM
# =========================================================
with tabs[2]:
    st.write("")
    a1, a2 = st.columns(2, gap="large", vertical_alignment="center")
    with a1:
        show_food_image()
    with a2:
        st.markdown('<div class="eb">CERITA HALINA</div>', unsafe_allow_html=True)
        st.markdown("## Sarapan tradisi, dari hati.")
        st.write("Halina Nasi Lemak Daun Pisang membawakan pilihan sarapan yang ringkas dan mesra untuk masyarakat sekitar Teluk Bahang.")
        st.write("Kami percaya makanan yang sedap tidak semestinya mahal. Sebab itu setiap bungkus hanya RM2.")
        st.markdown('<div class="panel"><b>Terima kasih kerana menyokong perniagaan kecil tempatan. 💚</b></div>', unsafe_allow_html=True)

    st.write("")
    st.markdown("## Soalan lazim")
    for q, a in [
        ("Berapakah harga nasi lemak?", "Kedua-dua pilihan menu berharga RM2.00 sebungkus."),
        ("Bolehkah ambil pada hari yang sama?", "Tempahan adalah untuk pengambilan keesokan hari. Sila preorder lebih awal."),
        ("Di manakah lokasi pengambilan?", "Pengambilan sendiri sekitar Pasar Teluk Bahang. Alamat penuh diberikan selepas pengesahan."),
        ("Pukul berapa boleh ambil?", f"Antara {PICKUP_TIME}."),
    ]:
        with st.expander(q):
            st.write(a)

    st.write("")
    l1, l2 = st.columns([2, 1], vertical_alignment="center")
    with l1:
        st.markdown("### Halina Nasi Lemak Daun Pisang")
        st.write("Berhampiran Pasar Teluk Bahang, Jalan Hassan Abbas, 11050 Teluk Bahang, Pulau Pinang, Malaysia.")
    with l2:
        st.link_button("Lihat Peta →", "https://www.google.com/maps/search/?api=1&query=Pasar+Teluk+Bahang+Pulau+Pinang", use_container_width=True)

# =========================================================
# TAB 4 - ADMIN (hanya selepas log masuk)
# =========================================================
if st.session_state.admin_logged_in:
    with tabs[3]:
        st.write("")
        st.markdown('<div class="eb">ADMIN</div>', unsafe_allow_html=True)
        st.markdown("## Tempahan pelanggan")

        if not db:
            st.error("Database belum disambung. Tambah SUPABASE_URL dan SUPABASE_KEY dalam Streamlit secrets (lihat setup.sql).")
        else:
            try:
                df = fetch_orders()
            except Exception as e:
                df = None
                st.error(f"Gagal membaca tempahan: {e}")

            if df is not None:
                if df.empty:
                    df = pd.DataFrame(columns=["id", "created_at", "customer_name", "phone", "menu", "quantity", "total", "pickup_date", "notes", "status"])
                df["total"] = pd.to_numeric(df["total"]).fillna(0.0)
                df["quantity"] = pd.to_numeric(df["quantity"]).fillna(0).astype(int)
                cost_per_pack = float(settings.get("cost_per_pack") or 0)

                counted = df[df["status"].isin(["paid", "delivered"])]
                sales = float(counted["total"].sum())
                packs = int(counted["quantity"].sum())
                cost = packs * cost_per_pack
                profit = sales - cost
                unpaid = float(df[df["status"] == "pending"]["total"].sum())

                k1, k2, k3, k4 = st.columns(4)
                k1.markdown(f'<div class="stat"><span>Jumlah tempahan</span><b>{len(df)}</b></div>', unsafe_allow_html=True)
                k2.markdown(f'<div class="stat"><span>Belum bayar</span><b>RM{unpaid:.2f}</b></div>', unsafe_allow_html=True)
                k3.markdown(f'<div class="stat"><span>Jualan (Paid + Delivered)</span><b>RM{sales:.2f}</b></div>', unsafe_allow_html=True)
                k4.markdown(f'<div class="stat hl"><span>Untung bersih</span><b>RM{profit:.2f}</b></div>', unsafe_allow_html=True)
                st.write("")

                counts = df["status"].value_counts()
                labels = [f"Semua ({len(df)})"] + [f"{name} ({int(counts.get(key, 0))})" for key, name in STATUSES.items()]
                filter_tabs = st.tabs(labels)
                filters = [None] + list(STATUSES.keys())

                def render_orders(view, prefix):
                    if view.empty:
                        st.info("Tiada tempahan di sini.")
                        return
                    head = st.columns([1.5, 2, 1.8, 0.7, 1, 1, 1.5, 0.8])
                    for c, t in zip(head, ["PELANGGAN", "WHATSAPP", "MENU", "QTY", "JUMLAH", "STATUS", "TINDAKAN", ""]):
                        c.markdown(f'<span class="mut" style="font-size:12px;font-weight:700;letter-spacing:1px">{t}</span>', unsafe_allow_html=True)
                    for _, o in view.iterrows():
                        oid = int(o["id"])
                        status = o["status"]
                        c = st.columns([1.5, 2, 1.8, 0.7, 1, 1, 1.5, 0.8], vertical_alignment="center")
                        when = pd.to_datetime(o["created_at"], utc=True).tz_convert("Asia/Kuala_Lumpur").strftime("%d/%m %H:%M")
                        c[0].markdown(f"**{o['customer_name']}**<br><span class='mut' style='font-size:12px'>#{oid} · {when}</span>", unsafe_allow_html=True)
                        pc1, pc2 = c[1].columns([1.4, 1], vertical_alignment="center")
                        pc1.write(o["phone"])
                        pc2.link_button("Hubungi", f"https://wa.me/{wa_number(str(o['phone']))}", key=f"{prefix}_wa_{oid}")
                        note = o.get("notes")
                        menu_text = o["menu"] + (f"  \n📝 {note}" if pd.notna(note) and str(note).strip() else "")
                        c[2].write(menu_text)
                        c[3].write(int(o["quantity"]))
                        c[4].write(f"RM{float(o['total']):.2f}")
                        c[5].markdown(f'<span class="st st-{status}">{STATUSES.get(status, status)}</span>', unsafe_allow_html=True)
                        if status == "pending":
                            if c[6].button("Tandakan Paid", key=f"{prefix}_paid_{oid}", type="primary"):
                                set_status(oid, "paid"); st.rerun()
                        elif status == "paid":
                            if c[6].button("Tandakan Hantar", key=f"{prefix}_del_{oid}", type="primary"):
                                set_status(oid, "delivered"); st.rerun()
                        elif status == "cancelled":
                            if c[6].button("Pulihkan", key=f"{prefix}_res_{oid}"):
                                set_status(oid, "pending"); st.rerun()
                        if status in ("pending", "paid"):
                            if c[7].button("Batal", key=f"{prefix}_can_{oid}"):
                                set_status(oid, "cancelled"); st.rerun()

                for ft, key in zip(filter_tabs, filters):
                    with ft:
                        render_orders(df if key is None else df[df["status"] == key], key or "all")

                st.write("")
                p1, p2 = st.columns(2, gap="large")
                with p1:
                    st.markdown("### Kiraan untung")
                    st.caption("Hanya tempahan Paid dan Delivered dikira.")
                    new_cost = st.number_input("Kos sebungkus (RM)", min_value=0.0, value=cost_per_pack, step=0.05, format="%.2f")
                    if st.button("Simpan kos", key="save_cost"):
                        save_settings({"cost_per_pack": f"{new_cost:.2f}"}); st.rerun()
                    st.markdown(
                        f'<div class="panel">Jualan: <b>RM{sales:.2f}</b><br>'
                        f"Kos ({packs} bungkus × RM{cost_per_pack:.2f}): <b>RM{cost:.2f}</b><br>"
                        f'<span style="font-size:20px">Untung bersih: <b style="color:#153c27">RM{profit:.2f}</b></span></div>',
                        unsafe_allow_html=True,
                    )
                    st.download_button("Muat turun semua tempahan (CSV)", df.to_csv(index=False).encode("utf-8"), "tempahan-halina.csv", "text/csv")
                with p2:
                    st.markdown("### Tetapan tempahan")
                    st.caption("Buka atau tutup tempahan di laman pelanggan.")
                    open_choice = st.toggle("Buka tempahan", value=is_open)
                    cur_reason = settings["closed_reason"]
                    reason = st.selectbox("Sebab penutupan", CLOSED_REASONS, index=CLOSED_REASONS.index(cur_reason) if cur_reason in CLOSED_REASONS else 0)
                    extra = st.text_area("Mesej tambahan", value=settings["custom_message"])
                    if st.button("Simpan tetapan", type="primary", use_container_width=True):
                        save_settings({"preorder_open": "true" if open_choice else "false", "closed_reason": reason, "custom_message": extra})
                        st.success("Tetapan disimpan dan terpakai untuk semua pelanggan.")
                        st.rerun()

# =========================================================
# FOOTER + LOG MASUK ADMIN
# =========================================================
st.write("")
st.markdown("---")
fl, fr = st.columns([3, 1])
with fl:
    st.markdown("**Halina Nasi Lemak Daun Pisang**")
    st.caption("Teluk Bahang, Pulau Pinang · WhatsApp 019-419 8139 · Terima kasih menyokong perniagaan tempatan.")
    st.link_button("WhatsApp Kami", f"https://wa.me/{WHATSAPP_NUMBER}", type="primary")
with fr:
    with st.expander("🔐 Admin"):
        if not st.session_state.admin_logged_in:
            pin = st.text_input("PIN admin", type="password", key="admin_pin_input")
            if st.button("Log masuk", use_container_width=True):
                if pin == ADMIN_PIN:
                    st.session_state.admin_logged_in = True
                    st.rerun()
                else:
                    st.error("PIN tidak betul.")
            if ADMIN_PIN == "1234":
                st.caption("⚠️ PIN masih 1234. Tukar ADMIN_PIN dalam secrets sebelum guna.")
        else:
            st.success("Admin sedang log masuk. Buka tab Admin di atas.")
            if st.button("Log keluar", use_container_width=True):
                st.session_state.admin_logged_in = False
                st.rerun()
