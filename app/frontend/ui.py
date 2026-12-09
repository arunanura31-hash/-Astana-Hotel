"""
«Қонақүйді брондау» АЖ-ның веб-интерфейсі (Streamlit).

Іске қосу (жобаның түбірінен, бэкенд қосулы тұруы керек):
    streamlit run app/frontend/ui.py
Интерфейс FastAPI бэкендімен тек HTTP (JSON) арқылы байланысады — requests кітапханасы.
"""
import os
from datetime import date, datetime, timedelta
from html import escape

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import requests
import streamlit as st

# Docker ішінде BACKEND_URL=http://backend:8000, жергілікті түрде — localhost
BASE_URL = os.getenv("BACKEND_URL", "http://127.0.0.1:8000")
HOTEL_NAME = "Grand Astana Hotel"

st.set_page_config(page_title=f"{HOTEL_NAME} · Брондау жүйесі", page_icon="🏨",
                   layout="wide", initial_sidebar_state="expanded")

# ═══════════════════════════ Сөздіктер ═══════════════════════════
BOOKING_STATUS = {
    "confirmed": "🔵 Расталды",
    "checked_in": "🟢 Қоныстанды",
    "completed": "⚪ Аяқталды",
    "cancelled": "🔴 Бас тартылды",
}
STATUS_COLORS = {"confirmed": "#3B82F6", "checked_in": "#10B981",
                 "completed": "#94A3B8", "cancelled": "#EF4444"}
ROOM_STATUS = {"available": "Бос", "maintenance": "Жөндеуде"}
TYPE_COLORS = ["#305749", "#6D5032", "#386666", "#605744", "#664B57", "#455654"]
ROLE_NAMES = {"admin": "Әкімші", "manager": "Менеджер"}

# ═══════════════════════════ Стиль (CSS) ═══════════════════════════
st.markdown("""
<style>
html, body, .stApp { font-family: system-ui, sans-serif; }
.stApp { background: #F7F5EF; }
.block-container { padding-top: 1.6rem; max-width: 1350px; }
h1, h2, h3 { font-family: Georgia, serif !important; color: #16362B; }

/* Бүйірлік панель */
[data-testid="stSidebar"] { background: #132E25; }
[data-testid="stSidebar"] p, [data-testid="stSidebar"] span, [data-testid="stSidebar"] div,
[data-testid="stSidebar"] a, [data-testid="stSidebar"] small { color: #E9E4D8; }
[data-testid="stSidebar"] [data-testid="stPageLink"] a { border-radius: 10px; padding: 4px 8px; }
[data-testid="stSidebar"] [data-testid="stPageLink"] a:hover { background: rgba(255,255,255,.08); }
[data-testid="stSidebar"] [data-testid="stPageLink"] a[aria-current="page"],
[data-testid="stSidebar"] [data-testid="stPageLink-NavLink"][aria-current="page"] { background: rgba(212,175,55,.22) !important; }
[data-testid="stSidebar"] [data-testid="stPageLink"] span { color:#E9E4D8 !important; font-weight:500; }
[data-testid="stSidebar"] .stButton > button { background: transparent; border: 1px solid rgba(243,217,139,.55); }
[data-testid="stSidebar"] .stButton > button p { color: #F3D98B !important; }
[data-testid="stSidebar"] .stButton > button:hover { background: rgba(243,217,139,.12); border-color:#F3D98B; }
[data-testid="stSidebar"] hr { border-color: rgba(255,255,255,.12); }
.side-logo { text-align:center; padding: 6px 0 14px; }
.side-logo .crown { font-size: 34px; }
.side-logo .name { font-family:'Playfair Display',serif; font-size: 21px; font-weight:700; color:#F3D98B !important; letter-spacing:.5px; }
.side-logo .tag { font-size: 11px; letter-spacing: 3px; text-transform: uppercase; opacity:.7; }
.user-chip { background: rgba(255,255,255,.07); border:1px solid rgba(255,255,255,.12); border-radius: 14px; padding: 10px 12px; margin: 6px 0 10px; }
.user-chip b { color:#F3D98B !important; }
.api-dot { display:inline-block; width:9px; height:9px; border-radius:50%; margin-right:6px; }

/* Hero баннер */
.hero { position:relative; overflow:hidden; border-radius: 24px; padding: 34px 38px; margin-bottom: 22px;
        background: linear-gradient(105deg, #13362B, #234E3E 72%, #315144); color: #fff;
        isolation: isolate; }
.hero:after { content:""; position:absolute; z-index:-1; right:6%; bottom:-26px; height:166px;
        width:153px; border:1px solid #D8B67B85; border-radius:85px 85px 0 0;
        box-shadow:0 0 0 11px #FFFFFF09, 0 0 0 23px #E2C28818, 0 0 0 37px #FFFFFF08; }
.hero .eyebrow { color:#F3D98B; letter-spacing: 4px; font-size: 12px; text-transform: uppercase; font-weight:600; }
.hero h1 { color:#fff !important; font-size: 38px; margin: 6px 0 6px; }
.hero p { color: rgba(255,255,255,.8); font-size: 15px; margin:0; max-width: 720px; }

/* Бет тақырыбы */
.page-head { display:flex; align-items:center; gap:16px; margin: 4px 0 18px; }
.page-head .ico { width:54px; height:54px; border-radius:16px; display:flex; align-items:center; justify-content:center; font-size:26px;
        background: linear-gradient(135deg,#F3D98B,#D4AF37); box-shadow: 0 8px 20px rgba(212,175,55,.35); }
.page-head h2 { margin:0 !important; font-size: 30px; }
.page-head p { margin:0; color:#64748B; font-size: 14px; }

/* KPI карточкалары */
.kpi { background:#FFFEFA; border-radius: 12px; padding: 18px 20px; border: 1px solid #E4E3D9; border-top:2px solid #BD945A;
       box-shadow: 0 6px 22px rgba(15,30,58,.06); height: 100%; transition: transform .15s ease; }
.kpi:hover { transform: translateY(-3px); }
.kpi .lbl { color:#64748B; font-size: 12px; text-transform: uppercase; letter-spacing: 1px; font-weight:600; }
.kpi .val { color:#0F1E3A; font-size: 28px; font-weight: 700; margin-top: 4px; }
.kpi .sub { color:#94A3B8; font-size: 12px; margin-top: 2px; }
.kpi .icon { float:right; font-size: 26px; opacity:.9; }

/* Нөмір карточкалары */
.room-grid { display:grid; grid-template-columns: repeat(auto-fill, minmax(230px, 1fr)); gap: 16px; }
.room-card { background:#fff; border-radius: 18px; overflow:hidden; border:1px solid #EEF1F6;
             box-shadow: 0 6px 20px rgba(15,30,58,.06); transition: all .2s ease; }
.room-card:hover { transform: translateY(-4px); box-shadow: 0 14px 30px rgba(15,30,58,.12); }
.room-top { padding: 18px 18px 14px; color:#fff; position:relative; }
.room-top .num { font-family:'Playfair Display',serif; font-size: 34px; font-weight:700; line-height:1; }
.room-top .type { font-size: 13px; opacity:.9; letter-spacing: 1px; text-transform: uppercase; }
.room-top .floor { position:absolute; right:16px; top:16px; font-size:12px; background: rgba(255,255,255,.2); padding: 3px 10px; border-radius: 20px; }
.room-body { padding: 14px 18px 16px; }
.room-body .price { font-size: 20px; font-weight:700; color:#0F1E3A; }
.room-body .price span { font-size: 12px; color:#94A3B8; font-weight:500; }
.room-body .meta { color:#64748B; font-size: 13px; margin-top: 4px; }
.badge { display:inline-block; padding: 3px 10px; border-radius: 20px; font-size: 12px; font-weight:600; margin-top: 10px; }
.b-ok { background:#DCFCE7; color:#166534; } .b-warn { background:#FEF3C7; color:#92400E; } .b-busy { background:#DBEAFE; color:#1E40AF; }

/* Нөмір түрі карточкасы */
.type-card { border-radius: 20px; padding: 22px; color:#fff; min-height: 228px; box-shadow: 0 12px 28px rgba(15,30,58,.15); }
.type-card .t { font-family:'Playfair Display',serif; font-size: 26px; font-weight:700; }
.type-card .d { font-size: 13px; opacity:.85; margin: 6px 0 14px; min-height: 38px; }
.type-card .p { font-size: 24px; font-weight:700; }
.type-card .c { font-size: 13px; opacity:.85; }

/* Баға алдын ала көрінісі */
.price-box { background: linear-gradient(135deg,#FFF8E6,#FDF0C8); border:1px solid #F3D98B; border-radius: 16px; padding: 16px 20px; }
.price-box .big { font-size: 30px; font-weight: 800; color:#0F1E3A; }

/* Кіру беті */
.auth-hero { border-radius: 28px; padding: 46px 40px; min-height: 520px; color:#fff; position:relative; overflow:hidden;
             background: linear-gradient(150deg, #132E25 0%, #234E3E 60%, #315144 100%); }
.auth-hero h1 { color:#fff !important; font-size: 42px; line-height:1.15; }
.auth-hero .gold { color:#F3D98B; }
.auth-hero li { margin: 10px 0; color: rgba(255,255,255,.88); font-size: 15px; list-style: none; }
.auth-hero:after { content:""; position:absolute; left:-60px; bottom:-90px; width:320px; height:320px; border-radius:50%;
             background: radial-gradient(circle, rgba(243,217,139,.3), rgba(243,217,139,0) 70%); }

/* Streamlit элементтері */
.stTabs [data-baseweb="tab-list"] { gap: 6px; }
.stTabs [data-baseweb="tab"] { padding: 8px 14px; border-radius: 10px 10px 0 0; }
.stTabs [aria-selected="true"] { background: rgba(212,175,55,.14); }
.stTabs [aria-selected="true"] p { color: #8A6A12 !important; font-weight: 700; }
div[data-testid="stForm"] { background:#fff; border-radius: 18px; border: 1px solid #EEF1F6; padding: 22px; box-shadow: 0 6px 20px rgba(15,30,58,.05); }
.stButton > button, .stFormSubmitButton > button { border-radius: 12px; font-weight: 600; padding: .55rem 1.2rem; }
[data-testid="stDataFrame"] { border-radius: 14px; overflow: hidden; border: 1px solid #EEF1F6; }
.calendar-scroll { overflow-x:auto; border:1px solid #E4E3D9; border-radius:.7rem; background:#FFFEFA; }
.hotel-calendar { border-collapse:collapse; width:100%; min-width:680px; font-size:.82rem; color:#182C25; }
.hotel-calendar th, .hotel-calendar td { border:1px solid #E4E3D9; padding:.55rem .4rem; text-align:center; white-space:nowrap; }
.hotel-calendar thead th { background:#EEE9DE; }
.hotel-calendar thead .today { background:#285142; color:white; }
.hotel-calendar .confirmed { background:#E4EFE5; color:#24533C; font-weight:650; }
.hotel-calendar .checked_in { background:#F4E5C9; color:#68451E; font-weight:650; }
.hotel-calendar .maintenance { background:#EBE8E4; color:#554C45; }
@media (max-width: 740px) {
  .hero, .auth-hero { padding:1.35rem; }
  .auth-hero { min-height:0; }
  .hero h1, .auth-hero h1 { font-size:2rem; }
  .hero:after { right:-45px; opacity:.35; }
}
</style>
""", unsafe_allow_html=True)


