
import streamlit as st
import requests
import os
from datetime import date

st.set_page_config(
    page_title="ProdigeAibetbot",
    page_icon="⚽",
    layout="wide"
)

API_KEY = st.secrets.get(
    "API_FOOTBALL_KEY",
    os.getenv("API_FOOTBALL_KEY", "")
)

API_URL = "https://v3.football.api-sports.io"
HEADERS = {"x-apisports-key": API_KEY}

st.title("⚽ ProdigeAibetbot")
st.subheader("L'intelligence artificielle au service du football")

if not API_KEY:
    st.error("Clé API Football manquante dans les Secrets.")
    st.stop()

# MÉMOIRE
if "matches" not in st.session_state:
    st.session_state.matches = []

if "selected_fixture" not in st.session_state:
    st.session_state.selected_fixture = None

if "leagues" not in st.session_state:
    st.session_state.leagues = []

# CHOIX DE LA DATE
selected_date = st.date_input(
    "📅 Choisir la date",
    value=date.today()
)

# CHARGER LES CHAMPIONNATS
if st.button("🌍 CHARGER LES CHAMPIONNATS"):
    with st.spinner("Chargement des championnats..."):
        try:
            response = requests.get(
                f"{API_URL}/leagues",
                headers=HEADERS,
                params={"current": "true"},
                timeout=30
            )

            if response.status_code == 200:
                st.session_state.leagues = response.json().get(
                    "response", []
                )
                st.success("Championnats chargés !")
            else:
                st.error("Erreur de chargement des championnats.")
        except requests.exceptions.RequestException:
            st.error("Problème de connexion.")

# LISTE DES CHAMPIONNATS
league_options = {"Tous les championnats": 0}

for league in st.session_state.leagues:
    item = league["league"]
    country = league["country"]["name"]
    label = f'{item["name"]} - {country}'
    league_options[label] = item["id"]

selected_league = st.selectbox(
    "🏆 Rechercher par championnat",
    list(league_options.keys())
)

# RECHERCHE DES MATCHS
if st.button("🔍 RECHERCHER LES MATCHS"):
    params = {
        "date": selected_date.strftime("%Y-%m-%d")
    }

    league_id = league_options[selected_league]

    if league_id != 0:
        params["league"] = league_id

    with st.spinner("Recherche des matchs..."):
        try:
            response = requests.get(
                f"{API_URL}/fixtures",
                headers=HEADERS,
                params=params,
                timeout=30
            )

            if response.status_code == 200:
                st.session_state.matches = response.json().get(
                    "response", []
                )
                st.session_state.selected_fixture = None
            else:
                st.error("Erreur API.")
                st.write(response.text)

        except requests.exceptions.RequestException:
            st.error("Impossible de contacter l'API.")

# AFFICHAGE DES MATCHS
if st.session_state.matches:
    st.success(
        f"{len(st.session_state.matches)} matchs trouvés !"
    )

    for match in st.session_state.matches:
        home = match["teams"]["home"]["name"]
        away = match["teams"]["away"]["name"]
        league = match["league"]["name"]
        country = match["league"]["country"]
        kickoff = match["fixture"]["date"]
        fixture_id = match["fixture"]["id"]

        with st.expander(f"⚽ {home} vs {away}"):
            st.write(f"🏆 {league} - {country}")
            st.write(f"🕒 Coup d'envoi : {kickoff}")

            if st.button(
                "📊 Voir les statistiques",
                key=f"stats_{fixture_id}"
            ):
                st.session_state.selected_fixture = fixture_id

# STATISTIQUES
if st.session_state.selected_fixture:
    st.divider()
    st.subheader("📊 Statistiques du match")

    try:
        with st.spinner("Chargement des statistiques..."):
            response = requests.get(
                f"{API_URL}/fixtures/statistics",
                headers=HEADERS,
                params={
                    "fixture": st.session_state.selected_fixture
                },
                timeout=30
            )

        if response.status_code == 200:
            statistics = response.json().get("response", [])

            if statistics:
                for team in statistics:
                    st.markdown(
                        f'### ⚽ {team["team"]["name"]}'
                    )

                    for stat in team.get("statistics", []):
                        st.write(
                            f'{stat["type"]} : {stat["value"]}'
                        )
            else:
                st.info(
                    "Les statistiques ne sont pas encore disponibles."
                )
        else:
            st.error("Erreur lors du chargement des statistiques.")

    except requests.exceptions.RequestException:
        st.error("Erreur de connexion.")

st.divider()
st.subheader("🤖 Notre objectif")

st.write("""
ProdigeAibetbot analyse :

- La forme récente des équipes.
- Les confrontations directes.
- Les statistiques offensives et défensives.
- Les performances à domicile et à l'extérieur.
- Les marchés de paris.
- Les probabilités estimées.
- Les risques liés aux pronostics.
""")

st.warning(
    "Les pronostics sont des estimations statistiques, "
    "jamais des garanties de gain."
)

st.caption("© 2026 ProdigeAibetbot")
            
