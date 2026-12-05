
import os
from datetime import date, datetime

import requests
import streamlit as st

# ============================================================
# PRODIGE AIBETBOT — Premium UI
# Palette: noir profond / or / bleu électrique
# ============================================================

st.set_page_config(
    page_title="PRODIGE AIBETBOT",
    page_icon="⚽",
    layout="wide",
    initial_sidebar_state="expanded",
)

API_URL = "https://v3.football.api-sports.io"
API_KEY = st.secrets.get("API_FOOTBALL_KEY", os.getenv("API_FOOTBALL_KEY", ""))
GEMINI_KEY = st.secrets.get("GEMINI_API_KEY", os.getenv("GEMINI_API_KEY", ""))

GOLD = "#D9AD55"
BLUE = "#247BFF"

# ------------------------- STYLE -----------------------------
st.markdown(
    """
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800;900&display=swap');
    :root { --gold:#D9AD55; --blue:#247BFF; --bg:#080B12; --panel:#111827; }
    html, body, [class*="css"] { font-family: Inter, sans-serif; }
    .stApp { background:
      radial-gradient(circle at 80% 0%, rgba(36,123,255,.13), transparent 28%),
      radial-gradient(circle at 10% 10%, rgba(217,173,85,.08), transparent 25%),
      #080B12; color:#F5F7FB; }
    [data-testid="stHeader"] { background:rgba(8,11,18,.88); }
    [data-testid="stSidebar"] { background:linear-gradient(180deg,#101827,#080B12); border-right:1px solid rgba(217,173,85,.22); }
    [data-testid="stSidebar"] * { color:#F5F7FB; }
    h1,h2,h3 { letter-spacing:-.04em; }
    .brand-kicker { color:var(--gold); font-size:.72rem; font-weight:800; letter-spacing:.22em; }
    .hero { padding:30px 30px 26px; border:1px solid rgba(217,173,85,.38);
      border-radius:24px; background:linear-gradient(120deg,rgba(18,25,40,.98),rgba(7,12,24,.94));
      box-shadow:0 18px 55px rgba(0,0,0,.28); position:relative; overflow:hidden; }
    .hero:after { content:""; position:absolute; width:250px;height:250px;right:-75px;top:-100px;
      border-radius:50%; border:1px solid rgba(36,123,255,.35);
      box-shadow:0 0 0 22px rgba(36,123,255,.035),0 0 0 48px rgba(217,173,85,.025); }
    .hero-title { font-size:clamp(2rem,5vw,3.6rem); line-height:1.02; font-weight:900; margin:8px 0; }
    .gold { color:var(--gold); }
    .muted { color:#9BA8BC; }
    .metric-card,.match-card,.feature-card { background:linear-gradient(145deg,#151E2E,#0D1421);
      border:1px solid rgba(255,255,255,.08); border-radius:18px; padding:18px; }
    .metric-label { color:#9BA8BC; font-size:.78rem; font-weight:700; text-transform:uppercase; letter-spacing:.08em; }
    .metric-value { font-size:1.7rem; font-weight:900; margin-top:6px; }
    .section-title { font-weight:850; font-size:1.25rem; margin:12px 0 4px; }
    .pill { display:inline-block; padding:5px 10px; border-radius:999px; font-size:.72rem;
      color:#DCE8FF; background:rgba(36,123,255,.14); border:1px solid rgba(36,123,255,.3); }
    .gold-line { height:2px; background:linear-gradient(90deg,var(--gold),transparent); margin:14px 0 20px; }
    .team-name { font-size:1rem; font-weight:800; }
    .vs { color:var(--gold); font-size:.75rem; font-weight:900; letter-spacing:.15em; }
    .stButton>button { border-radius:12px; border:1px solid rgba(217,173,85,.55);
      background:linear-gradient(100deg,#B98A37,#E4C477); color:#10131A; font-weight:850;
      min-height:2.7rem; transition:all .2s ease; }
    .stButton>button:hover { border-color:#fff; box-shadow:0 0 22px rgba(217,173,85,.22); transform:translateY(-1px); color:#080B12; }
    div[data-baseweb="select"]>div, .stTextInput input, .stDateInput input {
      background:#111827!important; color:#F5F7FB!important; border-color:#28364D!important; border-radius:10px!important; }
    .stRadio label { color:#DCE3EF!important; }
    footer { visibility:hidden; }
    #MainMenu { visibility:hidden; }
    @keyframes rise { from {opacity:0; transform:translateY(9px)} to {opacity:1;transform:translateY(0)} }
    .hero,.metric-card,.match-card,.feature-card { animation:rise .55s ease both; }
    </style>
    """,
    unsafe_allow_html=True,
)