# ═══════════════════════════ Көмекші функциялар ═══════════════════════════
def money(value) -> str:
    return f"{value:,.0f}".replace(",", " ") + " ₸"


def flash(message: str, icon: str = "✅") -> None:
    """Хабарламаны сақтап, келесі қайта іске қосылуда көрсетеді (st.rerun-нан кейін жоғалмауы үшін)."""
    st.session_state["_flash"] = (message, icon)


def show_flash() -> None:
    if "_flash" in st.session_state:
        message, icon = st.session_state.pop("_flash")
        st.toast(message, icon=icon)
        st.success(message, icon=icon)


def _error_text(resp: requests.Response) -> str:
    try:
        detail = resp.json().get("detail")
    except ValueError:
        return f"Сервер қатесі ({resp.status_code})"
    if isinstance(detail, list):  # 422 — Pydantic валидация қателері
        parts = []
        for err in detail:
            field = " → ".join(str(x) for x in err.get("loc", [])[1:])
            parts.append(f"**{field}**: {err.get('msg')}")
        return "Деректер қате енгізілді:\n\n" + "\n\n".join(parts)
    return str(detail)


def api(method: str, path: str, *, params=None, json=None, auth: bool = True, silent: bool = False):
    """FastAPI бэкендіне HTTP сұраныс жібереді. (ok, data) қайтарады."""
    headers = {}
    if auth and st.session_state.get("token"):
        headers["Authorization"] = f"Bearer {st.session_state['token']}"
    try:
        resp = requests.request(method, f"{BASE_URL}{path}", params=params, json=json,
                                headers=headers, timeout=10)
    except requests.exceptions.ConnectionError:
        st.error(f"🔌 Сервермен байланыс жоқ ({BASE_URL}). Бэкенд іске қосылғанын тексеріңіз: "
                 "`uvicorn app.main:app --reload`")
        st.stop()
    except requests.exceptions.Timeout:
        st.error("⏳ Сервер жауап бермеді (timeout). Кейінірек қайталаңыз.")
        st.stop()

    if resp.status_code == 401 and auth:
        logout(message="Сессия мерзімі өтті. Қайта кіріңіз.")
    if resp.ok:
        return True, resp.json()
    if not silent:
        st.error(_error_text(resp), icon="⚠️")
    return False, None


def backend_info():
    """Бэкенд қосулы болса, оның ақпаратын (қай дерекқорға қосылғаны т.б.) қайтарады."""
    try:
        resp = requests.get(f"{BASE_URL}/", timeout=2)
        return resp.json() if resp.ok else None
    except requests.exceptions.RequestException:
        return None


def logout(message: str = "Жүйеден шықтыңыз") -> None:
    for key in ("token", "user"):
        st.session_state.pop(key, None)
    flash(message, "👋")
    st.rerun()


