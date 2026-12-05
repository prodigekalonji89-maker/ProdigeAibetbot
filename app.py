

import streamlit as st
import requests
import os
from datetime import date


st.set_page_config(
    page_title="ProdigeAibetbot",
    page_icon="⚽",
    layout="wide"
)


def analyser_match_ia(equipe_domicile, equipe_exterieure, statistiques):
    try:
        api_key = st.secrets["GEMINI_API_KEY"]

        url = (
            "https://generativelanguage.googleapis.com/v1beta/"
            "models/gemini-2.5-flash:generateContent"
        )

        prompt = f"""
        Tu es un expert en analyse statistique du football.

        Analyse ce match :
        Équipe à domicile : {equipe_domicile}
        Équipe extérieure : {equipe_exterieure}

        Statistiques :
        {statistiques}

        Réponds exclusivement en français.

        Présente :
        1. Analyse des deux équipes.
        2. Forces et faiblesses.
        3. Pronostic 1X2.
        4. Probabilités estimées en pourcentage.
        5. Over/Under 1.5, 2.5 et 3.5 buts.
        6. Les deux équipes marquent (BTTS).
        7. Niveau de confiance et justification.

        Précise que les probabilités sont des estimations,
        jamais des garanties.
        """

        response = requests.post(
            url,
            params={"key": api_key},
            json={
                "contents": [
                    {
                        "parts": [
                            {"text": prompt}
                        ]
                    }
                ]
            },
            timeout=60
        )

        if response.status_code == 200:
            data = response.json()
            return data["candidates"][0]["content"]["parts"][0]["text"]

        return f"Erreur Gemini ({response.status_code}) : {response.text}"

    except Exception as e:
        return f"Erreur lors de l'analyse IA : {e}"
        
        
API_KEY = st.secrets.get(
    "API_FOOTBALL_KEY",
    os.getenv("API_FOOTBALL_KEY", "")
)

API_URL = "https://v3.football.api-sports.io"
HEADERS = {"x-apisports-key": API_KEY}

# CHAMPIONNATS PRIORITAIRES
POPULAR_LEAGUES = {
    "Premier League": 39,
    "La Liga": 140,
    "Serie A": 135,
    "Bundesliga": 78,
    "Ligue 1": 61,
    "Champions League": 2,
    "Europa League": 3,
    "Conference League": 848,
    "Saudi Pro League": 307,
    "Ligue 1 RDC": 985,
    "CAF Champions League": 12,
    "AFCON": 6,
    "World Cup": 1
}

st.title("⚽ PRODIGEAIBETBOT")
st.subheader("L'intelligence artificielle au service du football")

if not API_KEY:
    st.error("Clé API Football manquante dans les Secrets.")
    st.stop()

# MÉMOIRE
defaults = {
    "matches": [],
    "leagues": [],
    "selected_fixture": None,
    "loaded_date": None
}

for key, value in defaults.items():
    if key not in st.session_state:
        st.session_state[key] = value

# DATE
selected_date = st.date_input(
    "📅 Date des matchs",
    value=date.today()
)

# CHARGEMENT DES CHAMPIONNATS
if st.button("🌍 ACTUALISER LES CHAMPIONNATS"):
    with st.spinner("Chargement des compétitions..."):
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
                st.success("Championnats actualisés !")
            else:
                st.error("Erreur API.")
        except requests.exceptions.RequestException:
            st.error("Problème de connexion.")

# RECHERCHE
st.divider()
st.subheader("🏆 RECHERCHER UN CHAMPIONNAT")

league_search = st.text_input(
    "Nom du championnat",
    placeholder="Ex : Premier League, Liga, Ligue 1..."
)

country_search = st.text_input(
    "Pays",
    placeholder="Ex : England, Spain, France..."
)

# COMPÉTITIONS POPULAIRES EN PREMIER
league_options = {"Tous les championnats": 0}

for popular_name, popular_id in POPULAR_LEAGUES.items():
    league_options[f"⭐ {popular_name}"] = popular_id

# AJOUT DES AUTRES CHAMPIONNATS
for league in st.session_state.leagues:
    item = league["league"]
    country = league["country"]["name"]
    label = f'{item["name"]} - {country}'
    league_options[label] = item["id"]

# FILTRAGE DES CHAMPIONNATS
filtered_options = {}

for name, league_id in league_options.items():
    if name == "Tous les championnats":
        filtered_options[name] = league_id
        continue

    name_ok = (
        not league_search.strip()
        or league_search.lower().strip() in name.lower()
    )

    country_ok = (
        not country_search.strip()
        or country_search.lower().strip() in name.lower()
    )

    if name_ok and country_ok:
        filtered_options[name] = league_id