# ------------------------- HELPERS ---------------------------
def football_get(endpoint, params=None):
    if not API_KEY:
        return None, "Clé API Football absente des Secrets."
    try:
        response = requests.get(
            f"{API_URL}/{endpoint}",
            headers={"x-apisports-key": API_KEY},
            params=params or {},
            timeout=25,
        )
        try:
            payload = response.json()
        except ValueError:
            payload = {}

        if response.status_code in (401, 403):
            return None, f"Accès refusé par API-Football (HTTP {response.status_code})."
        if isinstance(payload, dict) and payload.get("errors"):
            errors = payload["errors"]
            if isinstance(errors, dict) and errors.get("access"):
                return None, str(errors["access"])
            return None, str(errors)
        if response.status_code != 200:
            return None, f"Erreur API-Football : HTTP {response.status_code}."
        return payload.get("response", []), None
    except requests.exceptions.RequestException as exc:
        return None, f"Connexion impossible : {exc}"


def render_team_logo(url, width=42):
    if url:
        st.markdown(
            f'<img src="{url}" width="{width}" style="object-fit:contain;max-height:48px;">',
            unsafe_allow_html=True,
        )
    else:
        st.markdown("⚽")


def match_label(match):
    home = match.get("teams", {}).get("home", {}).get("name", "Équipe domicile")
    away = match.get("teams", {}).get("away", {}).get("name", "Équipe extérieure")
    return f"{home}  —  {away}"


def show_match(match):
    fixture = match.get("fixture", {})
    league = match.get("league", {})
    teams = match.get("teams", {})
    home = teams.get("home", {})
    away = teams.get("away", {})
    status = fixture.get("status", {}).get("short", "NS")
    kickoff = fixture.get("date", "")
    try:
        kickoff = datetime.fromisoformat(kickoff.replace("Z", "+00:00")).strftime("%d/%m • %H:%M UTC")
    except Exception:
        pass
    score_home = match.get("goals", {}).get("home")
    score_away = match.get("goals", {}).get("away")
    score = f"{score_home if score_home is not None else '-'} : {score_away if score_away is not None else '-'}"

    with st.container():
        st.markdown('<div class="match-card">', unsafe_allow_html=True)
        c1, c2, c3, c4, c5 = st.columns([1, 2.4, 1, 2.4, 1])
        with c1:
            render_team_logo(home.get("logo"))
        with c2:
            st.markdown(f'<div class="team-name">{home.get("name","Domicile")}</div>', unsafe_allow_html=True)
        with c3:
            st.markdown(f'<div class="vs">{score if status != "NS" else "VS"}</div>', unsafe_allow_html=True)
        with c4:
            st.markdown(f'<div class="team-name">{away.get("name","Extérieur")}</div>', unsafe_allow_html=True)
        with c5:
            render_team_logo(away.get("logo"))
        st.caption(f"🏆 {league.get('name','Compétition')}  ·  {kickoff}  ·  {status}")
        st.markdown("</div>", unsafe_allow_html=True)
        return st.button("Ouvrir l'analyse", key=f"open_{fixture.get('id')}", use_container_width=True)


# ------------------------- SIDEBAR ---------------------------
with st.sidebar:
    st.markdown(f"<div style='text-align:center;font-size:2.6rem;color:{GOLD}'>♛</div>", unsafe_allow_html=True)
    st.markdown("<div style='text-align:center;font-weight:900;font-size:1.1rem'>PRODIGE <span style='color:#D9AD55'>AI</span>BETBOT</div>", unsafe_allow_html=True)
    st.markdown("<div style='text-align:center;color:#93A4BC;font-size:.68rem;letter-spacing:.18em'>FOOTBALL INTELLIGENCE</div>", unsafe_allow_html=True)
    st.markdown("---")
    page = st.radio(
        "NAVIGATION",
        ["Accueil", "Matchs", "Prodige AI", "Statistiques", "Favoris", "Paramètres"],
        label_visibility="collapsed",
    )
    st.markdown("---")
    st.caption("PRÉDIRE. ANALYSER. DOMINER.")
    st.caption("© 2026 ProdigeAIBetBot")

# ------------------------- HERO ------------------------------
st.markdown(
    """
    <div class="hero">
      <div class="brand-kicker">FOOTBALL INTELLIGENCE PLATFORM</div>
      <div class="hero-title">PRODIGE <span class="gold">AI</span>BETBOT</div>
      <div style="font-size:1.08rem;font-weight:650">Prédire. Analyser. Dominer.</div>
      <p class="muted" style="max-width:650px;margin-top:12px">
        Une lecture plus intelligente du football : données, tendances et analyses réunies dans un seul espace.
      </p>
      <span class="pill">✦ ÉDITION PREMIUM</span>
    </div>
    """,
    unsafe_allow_html=True,
)

st.write("")