def page_header(icon: str, title: str, subtitle: str) -> None:
    st.markdown(f"""<div class="page-head"><div class="ico">{icon}</div>
        <div><h2>{title}</h2><p>{subtitle}</p></div></div>""", unsafe_allow_html=True)


def kpi(col, label: str, value: str, sub: str = "", icon: str = "") -> None:
    col.markdown(f"""<div class="kpi"><span class="icon">{icon}</span><div class="lbl">{label}</div>
        <div class="val">{escape(str(value))}</div><div class="sub">{escape(sub)}</div></div>""", unsafe_allow_html=True)


def type_color_map(types: list) -> dict:
    return {t["name"]: TYPE_COLORS[i % len(TYPE_COLORS)] for i, t in enumerate(sorted(types, key=lambda x: x["id"]))}


def fmt_date(value: str) -> str:
    return datetime.fromisoformat(value).strftime("%d.%m.%Y")


# ═══════════════════════════ Кіру / Тіркелу беті ═══════════════════════════
def auth_page() -> None:
    show_flash()
    left, right = st.columns([1.15, 1], gap="large")
    with left:
        st.markdown(f"""
        <div class="auth-hero">
            <div style="letter-spacing:4px;font-size:12px;color:#F3D98B;font-weight:600;">★★★★★ &nbsp; ASTANA</div>
            <h1>{HOTEL_NAME}<br><span class="gold">брондау жүйесі</span></h1>
            <p style="color:rgba(255,255,255,.75);font-size:15px;max-width:440px;">
              Қонақүй ресепшеніне арналған ақпараттық жүйе: қонақтарды тіркеу, нөмірлерді басқару
              және брондауларды бір жерден бақылау.</p>
            <ul style="padding:0;margin-top:26px;">
              <li>🛏️ &nbsp;Нөмірлер мен нөмір түрлерін басқару</li>
              <li>👤 &nbsp;Қонақтар базасы және іздеу</li>
              <li>📅 &nbsp;Брондау, бос нөмірлерді автоматты тексеру</li>
              <li>📊 &nbsp;Толу деңгейі мен түсім аналитикасы</li>
              <li>🔐 &nbsp;Қауіпсіз кіру (JWT-токен, хэштелген құпиясөз)</li>
            </ul>
        </div>""", unsafe_allow_html=True)

    with right:
        st.markdown("<div style='height:28px'></div>", unsafe_allow_html=True)
        st.markdown("<h2 style='margin-bottom:0'>Қош келдіңіз 👋</h2>", unsafe_allow_html=True)
        st.caption("Жұмысты бастау үшін жүйеге кіріңіз немесе тіркеліңіз")
        tab_login, tab_reg = st.tabs(["🔑 Кіру", "📝 Тіркелу"])

        with tab_login:
            with st.form("login_form"):
                username = st.text_input("Логин", placeholder="admin")
                password = st.text_input("Құпиясөз", type="password", placeholder="••••••")
                submitted = st.form_submit_button("Кіру", type="primary", use_container_width=True)
            if submitted:
                if not username or not password:
                    st.warning("Логин мен құпиясөзді енгізіңіз")
                else:
                    ok, data = api("POST", "/auth/login", json={"username": username, "password": password},
                                   auth=False)
                    if ok:
                        st.session_state["token"] = data["access_token"]
                        st.session_state["user"] = data["user"]
                        flash(f"Қош келдіңіз, {data['user']['full_name']}!", "🎉")
                        st.rerun()
            st.info("Тест аккаунт: **admin** / **admin123**", icon="💡")

        with tab_reg:
            with st.form("register_form"):
                full_name = st.text_input("Аты-жөні", placeholder="Ещанова Ариана")
                new_username = st.text_input("Логин", placeholder="ariana", help="Латын әріптері, сандар, _ және .")
                c1, c2 = st.columns(2)
                pwd1 = c1.text_input("Құпиясөз", type="password", help="Кемінде 6 таңба")
                pwd2 = c2.text_input("Құпиясөзді қайталаңыз", type="password")
                reg = st.form_submit_button("Тіркелу", type="primary", use_container_width=True)
            if reg:
                if pwd1 != pwd2:
                    st.error("Құпиясөздер сәйкес келмейді")
                elif len(pwd1) < 6:
                    st.error("Құпиясөз кемінде 6 таңбадан тұруы керек")
                else:
                    ok, data = api("POST", "/auth/register", auth=False,
                                   json={"username": new_username, "full_name": full_name, "password": pwd1})
                    if ok:
                        st.session_state["token"] = data["access_token"]
                        st.session_state["user"] = data["user"]
                        flash("Тіркелу сәтті өтті! Жүйеге кірдіңіз.", "🎉")
                        st.rerun()


# ═══════════════════════════ Бүйірлік панель ═══════════════════════════
def sidebar(pages: list) -> None:
    user = st.session_state["user"]
    with st.sidebar:
        st.markdown(f"""<div class="side-logo"><div class="crown">🏨</div>
            <div class="name">{HOTEL_NAME}</div><div class="tag">Booking System</div></div>""",
                    unsafe_allow_html=True)
        st.markdown(f"""<div class="user-chip">👤 <b>{escape(user['full_name'])}</b><br>
            <span style="font-size:12px;opacity:.75">@{escape(user['username'])} · {ROLE_NAMES.get(user['role'], user['role'])}</span>
            </div>""", unsafe_allow_html=True)
        for page in pages:
            st.page_link(page)
        st.markdown("<div style='height:8px'></div>", unsafe_allow_html=True)
        if st.button("🚪 Шығу", use_container_width=True):
            logout()
        st.divider()
        info = backend_info()
        color = "#22C55E" if info else "#EF4444"
        text = "API қосулы" if info else "API өшірулі"
        st.markdown(f"<span class='api-dot' style='background:{color}'></span>{text}<br>"
                    f"<span style='font-size:11px;opacity:.6'>{BASE_URL}</span>", unsafe_allow_html=True)
        if info and info.get("database"):
            st.markdown(f"<div style='font-size:12px;margin-top:6px'>🗄️ {info['database']}</div>",
                        unsafe_allow_html=True)
        st.markdown(f"<a href='{BASE_URL}/docs' target='_blank' style='font-size:13px'>📘 Swagger UI құжаттамасы</a>",
                    unsafe_allow_html=True)
        st.divider()
        st.caption("FastAPI · SQLModel · Streamlit · Docker  \n© 2026 · Қолданбалы АЖ курсы")


