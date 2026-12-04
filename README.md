import streamlit as st
import requests
import pandas as pd

CONFIGURATION

st.set_page_config(
page_title="ProdigeAibetbot",
page_icon="⚽",
layout="wide"
)

st.title("⚽ PRODIGEAIBETBOT")
st.subheader("Ton assistant intelligent d'analyse football")

st.info("Analyse les matchs, les statistiques et les probabilités avant de parier.")

API FOOTBALL

API_KEY = st.secrets.get("API_FOOTBALL_KEY", "")

headers = {
"x-apisports-key": API_KEY
}

RECHERCHE DES MATCHS

st.header("📊 Matchs du jour")

if st.button("🔍 Rechercher les matchs"):
if not API_KEY:
st.error("Clé API manquante. Configure-la dans les Secrets.")
else:
try:
response = requests.get(
"https://v3.football.api-sports.io/fixtures",
headers=headers,
params={"date": pd.Timestamp.today().strftime("%Y-%m-%d")},
timeout=20
)

        data = response.json()

        if data.get("errors"):
            st.error(f"Erreur API : {data['errors']}")
        else:
            matches = data.get("response", [])

            if not matches:
                st.warning("Aucun match trouvé pour aujourd'hui.")
            else:
                for match in matches:
                    home = match["teams"]["home"]["name"]
                    away = match["teams"]["away"]["name"]
                    league = match["league"]["name"]
                    status = match["fixture"]["status"]["long"]

                    with st.expander(f"{home} VS {away}"):
                        st.write("🏆 Championnat :", league)
                        st.write("📌 Statut :", status)
                        st.write("📅 Date :", match["fixture"]["date"])

    except Exception as e:
        st.error(f"Erreur de connexion : {e}")

ANALYSE PERSONNALISÉE

st.header("🧠 Analyse d'un match")

home_team = st.text_input("Équipe à domicile")
away_team = st.text_input("Équipe à l'extérieur")

if st.button("Analyser le match"):
if home_team and away_team:
st.write(f"⚽ {home_team} VS {away_team}")
st.warning(
"Cette version affiche les matchs. "
"L'analyse prédictive avancée sera ajoutée dans la prochaine étape."
)
else:
st.warning("Entre les noms des deux équipes.")

st.divider()

st.caption(
"ProdigeAibetbot © 2026 | "
"Les probabilités ne garantissent jamais un résultat."
)
