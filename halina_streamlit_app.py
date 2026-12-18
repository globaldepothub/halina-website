import streamlit as st
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
from urllib.parse import quote
import os

# =========================================================
# HALINA NASI LEMAK DAUN PISANG - STREAMLIT VERSION
# =========================================================

st.set_page_config(
    page_title="Halina Nasi Lemak Daun Pisang",
    page_icon="🍃",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# Edit these settings
WHATSAPP_NUMBER = "6019418139"  # Country code + number, no + sign
PRICE = 2.00
MAX_QUANTITY = 100
try:
    ADMIN_PIN = st.secrets["ADMIN_PIN"]
except Exception:
    ADMIN_PIN = "1234"

MENU = {
    "Nasi Lemak Ikan Bilis Telur": {
        "description": "Nasi lemak bersama ikan bilis dan telur. Pilihan ringkas untuk sarapan pagi anda.",
        "image": "https://images.squarespace-cdn.com/content/v1/5a6bc416a9db092faf63baf0/1643673361389-OEXZO0ASH2L0VTEA868E/0C2A1010%2Bcopy.jpg?format=1000w",
    },
    "Nasi Lemak Ikan": {
        "description": "Nasi lemak dengan pilihan ikan untuk melengkapkan sarapan anda.",
        "image": "https://images.unsplash.com/photo-1519708227418-c8fd9a32b7a2?auto=format&fit=crop&w=1000&q=85",
    },
}

# Session defaults (temporary until connected to a shared database)
if "preorder_open" not in st.session_state:
    st.session_state.preorder_open = True
if "closed_reason" not in st.session_state:
    st.session_state.closed_reason = "Tempahan telah penuh buat masa ini."
if "custom_message" not in st.session_state:
    st.session_state.custom_message = ""
if "admin_logged_in" not in st.session_state:
    st.session_state.admin_logged_in = False

today = datetime.now(ZoneInfo("Asia/Kuala_Lumpur")).date()
pickup_date = today + timedelta(days=1)
pickup_label = pickup_date.strftime("%A, %d %B %Y")

# CSS
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700;800&family=Playfair+Display:wght@600;700;800&display=swap');
:root { --green:#153c27; --green2:#28583a; --cream:#faf7ed; --light:#edf1df; --gold:#d6aa55; --dark:#20271f; }
html, body, [class*="css"] { font-family:'DM Sans',sans-serif; }
.stApp { background:#faf7ed; color:#20271f; }
.block-container { max-width:1150px; padding-top:1.5rem; padding-bottom:3rem; }
h1,h2,h3 { font-family:'Playfair Display',serif !important; color:#153c27; }
.hero {
  padding:5.5rem 3rem; border-radius:22px; color:white;
  background:linear-gradient(90deg,rgba(8,25,15,.92),rgba(8,25,15,.60)),
  url('https://images.squarespace-cdn.com/content/v1/5a6bc416a9db092faf63baf0/1643673361389-OEXZO0ASH2L0VTEA868E/0C2A1010%2Bcopy.jpg?format=1500w') center/cover;
}
.hero h1 { color:white !important; font-size:clamp(2.8rem,6vw,5rem); line-height:1.05; }
.hero p { color:#f2f2eb; font-size:1.05rem; max-width:620px; line-height:1.8; }
.gold { color:#d6aa55; }
.feature-strip { background:#153c27; color:white; border-radius:16px; padding:1.2rem; text-align:center; }
.feature-strip b { display:block; }
.menu-card { background:white; border-radius:18px; padding:1rem; box-shadow:0 10px 30px rgba(20,40,20,.08); min-height:100%; }
.price { color:#153c27; font-size:1.25rem; font-weight:800; }
.info-panel { background:#edf1df; border-left:4px solid #d6aa55; padding:1rem 1.2rem; border-radius:10px; }
.dark-panel { background:#153c27; color:white; border-radius:18px; padding:1.5rem; }
.dark-panel h2,.dark-panel h3 { color:white !important; }
.stButton > button, .stLinkButton > a {
  border-radius:30px !important; font-weight:800 !important;
}
.stButton > button[kind="primary"] {
  background:#153c27 !important; border-color:#153c27 !important; color:white !important;
}
footer {visibility:hidden;}
</style>
""", unsafe_allow_html=True)

# Header / navigation
left, right = st.columns([3, 2])
with left:
    st.markdown("### 🍃 HALINA")
    st.caption("NASI LEMAK DAUN PISANG")
with right:
    st.markdown(
        '<div style="text-align:right;padding-top:12px;color:#28583a;font-weight:700">'
        '<a href="#menu" style="color:#28583a;margin-right:18px">Menu</a>'
        '<a href="#tentang" style="color:#28583a;margin-right:18px">Tentang Kami</a>'
        '<a href="#tempahan" style="color:#28583a">Tempah Sekarang</a></div>',
        unsafe_allow_html=True,
    )

st.markdown("""
<div class="hero">
  <div style="color:#d6aa55;font-weight:800;letter-spacing:3px;font-size:12px">RASA TRADISI TELUK BAHANG</div>
  <h1>Nasi Lemak<br><span class="gold">Daun Pisang.</span></h1>
  <p>Nasi lemak ringkas, sedap dan mengenyangkan. Disediakan dengan penuh kasih untuk anda nikmati bersama keluarga.</p>
  <div style="margin-top:24px;font-weight:800;color:#d6aa55">🍃 HANYA RM2.00 SEBUNGKUS</div>
</div>
""", unsafe_allow_html=True)

st.write("")
f1, f2, f3 = st.columns(3)
for col, emoji, title, subtitle in [
    (f1, "🍃", "Bungkus Daun Pisang", "Sentuhan tradisi"),
    (f2, "💚", "Harga Mesra", "Hanya RM2 sebungkus"),
    (f3, "🛍️", "Preorder Mudah", "Ambil sendiri esok pagi"),
]:
    with col:
        st.markdown(
            f'<div class="feature-strip"><div style="font-size:25px">{emoji}</div><b>{title}</b>'
            f'<small style="opacity:.75">{subtitle}</small></div>',
            unsafe_allow_html=True,
        )

st.write("")
st.markdown('<div id="menu"></div>', unsafe_allow_html=True)
st.markdown("<h2 style='text-align:center'>Ringkas, Sedap & Menyelerakan</h2>", unsafe_allow_html=True)
st.markdown("<p style='text-align:center;color:#777b6e'>Pilih nasi lemak kegemaran anda. Setiap bungkus hanya RM2.</p>", unsafe_allow_html=True)

m1, m2 = st.columns(2)
for col, (name, details) in zip([m1, m2], MENU.items()):
    with col:
        st.image(details["image"], use_container_width=True)
        st.markdown(f"### {name}")
        st.write(details["description"])
        st.markdown('<div class="price">RM2.00 / bungkus</div>', unsafe_allow_html=True)

st.write("")
st.markdown('<div id="tentang"></div>', unsafe_allow_html=True)
story_image, story_text = st.columns([1, 1], gap="large")
with story_image:
    st.image(
        "https://ik.imagekit.io/tvlk/blog/2024/12/shutterstock_2473289101.jpg?tr=q-70%2Cc-at_max%2Cw-1000%2Ch-600",
        use_container_width=True,
    )
with story_text:
    st.markdown("#### CERITA HALINA")
    st.markdown("## Sarapan Tradisi, Dari Hati.")
    st.write("Halina Nasi Lemak Daun Pisang membawakan pilihan sarapan yang ringkas dan mesra untuk masyarakat sekitar Teluk Bahang.")
    st.write("Kami percaya makanan yang sedap tidak semestinya mahal. Sebab itu kami menyediakan pilihan nasi lemak pada harga RM2 sebungkus.")
    st.markdown('<div class="info-panel"><b>Terima kasih kerana menyokong perniagaan kecil tempatan. 💚</b></div>', unsafe_allow_html=True)

st.write("")
pickup_left, pickup_right = st.columns([1.2, 1], gap="large")
with pickup_left:
    st.markdown("#### CARA PENGAMBILAN")
    st.markdown("## Tempah Hari Ini,<br>Ambil Esok Pagi.", unsafe_allow_html=True)
    st.write("Buat preorder lebih awal supaya pesanan anda dapat disediakan untuk pengambilan pada keesokan hari.")
    p1, p2 = st.columns(2)
    with p1:
        st.markdown('<div class="feature-strip">🕗<br><b>8:00 – 10:00 pagi</b><small>Waktu pengambilan</small></div>', unsafe_allow_html=True)
    with p2:
        st.markdown('<div class="feature-strip">📍<br><b>Teluk Bahang</b><small>Pengambilan sendiri</small></div>', unsafe_allow_html=True)
with pickup_right:
    st.markdown("""
    <div class="dark-panel">
      <h3>Self Pickup</h3>
      <p>Pengambilan dibuat di rumah pemilik. Alamat penuh akan diberikan melalui WhatsApp selepas tempahan disahkan.</p>
      <p><b>Perhatian:</b> Tempahan hari ini adalah untuk pengambilan esok, antara 8:00 pagi hingga 10:00 pagi.</p>
    </div>
    """, unsafe_allow_html=True)

st.write("")
st.markdown('<div id="tempahan"></div>', unsafe_allow_html=True)
order_info, order_form_col = st.columns([0.8, 1.2], gap="large")
with order_info:
    st.markdown("#### TEMPAHAN ONLINE")
    st.markdown("## Tempah Nasi Lemak Anda.")
    st.write("Isi borang tempahan. Pesanan anda akan dihantar terus ke WhatsApp pemilik untuk pengesahan.")
    st.markdown(f"""
    <div class="info-panel">
    📌 Tempahan hari ini untuk pickup esok.<br>
    📌 Waktu pickup: 8:00 pagi – 10:00 pagi.<br>
    📌 Tarikh pickup: <b>{pickup_label}</b><br>
    📌 Alamat penuh diberikan selepas pengesahan.
    </div>
    """, unsafe_allow_html=True)

with order_form_col:
    st.markdown("### Borang Tempahan")
    if st.session_state.preorder_open:
        with st.form("booking_form"):
            customer = st.text_input("Nama Pelanggan *", placeholder="Nama anda")
            phone = st.text_input("Nombor Telefon *", placeholder="Contoh: 0123456789")
            selected_menu = st.selectbox("Pilihan Menu *", ["-- Pilih menu --"] + list(MENU.keys()))
            quantity = st.number_input("Kuantiti *", min_value=1, max_value=MAX_QUANTITY, value=1, step=1)
            st.text_input("Tarikh Pickup", value=pickup_label, disabled=True)
            st.text_input("Waktu Pickup", value="8:00 pagi – 10:00 pagi", disabled=True)
            st.text_area("Nota Tambahan (Pilihan)", key="order_notes", placeholder="Jika ada permintaan tambahan...")
            total = quantity * PRICE
            st.markdown(
                f'<div class="info-panel" style="display:flex;justify-content:space-between">'
                f'<b>Jumlah Bayaran</b><strong style="font-size:24px;color:#153c27">RM{total:.2f}</strong></div>',
                unsafe_allow_html=True,
            )
            submitted = st.form_submit_button("Hantar Tempahan Melalui WhatsApp →", type="primary", use_container_width=True)

        if submitted:
            clean_phone = "".join(ch for ch in phone if ch.isdigit() or ch in "+- ")
            if not customer.strip() or not phone.strip() or selected_menu == "-- Pilih menu --":
                st.error("Sila lengkapkan nama, nombor telefon dan pilihan menu.")
            elif len("".join(ch for ch in phone if ch.isdigit())) < 8 or len("".join(ch for ch in phone if ch.isdigit())) > 15:
                st.error("Sila masukkan nombor telefon yang sah.")
            else:
                notes = st.session_state.get("order_notes", "").strip() or "Tiada"
                message = (
                    "🍃 *TEMPAHAN HALINA NASI LEMAK DAUN PISANG*\\n\\n"
                    f"👤 Nama: {customer.strip()}\\n"
                    f"📞 Telefon: {clean_phone}\\n\\n"
                    f"🍚 Menu: {selected_menu}\\n"
                    f"🔢 Kuantiti: {quantity} bungkus\\n"
                    f"💰 Jumlah: RM{total:.2f}\\n\\n"
                    f"📅 Tarikh tempahan: {today.strftime('%d-%m-%Y')}\\n"
                    f"📅 Tarikh pickup: {pickup_date.strftime('%d-%m-%Y')}\\n"
                    "🕗 Waktu pickup: 8:00 pagi – 10:00 pagi\\n"
                    "📍 Kaedah: Self Pickup\\n\\n"
                    f"📝 Nota: {notes}\\n\\nMohon pengesahan tempahan. Terima kasih!"
                )
                wa_url = f"https://wa.me/{WHATSAPP_NUMBER}?text={quote(message)}"
                st.success("Maklumat tempahan telah disediakan. Tekan butang di bawah untuk hantar ke WhatsApp.")
                st.link_button("Buka WhatsApp untuk Hantar Tempahan", wa_url, type="primary", use_container_width=True)
    else:
        st.warning("🌿 Tempahan Ditutup Sementara")
        st.write(st.session_state.closed_reason + " " + st.session_state.custom_message)

st.write("")
st.markdown("## Soalan Lazim")
with st.expander("Berapakah harga nasi lemak?"):
    st.write("Kedua-dua pilihan menu berharga RM2.00 sebungkus.")
with st.expander("Bolehkah saya ambil tempahan pada hari yang sama?"):
    st.write("Tempahan adalah untuk pengambilan pada keesokan hari. Sila buat preorder lebih awal.")
with st.expander("Di manakah lokasi pengambilan?"):
    st.write("Pengambilan sendiri di rumah pemilik sekitar Pasar Teluk Bahang. Alamat penuh diberikan selepas pengesahan.")
with st.expander("Pukul berapa boleh mengambil pesanan?"):
    st.write("Waktu pengambilan ialah antara 8:00 pagi hingga 10:00 pagi.")

st.write("")
loc1, loc2 = st.columns([2, 1], vertical_alignment="center")
with loc1:
    st.markdown("### Halina Nasi Lemak Daun Pisang")
    st.write("Berhampiran Pasar Teluk Bahang, Jalan Hassan Abbas, 11050 Teluk Bahang, Pulau Pinang, Malaysia.")
with loc2:
    st.link_button("Lihat Peta →", "https://www.google.com/maps/search/?api=1&query=Pasar+Teluk+Bahang+Pulau+Pinang", use_container_width=True)

st.markdown("""
<div class="dark-panel" style="text-align:center;margin-top:25px">
<h2>Nikmati Sarapan Anda Esok.</h2>
<p>Jangan lupa buat preorder hari ini. Hanya RM2 sebungkus!</p>
<b>HALINA NASI LEMAK · TELUK BAHANG · PULAU PINANG</b>
</div>
""", unsafe_allow_html=True)

st.write("")
st.markdown("---")
wa_col, admin_col = st.columns([3, 1])
with wa_col:
    st.markdown("**HALINA NASI LEMAK DAUN PISANG**")
    st.caption("Sarapan tradisi dengan harga mesra. Terima kasih menyokong perniagaan tempatan. | WhatsApp: 019-419 8139")
    st.link_button("WhatsApp Kami", f"https://wa.me/{WHATSAPP_NUMBER}", type="primary")
with admin_col:
    with st.expander("🔐 Admin Login"):
        if not st.session_state.admin_logged_in:
            pin = st.text_input("Admin PIN", type="password", key="admin_pin_input")
            if st.button("Log Masuk Admin", use_container_width=True):
                if pin == ADMIN_PIN:
                    st.session_state.admin_logged_in = True
                    st.rerun()
                else:
                    st.error("PIN tidak betul. Sila cuba sekali lagi.")
            st.caption("PIN demo semasa: 1234. Tukar sebelum website digunakan.")
        else:
            st.success("Admin telah log masuk.")
            status_choice = st.toggle("Buka Tempahan", value=st.session_state.preorder_open)
            reason = st.selectbox(
                "Sebab Penutupan",
                [
                    "Tempahan telah penuh buat masa ini.",
                    "Kami bercuti buat sementara waktu.",
                    "Tempahan ditutup atas sebab kecemasan.",
                    "Kami mempunyai urusan keluarga.",
                    "Tempahan ditutup buat sementara waktu.",
                ],
                index=[
                    "Tempahan telah penuh buat masa ini.",
                    "Kami bercuti buat sementara waktu.",
                    "Tempahan ditutup atas sebab kecemasan.",
                    "Kami mempunyai urusan keluarga.",
                    "Tempahan ditutup buat sementara waktu.",
                ].index(st.session_state.closed_reason)
                if st.session_state.closed_reason in [
                    "Tempahan telah penuh buat masa ini.",
                    "Kami bercuti buat sementara waktu.",
                    "Tempahan ditutup atas sebab kecemasan.",
                    "Kami mempunyai urusan keluarga.",
                    "Tempahan ditutup buat sementara waktu.",
                ] else 0,
            )
            extra_message = st.text_area("Mesej Tambahan", value=st.session_state.custom_message)
            if st.button("Simpan Tetapan", type="primary", use_container_width=True):
                st.session_state.preorder_open = status_choice
                st.session_state.closed_reason = reason
                st.session_state.custom_message = extra_message
                st.success("Tetapan dikemaskini untuk sesi ini.")
                st.rerun()
            if st.button("Log Keluar", use_container_width=True):
                st.session_state.admin_logged_in = False
                st.rerun()

st.caption("Nota: Versi pertama ini menggunakan session state untuk demo admin. Untuk status preorder yang kekal dan dikongsi oleh semua pelanggan selepas deploy, kita perlu sambungkan database seperti Supabase atau Google Sheets.")