# ═══════════════════════════ 1. Басты бет (Дашборд) ═══════════════════════════
def page_dashboard() -> None:
    show_flash()
    user = st.session_state["user"]
    today = date.today()
    st.markdown(f"""<div class="hero"><div class="eyebrow">{HOTEL_NAME} · {today:%d.%m.%Y}</div>
        <h1>Сәлеметсіз бе, {escape(user['full_name'])}!</h1>
        <p>Бүгінгі қонақүй жағдайы: толу деңгейі, келетін қонақтар, түсім және нөмірлердің жүктемесі.</p></div>""",
                unsafe_allow_html=True)

    ok, s = api("GET", "/stats/summary")
    if not ok:
        return
    c1, c2, c3, c4 = st.columns(4)
    kpi(c1, "Толу деңгейі", f"{s['occupancy_percent']}%",
        f"{s['occupied_today']} / {s['rooms_total'] - s['rooms_maintenance']} нөмір бос емес", "📈")
    kpi(c2, "Белсенді брондау", s["bookings_active"], f"Барлығы: {s['bookings_total']}", "📅")
    kpi(c3, "Қонақтар", s["guests_total"], f"Бүгін келеді: {s['arrivals_today']}", "👥")
    kpi(c4, "Жалпы түсім", money(s["revenue_total"]), "Бас тартылғандарсыз", "💰")

    st.markdown("<div style='height:18px'></div>", unsafe_allow_html=True)
    g1, g2, g3 = st.columns([1, 1.1, 1.3])

    with g1:
        st.markdown("##### 🎯 Бүгінгі толу")
        fig = go.Figure(go.Indicator(
            mode="gauge+number", value=s["occupancy_percent"], number={"suffix": "%", "font": {"size": 40}},
            gauge={"axis": {"range": [0, 100]}, "bar": {"color": "#D4AF37"},
                   "steps": [{"range": [0, 50], "color": "#EEF2FF"}, {"range": [50, 80], "color": "#E0E7FF"},
                             {"range": [80, 100], "color": "#C7D2FE"}]}))
        fig.update_layout(height=260, margin=dict(l=35, r=35, t=30, b=10), paper_bgcolor="rgba(0,0,0,0)")
        st.plotly_chart(fig, use_container_width=True)

    with g2:
        st.markdown("##### 📌 Брондау мәртебелері")
        by_status = s["bookings_by_status"]
        if by_status:
            df = pd.DataFrame({"status": list(by_status.keys()), "count": list(by_status.values())})
            df["label"] = df["status"].map(lambda x: BOOKING_STATUS.get(x, x)[2:])
            fig = px.pie(df, names="label", values="count", hole=.6, color="status",
                         color_discrete_map={BOOKING_STATUS[k][2:]: v for k, v in STATUS_COLORS.items()})
            fig.update_traces(marker=dict(colors=[STATUS_COLORS[x] for x in df["status"]]), textinfo="value")
            fig.update_layout(height=260, margin=dict(l=0, r=0, t=10, b=0), paper_bgcolor="rgba(0,0,0,0)",
                              legend=dict(orientation="v", x=1, y=.5))
            st.plotly_chart(fig, use_container_width=True)

    with g3:
        st.markdown("##### 💎 Нөмір түрлері бойынша түсім")
        rev = s["revenue_by_room_type"]
        if rev:
            df = pd.DataFrame({"type": list(rev.keys()), "revenue": list(rev.values())}).sort_values("revenue")
            fig = px.bar(df, x="revenue", y="type", orientation="h", text=df["revenue"].map(money))
            fig.update_traces(marker_color="#1D3563", textposition="outside", cliponaxis=False)
            fig.update_layout(height=260, margin=dict(l=0, r=40, t=10, b=0), xaxis_title=None, yaxis_title=None,
                              paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)", xaxis_visible=False)
            st.plotly_chart(fig, use_container_width=True)

    ok, forecast = api("GET", "/stats/occupancy")
    if ok:
        st.subheader("Алдағы 14 күндегі жүктеме")
        frame = pd.DataFrame({
            "Күн": [fmt_date(row["date"])[:5] for row in forecast],
            "Брондалған нөмірлер": [row["occupied"] for row in forecast],
        })
        st.bar_chart(frame, x="Күн", y="Брондалған нөмірлер", color="#477960", height=230, sort=False)

    ok, bookings = api("GET", "/bookings/", params={
        "date_from": str(today), "date_to": str(today + timedelta(days=30)),
    })
    if not ok:
        return
    arrivals, departures = st.columns(2)
    for col, label, field in ((arrivals, "Бүгін келеді", "check_in"), (departures, "Бүгін кетеді", "check_out")):
        with col, st.container(border=True):
            st.subheader(label)
            today_items = [b for b in bookings if b[field] == str(today) and b["status"] != "cancelled"]
            if not today_items:
                st.caption("Бүгін тізім бос.")
            for booking in today_items:
                st.text(f"{booking['guest']['full_name']} · № {booking['room']['number']} · "
                        f"{BOOKING_STATUS[booking['status']]}")

    # Алдағы келулер
    st.markdown("##### 🛬 Жақын арадағы келулер")
    upcoming = sorted([b for b in bookings if b["status"] == "confirmed" and b["check_in"] >= str(today)],
                      key=lambda b: b["check_in"])[:5]
    if upcoming:
        cols = st.columns(len(upcoming))
        for col, b in zip(cols, upcoming):
            days = (date.fromisoformat(b["check_in"]) - today).days
            when = "бүгін" if days == 0 else f"{days} күннен кейін"
            kpi(col, fmt_date(b["check_in"]), f"№ {b['room']['number']}",
                f"{b['guest']['full_name']} · {when}", "🧳")
    else:
        st.caption("Жақын арада келетін қонақтар жоқ")


def page_calendar() -> None:
    page_header("🗓️", "Жүктеме күнтізбесі", "Әр нөмірдің бос және брондалған күндерін салыстырыңыз")
    left, right = st.columns(2)
    start = left.date_input("Кезеңнің басы", date.today(), format="DD.MM.YYYY")
    length = right.selectbox("Күн саны", [7, 14, 21], index=1)
    end = start + timedelta(days=length)
    days = [start + timedelta(days=i) for i in range(length)]
    ok_rooms, rooms = api("GET", "/rooms/")
    ok_bookings, bookings = api("GET", "/bookings/", params={"date_from": str(start), "date_to": str(end)})
    if not ok_rooms or not ok_bookings:
        return
    if not rooms:
        st.info("Тізімде нөмірлер жоқ.")
        return

    occupied = {}
    for booking in bookings:
        if booking["status"] in ("confirmed", "checked_in"):
            arrival, departure = map(date.fromisoformat, (booking["check_in"], booking["check_out"]))
            for day in days:
                if arrival <= day < departure:
                    occupied[booking["room_id"], day] = booking

    today = date.today()
    header = "".join(f'<th scope="col" class="{"today" if day == today else ""}">{day:%d.%m}</th>' for day in days)
    rows = []
    for room in sorted(rooms, key=lambda item: item["number"]):
        cells = []
        for day in days:
            booking = occupied.get((room["id"], day))
            if booking:
                label = escape(f'{booking["guest"]["full_name"]} · {BOOKING_STATUS[booking["status"]]}')
                cells.append(f'<td class="{booking["status"]}" title="{label}">#{booking["id"]}</td>')
            elif room["status"] == "maintenance":
                cells.append('<td class="maintenance" title="Жөндеуде">—</td>')
            else:
                cells.append('<td title="Бос">·</td>')
        number = escape(room["number"])
        rows.append(f'<tr><th scope="row">№ {number}</th>{"".join(cells)}</tr>')

    st.caption("Жасыл — расталды. Сарғыш — қонақ қоныстанды. Нүкте — бос. Сызықша — жөндеуде.")
    st.html(
        '<div class="calendar-scroll" tabindex="0" aria-label="Жүктеме күнтізбесі">'
        f'<table class="hotel-calendar"><thead><tr><th scope="col">Нөмір</th>{header}</tr></thead>'
        f'<tbody>{"".join(rows)}</tbody></table></div>'
    )
    st.caption("Ұяшықта брондау нөмірі көрсетіледі. Кету күні келесі қонаққа қолжетімді.")