if page == "Accueil":
    st.markdown('<div class="section-title">Votre centre de contrôle</div>', unsafe_allow_html=True)
    st.markdown('<div class="gold-line"></div>', unsafe_allow_html=True)
    a, b, c = st.columns(3)
    for col, label, value, desc in [
        (a, "INTELLIGENCE", "PRODIGE AI", "Analyses assistées par IA"),
        (b, "COMPÉTITIONS", "MONDE", "Championnats à suivre"),
        (c, "MODE", "ANALYSE", "Aucune garantie de résultat"),
    ]:
        with col:
            st.markdown(
                f'<div class="metric-card"><div class="metric-label">{label}</div>'
                f'<div class="metric-value">{value}</div><div class="muted">{desc}</div></div>',
                unsafe_allow_html=True,
            )
    st.write("")
    left, right = st.columns([1.35, 1])
    with left:
        st.markdown('<div class="section-title">⭐ Matchs à la une</div>', unsafe_allow_html=True)
        st.markdown('<div class="feature-card"><b>Votre prochain rendez-vous football</b><p class="muted">Ouvrez Matchs pour charger les rencontres du jour depuis la source de données.</p></div>', unsafe_allow_html=True)
        if st.button("Explorer les matchs", use_container_width=True):
            st.session_state["go_matches"] = True
            st.rerun()
    with right:
        st.markdown('<div class="section-title">Le laboratoire IA</div>', unsafe_allow_html=True)
        st.markdown('<div class="feature-card"><div style="font-size:2rem;color:#247BFF">◈</div><b>Une analyse, pas une promesse</b><p class="muted">Les probabilités restent des estimations. Aucun pronostic n’est certain.</p></div>', unsafe_allow_html=True)

elif page == "Matchs":
    st.markdown('<div class="section-title">Calendrier des rencontres</div>', unsafe_allow_html=True)
    st.markdown('<div class="gold-line"></div>', unsafe_allow_html=True)
    selected_date = st.date_input("Date des matchs", value=date.today())
    league_filter = st.text_input("Filtrer par championnat (facultatif)", placeholder="Ex. Premier League, Ligue 1...")
    if st.button("Charger les rencontres", type="primary", use_container_width=True):
        with st.spinner("Récupération des rencontres..."):
            data, error = football_get("fixtures", {"date": selected_date.isoformat()})
        if error:
            st.error(error)
            if "suspended" in error.lower():
                st.warning("L'accès à API-Football est suspendu. L'interface reste disponible, mais les rencontres réelles ne peuvent pas être chargées avant réactivation du compte.")
        else:
            if league_filter.strip():
                data = [m for m in data if league_filter.lower() in m.get("league", {}).get("name", "").lower()]
            st.session_state["fixtures"] = data
            st.session_state["fixtures_date"] = selected_date.isoformat()

    fixtures = st.session_state.get("fixtures", [])
    if fixtures:
        st.success(f"{len(fixtures)} rencontre(s) chargée(s).")
        for match in fixtures:
            show_match(match)
    else:
        st.info("Aucune rencontre chargée pour le moment. Choisissez une date puis appuyez sur « Charger les rencontres ».")

elif page == "Prodige AI":
    st.markdown('<div class="section-title">Le laboratoire Prodige AI</div>', unsafe_allow_html=True)
    st.markdown('<div class="gold-line"></div>', unsafe_allow_html=True)
    st.markdown(
        '<div class="feature-card"><div style="font-size:2.2rem;color:#247BFF">✦</div>'
        '<h3>Une intelligence au service de l’analyse</h3>'
        '<p class="muted">Cette rubrique accueillera les analyses de forme, les tendances de buts, le 1X2, le BTTS et les probabilités estimées.</p></div>',
        unsafe_allow_html=True,
    )
    st.warning("Les analyses automatiques complètes seront activées avec les données de matchs disponibles. Nous ne fabriquons pas de pronostics sans données fiables.")

elif page == "Statistiques":
    st.markdown('<div class="section-title">Centre des statistiques</div>', unsafe_allow_html=True)
    st.markdown('<div class="gold-line"></div>', unsafe_allow_html=True)
    st.info("Les statistiques détaillées nécessitent un identifiant de match et des données disponibles auprès du fournisseur football.")
    st.markdown("**Données prévues :** possession, tirs, tirs cadrés, corners, fautes, cartons, forme récente et confrontations directes.")

elif page == "Favoris":
    st.markdown('<div class="section-title">Vos favoris</div>', unsafe_allow_html=True)
    st.markdown('<div class="gold-line"></div>', unsafe_allow_html=True)
    st.info("L'espace favoris sera activé dans une prochaine étape : équipes, championnats et matchs suivis.")

elif page == "Paramètres":
    st.markdown("<div class=\"section-title\">Paramètres de l’expérience</div>", unsafe_allow_html=True)
    st.markdown('<div class="gold-line"></div>', unsafe_allow_html=True)
    st.markdown("**Identité visuelle**")
    st.write("Noir profond · Or premium · Bleu électrique")
    st.markdown("**Signature**")
    st.write("Prédire. Analyser. Dominer.")
    st.markdown("**Connexion des services**")
    st.write(f"API-Football : {'Clé configurée' if API_KEY else 'Clé absente'}")
    st.write(f"Gemini : {'Clé configurée' if GEMINI_KEY else 'Clé absente'}")
    st.caption("Ne partagez jamais vos clés API dans le code public ou dans une capture d'écran.")

st.markdown("---")
st.markdown(
    "<div style='text-align:center;color:#7F8CA3;font-size:.75rem'>"
    "PRODIGE AIBETBOT · PRÉDIRE. ANALYSER. DOMINER.<br>"
    "Les analyses et probabilités sont indicatives, jamais des garanties de gain."
    "</div>",
    unsafe_allow_html=True,
)