selected_league = st.selectbox(
    "Choisir une compétition",
    list(filtered_options.keys())
)

# FILTRE DES MATCHS
match_mode = st.radio(
    "Type de matchs",
    ["⭐ Matchs à la une", "Tous les matchs"],
    horizontal=True
)

# RECHERCHE DES MATCHS
if st.button("🔍 ANALYSER LES MATCHS", type="primary"):
    params = {
        "date": selected_date.strftime("%Y-%m-%d")
    }

    league_id = filtered_options[selected_league]

    if league_id:
        params["league"] = league_id
params = {
    "date": selected_date.strftime("%Y-%m-%d")
    }
    with st.spinner("Analyse des rencontres..."):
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
                st.session_state.loaded_date = selected_date
                st.session_state.selected_fixture = None
            else:
                st.error("Erreur API.")
                st.write(response.text)

        except requests.exceptions.RequestException:
            st.error("Connexion impossible.")

# DÉTECTION DES GRANDES AFFICHES
def is_featured(match):
    league_id = match["league"]["id"]
    league_name = match["league"]["name"].lower()

    popular_ids = set(POPULAR_LEAGUES.values())

    important_words = [
        "champions league",
        "premier league",
        "europa league",
        "conference league",
        "world cup",
        "afcon"
    ]

    if league_id in popular_ids:
        return True

    return any(word in league_name for word in important_words)

# AFFICHAGE DES MATCHS
matches = st.session_state.matches

if matches:
    featured = [m for m in matches if is_featured(m)]
    others = [m for m in matches if not is_featured(m)]

    if match_mode == "⭐ Matchs à la une":
        display_matches = featured
    else:
        display_matches = featured + others

    st.divider()
    st.subheader("⭐ MATCHS À LA UNE")

    if match_mode == "⭐ Matchs à la une" and not featured:
        st.info(
            "Aucun match des compétitions prioritaires "
            "n'a été trouvé à cette date."
        )

    elif display_matches:
        st.success(
            f"{len(display_matches)} rencontres affichées."
        )

        for match in display_matches:
            home = match["teams"]["home"]["name"]
            away = match["teams"]["away"]["name"]
            league = match["league"]["name"]
            country = match["league"]["country"]
            kickoff = match["fixture"]["date"]
            fixture_id = match["fixture"]["id"]

            with st.expander(
                f"⚽ {home} vs {away}"
            ):
                
                st.write(f"🏆 {league} - {country}")
                st.write(f"🕒 Coup d'envoi : {kickoff}")

                if is_featured(match):
                    st.caption("⭐ Compétition prioritaire")

                def select_match(fixture_id):
                    st.session_state.selected_fixture = fixture_id

                st.button(
                    "📊 Voir les statistiques",
                    key=f"stats_{fixture_id}",
                    on_click=select_match,
                    args=(fixture_id,)
                )
    else:
        
        st.warning("Aucun match trouvé.")

# STATISTIQUES
if st.session_state.selected_fixture is not None:
    st.divider()
    
    st.subheader("📊 STATISTIQUES DU MATCH")

    try:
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
                statistiques_texte = ""
                equipes = []

                for team in statistics:
                    nom_equipe = team["team"]["name"]
                    equipes.append(nom_equipe)

                    st.markdown(f"### ⚽ {nom_equipe}")

                    for stat in team.get("statistics", []):
                        st.write(f'{stat["type"]} : {stat["value"]}')
                        statistiques_texte += (
                            f'{nom_equipe} - {stat["type"]} : {stat["value"]}\n'
                        )

                if len(equipes) >= 2:
                    st.divider()

                    if st.button("🤖 Analyser ce match avec l'IA"):
                        with st.spinner("Gemini analyse les statistiques du match..."):
                            analyse = analyser_match_ia(
                                equipes[0],
                                equipes[1],
                                statistiques_texte
                            )

                        st.subheader("🧠 ANALYSE DE PRODIGE AI")
                        st.write(analyse)

            else:
                st.info(
                    "Les statistiques ne sont pas encore disponibles."
                )
        else:
            st.error("Impossible de charger les statistiques.")

    except requests.exceptions.RequestException:
        st.error("Erreur de connexion.")
        

st.divider()

st.subheader("🤖 L'INTELLIGENCE DE PRODIGEAIBETBOT")

st.write("""
Notre objectif :

- Analyse de la forme des équipes.
- Confrontations directes.
- Statistiques offensives et défensives.
- Performances domicile et extérieur.
- Analyse des probabilités.
- Évaluation des risques.
- Détection des meilleures opportunités.
""")

st.warning(
    "Les pronostics sont des estimations statistiques, "
    "jamais des garanties de gain."
)

st.caption("© 2026 ProdigeAibetbot")
    