# ═══════════════════════════ 2. Нөмірлер ═══════════════════════════
def room_cards(rooms: list, colors: dict, busy_today: set) -> None:
    cards = []
    for r in rooms:
        rt = r["room_type"]
        color = colors.get(rt["name"], "#334155")
        if r["status"] == "maintenance":
            badge = "<span class='badge b-warn'>🔧 Жөндеуде</span>"
        elif r["id"] in busy_today:
            badge = "<span class='badge b-busy'>🛌 Қазір бос емес</span>"
        else:
            badge = "<span class='badge b-ok'>✓ Бос</span>"
        cards.append(f"""
        <div class="room-card">
          <div class="room-top" style="background:linear-gradient(135deg,{color},{color}CC);">
            <div class="floor">{r['floor']}-қабат</div>
            <div class="type">{rt['name']}</div><div class="num">№ {r['number']}</div>
          </div>
          <div class="room-body">
            <div class="price">{money(rt['price_per_night'])} <span>/ түн</span></div>
            <div class="meta">👥 {rt['capacity']} қонаққа дейін</div>
            {badge}
          </div>
        </div>""")
    st.markdown(f"<div class='room-grid'>{''.join(cards)}</div>", unsafe_allow_html=True)


def page_rooms() -> None:
    show_flash()
    page_header("🛏️", "Нөмірлер", "Қонақүй нөмірлерінің каталогы, сүзгілер және бос нөмірлерді іздеу")
    _, types = api("GET", "/room-types/")
    colors = type_color_map(types)
    type_by_name = {t["name"]: t for t in types}

    tab_list, tab_add, tab_edit = st.tabs(["🗂️ Каталог", "➕ Нөмір қосу", "✏️ Өзгерту / Жою"])

    with tab_list:
        f1, f2, f3, f4 = st.columns([1, 1.2, 1, 1.6])
        search = f1.text_input("🔎 Нөмір бойынша іздеу", placeholder="мыс. 20")
        type_names = f2.multiselect("Нөмір түрі", list(type_by_name), placeholder="Барлығы")
        status = f3.selectbox("Мәртебе", ["Барлығы", "Бос", "Жөндеуде"])
        prices = [t["price_per_night"] for t in types] or [0]
        max_p = int(max(prices)) + 5000
        price_range = f4.slider("Түннің бағасы, ₸", 0, max_p, (0, max_p), step=1000)

        with st.expander("📅 Белгілі бір күндерге бос нөмір табу"):
            d1, d2, d3 = st.columns(3)
            use_dates = d3.toggle("Күндер бойынша сүзу")
            a_from = d1.date_input("Келу күні", date.today(), format="DD.MM.YYYY")
            a_to = d2.date_input("Кету күні", date.today() + timedelta(days=1), format="DD.MM.YYYY")

        params = {"min_price": price_range[0], "max_price": price_range[1]}
        if search:
            params["search"] = search
        if status != "Барлығы":
            params["status"] = "available" if status == "Бос" else "maintenance"
        if use_dates:
            params.update(available_from=str(a_from), available_to=str(a_to))
        _, rooms = api("GET", "/rooms/", params=params)
        if type_names:
            rooms = [r for r in rooms if r["room_type"]["name"] in type_names]

        today = date.today()
        _, cur = api("GET", "/bookings/", params={"date_from": str(today + timedelta(days=1)), "date_to": str(today)})
        busy_today = {b["room_id"] for b in cur if b["status"] in ("confirmed", "checked_in")
                      and b["check_in"] <= str(today) < b["check_out"]}

        st.caption(f"Табылды: **{len(rooms)}** нөмір")
        if rooms:
            room_cards(rooms, colors, busy_today)
        else:
            st.info("Сүзгілерге сәйкес нөмір табылмады", icon="🔍")

    with tab_add:
        if not types:
            st.warning("Алдымен «Нөмір түрлері» бетінде кемінде бір түр қосыңыз")
        else:
            with st.form("add_room", clear_on_submit=True):
                c1, c2, c3 = st.columns(3)
                number = c1.text_input("Нөмір *", placeholder="401")
                floor = c2.number_input("Қабат *", 1, 100, 1)
                rtype = c3.selectbox("Нөмір түрі *", list(type_by_name),
                                     format_func=lambda n: f"{n} · {money(type_by_name[n]['price_per_night'])}")
                rstatus = st.radio("Мәртебе", ["available", "maintenance"], format_func=ROOM_STATUS.get,
                                   horizontal=True)
                if st.form_submit_button("💾 Сақтау", type="primary"):
                    ok, data = api("POST", "/rooms/", json={"number": number.strip(), "floor": int(floor),
                                                            "room_type_id": type_by_name[rtype]["id"],
                                                            "status": rstatus})
                    if ok:
                        flash(f"№ {data['number']} нөмірі қосылды")
                        st.rerun()

    with tab_edit:
        _, all_rooms = api("GET", "/rooms/")
        if not all_rooms:
            st.info("Нөмірлер жоқ")
            return
        room = st.selectbox("Нөмірді таңдаңыз", all_rooms,
                            format_func=lambda r: f"№ {r['number']} · {r['room_type']['name']} · {r['floor']}-қабат")
        names = list(type_by_name)
        with st.form(f"edit_room_{room['id']}"):
            c1, c2, c3, c4 = st.columns(4)
            number = c1.text_input("Нөмір", room["number"])
            floor = c2.number_input("Қабат", 1, 100, room["floor"])
            rtype = c3.selectbox("Түрі", names, index=names.index(room["room_type"]["name"]))
            rstatus = c4.selectbox("Мәртебе", ["available", "maintenance"], format_func=ROOM_STATUS.get,
                                   index=0 if room["status"] == "available" else 1)
            if st.form_submit_button("💾 Өзгерістерді сақтау", type="primary"):
                ok, _ = api("PATCH", f"/rooms/{room['id']}", json={
                    "number": number.strip(), "floor": int(floor),
                    "room_type_id": type_by_name[rtype]["id"], "status": rstatus})
                if ok:
                    flash(f"№ {number} нөмірі жаңартылды")
                    st.rerun()
        with st.container(border=True):
            st.markdown("**🗑️ Нөмірді жою**")
            confirm = st.checkbox(f"Иә, № {room['number']} нөмірін жоюды растаймын", key=f"del_room_{room['id']}")
            if st.button("Жою", disabled=not confirm, key=f"btn_del_room_{room['id']}"):
                ok, data = api("DELETE", f"/rooms/{room['id']}")
                if ok:
                    flash(data["message"], "🗑️")
                    st.rerun()


