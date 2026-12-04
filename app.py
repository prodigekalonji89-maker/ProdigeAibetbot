import streamlit as st
import requests
import os
from datetime import date

# CONFIGURATION
st.set_page_config(
    page_title="ProdigeAibetbot",
    page_icon="⚽",
    layout="wide"
)

API_KEY = os.getenv("API_FOOTBALL_KEY")
API_URL = "https://v3.football.api-sports.io"

st.title("⚽ ProdigeAibetbot")
st.subheader("L'intelligence artificielle au service de l'analyse footballistique")

st.info("Analyse des matchs, statistiques, formes des équipes et pronostics.")

if not API_KEY:
    st.error("Clé API Football manquante. Configure API_FOOTBALL_KEY dans les Secrets.")
    st.stop()

headers = {
    "x-apisports-key": API_KEY
}

# DATE DES MATCHS
selected_date = st.date_input("Choisir la date des matchs", date.today())

if st.button("🔍 ANALYSER LES MATCHS"):
    with st.spinner("Recherche des matchs en cours..."):

        try:
            response = requests.get(
                f"{API_URL}/fixtures",
                headers=headers,
                params={"date": selected_date.strftime("%Y-%m-%d")},
                timeout=20
            )

            data = response.json()

            if response.status_code != 200:
                st.error("Erreur lors de la connexion à l'API.")
                st.stop()

            matches = data.get("response", [])

            if not matches:
                st.warning("Aucun match trouvé pour cette date.")
            else:
                st.success(f"{len(matches)} matchs trouvés !")

                for match in matches:
                    home = match["teams"]["home"]["name"]
                    away = match["teams"]["away"]["name"]
                    league = match["league"]["name"]
                    kickoff = match["fixture"]["date"]

                    with st.expander(f"⚽ {home} vs {away}"):

                        st.write(f"🏆 Championnat : {league}")
                        st.write(f"🕒 Coup d'envoi : {kickoff}")

                        fixture_id = match["fixture"]["id"]

                        if st.button(
                            "Voir les statistiques",
                            key=f"stats_{fixture_id}"
                        ):
                            stats_response = requests.get(
                                f"{API_URL}/fixtures/statistics",
                                headers=headers,
                                params={"fixture": fixture_id},
                                timeout=20
                            )

                            st.write(stats_response.json())

        except requests.exceptions.RequestException:
            st.error("Impossible de contacter le serveur API.")

st.divider()

st.subheader("🤖 Notre objectif")

st.write("""
ProdigeAibetbot ambitionne d'analyser :

- La forme récente des équipes.
- Les confrontations directes.
- Les absences et blessures.
- Les statistiques offensives et défensives.
- Les marchés de paris.
- Les probabilités estimées.
- Les risques liés à chaque pronostic.
""")

st.warning(
    "Les pronostics sont des estimations statistiques, "
    "jamais des garanties de gain."
)

st.caption("© 2026 ProdigeAibetbot")