# ═══════════════════════════ 3. Қонақтар ═══════════════════════════
def page_guests() -> None:
    show_flash()
    page_header("👤", "Қонақтар", "Қонақтар базасы: тіркеу, іздеу, деректерді өзгерту және брондау тарихы")
    tab_list, tab_add, tab_edit = st.tabs(["📋 Тізім", "➕ Қонақты тіркеу", "✏️ Өзгерту / Жою"])

    with tab_list:
        search = st.text_input("🔎 Іздеу", placeholder="Аты-жөні, email немесе телефон…",
                               help="Мәтін енгізілгенде кесте автоматты жаңарады")
        params = {"search": search} if search else None
        _, guests = api("GET", "/guests/", params=params)
        _, bookings = api("GET", "/bookings/")
        stats = {}
        for b in bookings:
            g = stats.setdefault(b["guest_id"], {"count": 0, "sum": 0})
            g["count"] += 1
            if b["status"] != "cancelled":
                g["sum"] += b["total_price"]
        if guests:
            df = pd.DataFrame([{
                "ID": g["id"], "Аты-жөні": g["full_name"], "Email": g["email"], "Телефон": g["phone"],
                "Құжат №": g["passport"], "Брондау саны": stats.get(g["id"], {}).get("count", 0),
                "Жалпы сома, ₸": stats.get(g["id"], {}).get("sum", 0),
                "Тіркелген күні": datetime.fromisoformat(g["created_at"].replace("Z", "")).date(),
            } for g in guests])
            st.dataframe(df, hide_index=True, use_container_width=True, column_config={
                "ID": st.column_config.NumberColumn(width="small"),
                "Брондау саны": st.column_config.ProgressColumn(min_value=0, max_value=max(5, df["Брондау саны"].max()),
                                                               format="%d"),
                "Жалпы сома, ₸": st.column_config.NumberColumn(format="%.0f ₸"),
                "Тіркелген күні": st.column_config.DateColumn(format="DD.MM.YYYY"),
            })
            st.caption(f"Барлығы: **{len(guests)}** қонақ")
        else:
            st.info("Қонақ табылмады", icon="🔍")

    with tab_add:
        with st.form("add_guest", clear_on_submit=True):
            c1, c2 = st.columns(2)
            full_name = c1.text_input("Аты-жөні *", placeholder="Ахметов Данияр")
            email = c2.text_input("Email *", placeholder="name@mail.kz")
            phone = c1.text_input("Телефон *", placeholder="+7 701 000 0000")
            passport = c2.text_input("Жеке куәлік / паспорт № *", placeholder="N12345678")
            if st.form_submit_button("💾 Тіркеу", type="primary"):
                ok, data = api("POST", "/guests/", json={"full_name": full_name.strip(), "email": email.strip(),
                                                         "phone": phone.strip(), "passport": passport.strip()})
                if ok:
                    flash(f"{data['full_name']} қонағы тіркелді")
                    st.rerun()

    with tab_edit:
        _, all_guests = api("GET", "/guests/")
        if not all_guests:
            st.info("Қонақтар жоқ")
            return
        guest = st.selectbox("Қонақты таңдаңыз", all_guests, format_func=lambda g: f"{g['full_name']} · {g['email']}")
        with st.form(f"edit_guest_{guest['id']}"):
            c1, c2 = st.columns(2)
            full_name = c1.text_input("Аты-жөні", guest["full_name"])
            email = c2.text_input("Email", guest["email"])
            phone = c1.text_input("Телефон", guest["phone"])
            passport = c2.text_input("Құжат №", guest["passport"])
            if st.form_submit_button("💾 Өзгерістерді сақтау", type="primary"):
                ok, _ = api("PATCH", f"/guests/{guest['id']}", json={
                    "full_name": full_name.strip(), "email": email.strip(),
                    "phone": phone.strip(), "passport": passport.strip()})
                if ok:
                    flash("Қонақ деректері жаңартылды")
                    st.rerun()

        _, history = api("GET", "/bookings/", params={"guest_id": guest["id"]})
        st.markdown(f"**🧾 {guest['full_name']} — брондау тарихы**")
        if history:
            st.dataframe(pd.DataFrame([{
                "№": b["id"], "Нөмір": f"№ {b['room']['number']} ({b['room']['room_type']['name']})",
                "Келу": fmt_date(b["check_in"]), "Кету": fmt_date(b["check_out"]),
                "Мәртебе": BOOKING_STATUS[b["status"]], "Сомасы": money(b["total_price"]),
            } for b in history]), hide_index=True, use_container_width=True)
        else:
            st.caption("Бұл қонақтың брондауы жоқ")

        with st.container(border=True):
            st.markdown("**🗑️ Қонақты жою**")
            confirm = st.checkbox(f"Иә, {guest['full_name']} қонағын жоюды растаймын", key=f"del_g_{guest['id']}")
            if st.button("Жою", disabled=not confirm, key=f"btn_del_g_{guest['id']}"):
                ok, data = api("DELETE", f"/guests/{guest['id']}")
                if ok:
                    flash(data["message"], "🗑️")
                    st.rerun()


# ═══════════════════════════ 4. Брондаулар ═══════════════════════════
def page_bookings() -> None:
    show_flash()
    page_header("📅", "Брондаулар", "Жаңа брондау жасау, сүзу, мәртебені өзгерту және жою")
    tab_list, tab_new, tab_manage = st.tabs(["📋 Барлық брондаулар", "➕ Жаңа брондау", "⚙️ Басқару"])

    with tab_list:
        f1, f2, f3, f4 = st.columns([1.4, 1.3, 1, 1])
        search = f1.text_input("🔎 Қонақ бойынша іздеу", placeholder="Аты-жөні…")
        statuses = f2.multiselect("Мәртебе", list(BOOKING_STATUS), format_func=BOOKING_STATUS.get,
                                  placeholder="Барлығы")
        date_from = f3.date_input("Кезең басы", None, format="DD.MM.YYYY")
        date_to = f4.date_input("Кезең соңы", None, format="DD.MM.YYYY")
        params = {}
        if search:
            params["search"] = search
        if date_from:
            params["date_from"] = str(date_from)
        if date_to:
            params["date_to"] = str(date_to)
        _, bookings = api("GET", "/bookings/", params=params)
        if statuses:
            bookings = [b for b in bookings if b["status"] in statuses]

        if bookings:
            df = pd.DataFrame([{
                "№": b["id"], "Қонақ": b["guest"]["full_name"],
                "Нөмір": f"№ {b['room']['number']}", "Түрі": b["room"]["room_type"]["name"],
                "Келу": date.fromisoformat(b["check_in"]), "Кету": date.fromisoformat(b["check_out"]),
                "Түн": (date.fromisoformat(b["check_out"]) - date.fromisoformat(b["check_in"])).days,
                "Адам": b["guests_count"], "Сомасы": b["total_price"],
                "Мәртебе": BOOKING_STATUS[b["status"]], "Пікір": b.get("comment") or "",
            } for b in bookings])
            st.dataframe(df, hide_index=True, use_container_width=True, height=min(460, 40 + 36 * len(df)),
                         column_config={
                             "№": st.column_config.NumberColumn(width="small"),
                             "Келу": st.column_config.DateColumn(format="DD.MM.YYYY"),
                             "Кету": st.column_config.DateColumn(format="DD.MM.YYYY"),
                             "Сомасы": st.column_config.NumberColumn(format="%.0f ₸"),
                         })
            active_sum = sum(b["total_price"] for b in bookings if b["status"] != "cancelled")
            st.caption(f"Табылды: **{len(bookings)}** брондау · Сомасы (бас тартылғандарсыз): **{money(active_sum)}**")
            export = df.copy()
            for column in ("Қонақ", "Түрі", "Пікір"):
                export[column] = export[column].map(
                    lambda value: "'" + value if value.lstrip().startswith(("=", "+", "-", "@")) else value
                )
            st.download_button("CSV жүктеп алу", export.to_csv(index=False, sep=";").encode("utf-8-sig"),
                               file_name="bookings.csv", mime="text/csv")
        else:
            st.info("Брондау табылмады", icon="🔍")

    with tab_new:
        _, guests = api("GET", "/guests/")
        if not guests:
            st.warning("Алдымен қонақты тіркеңіз («Қонақтар» беті)")
        else:
            st.markdown("**1️⃣ Күндер мен қонақтар саны**")
            c1, c2, c3 = st.columns(3)
            check_in = c1.date_input("Келу күні", date.today() + timedelta(days=1), min_value=date.today(),
                                     format="DD.MM.YYYY", key="nb_in")
            check_out = c2.date_input("Кету күні", check_in + timedelta(days=2), min_value=check_in + timedelta(days=1),
                                      format="DD.MM.YYYY", key="nb_out")
            count = c3.number_input("Қонақтар саны", 1, 10, 1, key="nb_cnt")

            nights = (check_out - check_in).days
            ok, free = api("GET", "/rooms/", params={"available_from": str(check_in), "available_to": str(check_out),
                                                     "min_capacity": int(count)})
            st.markdown(f"**2️⃣ Бос нөмірді таңдаңыз** — {check_in:%d.%m} → {check_out:%d.%m}, {nights} түн")
            if not free:
                st.warning("Таңдалған күндерге бос нөмір жоқ. Басқа күндерді немесе қонақ санын таңдаңыз.", icon="😔")
            else:
                room = st.radio("Бос нөмірлер", free, horizontal=True, label_visibility="collapsed",
                                format_func=lambda r: f"№ {r['number']} · {r['room_type']['name']} · "
                                                      f"{money(r['room_type']['price_per_night'])}")
                total = room["room_type"]["price_per_night"] * nights

                st.markdown("**3️⃣ Қонақ және растау**")
                c1, c2 = st.columns([1.4, 1])
                with c1:
                    guest = st.selectbox("Қонақ", guests, format_func=lambda g: f"{g['full_name']} · {g['phone']}")
                    comment = st.text_area("Пікір (міндетті емес)", max_chars=300, placeholder="Тілектер, ерекше өтініштер…")
                with c2:
                    st.markdown(f"""<div class="price-box">
                        <div style="color:#92400E;font-size:12px;text-transform:uppercase;letter-spacing:1px;font-weight:700">Төлеуге</div>
                        <div class="big">{money(total)}</div>
                        <div style="color:#64748B;font-size:13px">{money(room['room_type']['price_per_night'])} × {nights} түн<br>
                        № {room['number']} · {room['room_type']['name']} · {count} қонақ</div></div>""",
                                unsafe_allow_html=True)
                    st.markdown("<div style='height:10px'></div>", unsafe_allow_html=True)
                    if st.button("✅ Брондауды растау", type="primary", use_container_width=True):
                        ok, data = api("POST", "/bookings/", json={
                            "guest_id": guest["id"], "room_id": room["id"], "check_in": str(check_in),
                            "check_out": str(check_out), "guests_count": int(count),
                            "comment": comment.strip() or None})
                        if ok:
                            st.balloons()
                            flash(f"№{data['id']} брондау жасалды: {guest['full_name']}, № {room['number']}, "
                                  f"{money(data['total_price'])}", "🎉")
                            st.rerun()

    with tab_manage:
        _, all_b = api("GET", "/bookings/")
        if not all_b:
            st.info("Брондаулар жоқ")
            return
        b = st.selectbox("Брондауды таңдаңыз", all_b, format_func=lambda x: (
            f"№{x['id']} · {x['guest']['full_name']} · № {x['room']['number']} · "
            f"{fmt_date(x['check_in'])}–{fmt_date(x['check_out'])} · {BOOKING_STATUS[x['status']]}"))

        st.markdown("**Мәртебені жылдам өзгерту**")
        q1, q2, q3, q4 = st.columns(4)
        actions = [(q1, "checked_in", "🟢 Қоныстандыру"), (q2, "completed", "⚪ Шығару (аяқтау)"),
                   (q3, "cancelled", "🔴 Бас тарту"), (q4, "confirmed", "🔵 Қайта растау")]
        for col, new_status, label in actions:
            if col.button(label, use_container_width=True, disabled=b["status"] == new_status,
                          key=f"st_{new_status}_{b['id']}"):
                ok, _ = api("PATCH", f"/bookings/{b['id']}", json={"status": new_status})
                if ok:
                    flash(f"№{b['id']} брондау мәртебесі: {BOOKING_STATUS[new_status]}")
                    st.rerun()

        with st.form(f"edit_b_{b['id']}"):
            st.markdown("**Күндерді / мәліметтерді өзгерту** — баға автоматты қайта есептеледі")
            c1, c2, c3 = st.columns(3)
            new_in = c1.date_input("Келу күні", date.fromisoformat(b["check_in"]), format="DD.MM.YYYY")
            new_out = c2.date_input("Кету күні", date.fromisoformat(b["check_out"]), format="DD.MM.YYYY")
            new_cnt = c3.number_input("Қонақтар саны", 1, 10, b["guests_count"])
            new_comment = st.text_input("Пікір", b.get("comment") or "")
            if st.form_submit_button("💾 Сақтау", type="primary"):
                payload = {"comment": new_comment.strip() or None}
                if str(new_in) != b["check_in"]:
                    payload["check_in"] = str(new_in)
                if str(new_out) != b["check_out"]:
                    payload["check_out"] = str(new_out)
                if new_cnt != b["guests_count"]:
                    payload["guests_count"] = int(new_cnt)
                ok, data = api("PATCH", f"/bookings/{b['id']}", json=payload)
                if ok:
                    flash(f"№{b['id']} брондау жаңартылды. Жаңа сома: {money(data['total_price'])}")
                    st.rerun()

        with st.container(border=True):
            st.markdown("**🗑️ Брондауды жою**")
            confirm = st.checkbox(f"Иә, №{b['id']} брондауды біржола жоюды растаймын", key=f"del_b_{b['id']}")
            if st.button("Жою", disabled=not confirm, key=f"btn_del_b_{b['id']}"):
                ok, data = api("DELETE", f"/bookings/{b['id']}")
                if ok:
                    flash(data["message"], "🗑️")
                    st.rerun()


# ═══════════════════════════ 5. Нөмір түрлері ═══════════════════════════
def page_room_types() -> None:
    show_flash()
    page_header("🏷️", "Нөмір түрлері", "Санаттар, бағалар және сыйымдылық")
    _, types = api("GET", "/room-types/")
    _, rooms = api("GET", "/rooms/")
    colors = type_color_map(types)

    if types:
        cols = st.columns(min(4, len(types)))
        for i, t in enumerate(types):
            n_rooms = sum(1 for r in rooms if r["room_type_id"] == t["id"])
            c = colors[t["name"]]
            cols[i % len(cols)].markdown(f"""
            <div class="type-card" style="background:linear-gradient(150deg,{c},{c}BB);margin-bottom:16px">
              <div class="t">{t['name']}</div><div class="d">{t.get('description') or ''}</div>
              <div class="p">{money(t['price_per_night'])}<span style="font-size:13px;font-weight:500"> / түн</span></div>
              <div class="c">👥 {t['capacity']} қонаққа дейін · 🛏️ {n_rooms} нөмір</div>
            </div>""", unsafe_allow_html=True)

    tab_add, tab_edit = st.tabs(["➕ Жаңа түр", "✏️ Өзгерту / Жою"])
    with tab_add:
        with st.form("add_type", clear_on_submit=True):
            c1, c2, c3 = st.columns([1.2, 1, 1])
            name = c1.text_input("Атауы *", placeholder="Presidential")
            price = c2.number_input("Түннің бағасы, ₸ *", min_value=0, value=30000, step=1000)
            cap = c3.number_input("Сыйымдылық *", 1, 10, 2)
            desc = st.text_area("Сипаттамасы", max_chars=500)
            if st.form_submit_button("💾 Сақтау", type="primary"):
                ok, data = api("POST", "/room-types/", json={"name": name.strip(), "price_per_night": price,
                                                             "capacity": int(cap), "description": desc.strip() or None})
                if ok:
                    flash(f"«{data['name']}» түрі қосылды")
                    st.rerun()

    with tab_edit:
        if not types:
            st.info("Түрлер жоқ")
            return
        t = st.selectbox("Түрді таңдаңыз", types, format_func=lambda x: f"{x['name']} · {money(x['price_per_night'])}")
        with st.form(f"edit_type_{t['id']}"):
            c1, c2, c3 = st.columns([1.2, 1, 1])
            name = c1.text_input("Атауы", t["name"])
            price = c2.number_input("Түннің бағасы, ₸", min_value=0, value=int(t["price_per_night"]), step=1000)
            cap = c3.number_input("Сыйымдылық", 1, 10, t["capacity"])
            desc = st.text_area("Сипаттамасы", t.get("description") or "", max_chars=500)
            if st.form_submit_button("💾 Өзгерістерді сақтау", type="primary"):
                ok, _ = api("PATCH", f"/room-types/{t['id']}", json={
                    "name": name.strip(), "price_per_night": price, "capacity": int(cap),
                    "description": desc.strip() or None})
                if ok:
                    flash(f"«{name}» түрі жаңартылды")
                    st.rerun()
        with st.container(border=True):
            st.markdown("**🗑️ Түрді жою**")
            confirm = st.checkbox(f"Иә, «{t['name']}» түрін жоюды растаймын", key=f"del_t_{t['id']}")
            if st.button("Жою", disabled=not confirm, key=f"btn_del_t_{t['id']}"):
                ok, data = api("DELETE", f"/room-types/{t['id']}")
                if ok:
                    flash(data["message"], "🗑️")
                    st.rerun()


# ═══════════════════════════ 6. Жүйе туралы ═══════════════════════════
def page_about() -> None:
    page_header("ℹ️", "Жүйе туралы", "Архитектура, технологиялар және дерекқор құрылымы")
    c1, c2 = st.columns([1.1, 1])
    with c1:
        st.markdown("""
#### 🏨 «Қонақүйді брондау» ақпараттық жүйесі
Жүйе қонақүй ресепшенінің жұмысын автоматтандырады: қонақтарды тіркеу, нөмірлер мен
олардың түрлерін басқару, бос нөмірлерді іздеу, брондау жасау және құнын автоматты есептеу.

**Бизнес-ережелер:**
- бір нөмірді қиылысатын күндерге екі рет брондауға болмайды (`409 Conflict`);
- кету күні келу күнінен кейін болуы керек, келу күні өткен күн бола алмайды;
- қонақтар саны нөмір түрінің сыйымдылығынан аспауы керек;
- брондау құны = түннің бағасы × түн саны (серверде есептеледі);
- брондауы бар қонақты, нөмірді немесе нөмірлері бар түрді жоюға болмайды.

**Технологиялар:** Python 3.11 · FastAPI · SQLModel (SQLAlchemy) · SQL Server / SQLite · Streamlit ·
Plotly · JWT · Docker Compose · pytest
""")
    with c2:
        st.markdown("#### 🧩 Клиент-сервер архитектурасы")
        st.graphviz_chart("""
        digraph {
          rankdir=LR; bgcolor="transparent";
          node [shape=box, style="rounded,filled", fontname="Helvetica", fontsize=11, color="#1D3563"];
          ui [label="Streamlit UI\\n:8501", fillcolor="#FDF0C8"];
          api [label="FastAPI\\n:8000", fillcolor="#DBEAFE"];
          db [label="SQL Server\\nHotelBookingDB\\n(немесе SQLite)", shape=cylinder, fillcolor="#DCFCE7"];
          ui -> api [label=" HTTP / JSON\\n(requests)", fontsize=9];
          api -> db [label=" SQLModel\\nORM", fontsize=9];
        }""")
        st.markdown("#### 🗄️ Дерекқор кестелері")
        st.graphviz_chart("""
        digraph {
          rankdir=LR; bgcolor="transparent";
          node [shape=box, style="rounded,filled", fillcolor="#FFFFFF", fontname="Helvetica", fontsize=11, color="#1D3563"];
          room_types -> rooms [label="1:N", fontsize=9];
          rooms -> bookings [label="1:N", fontsize=9];
          guests -> bookings [label="1:N", fontsize=9];
          users;
        }""")


# ═══════════════════════════ Маршрутизация ═══════════════════════════
if "token" not in st.session_state:
    st.markdown("<style>[data-testid='stSidebar']{display:none}</style>", unsafe_allow_html=True)
    auth_page()
else:
    pages = [
        st.Page(page_dashboard, title="Басты бет", icon=":material/dashboard:", url_path="dashboard", default=True),
        st.Page(page_calendar, title="Күнтізбе", icon=":material/calendar_month:", url_path="calendar"),
        st.Page(page_bookings, title="Брондаулар", icon=":material/event_available:", url_path="bookings"),
        st.Page(page_rooms, title="Нөмірлер", icon=":material/bed:", url_path="rooms"),
        st.Page(page_guests, title="Қонақтар", icon=":material/group:", url_path="guests"),
        st.Page(page_room_types, title="Нөмір түрлері", icon=":material/category:", url_path="room-types"),
        st.Page(page_about, title="Жүйе туралы", icon=":material/info:", url_path="about"),
    ]
    current = st.navigation(pages, position="hidden")
    sidebar(pages)
    current.run()
