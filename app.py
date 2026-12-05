
import streamlit as st
import requests
import os
import json
from datetime import date

# =====================================================
# CONFIGURATION
# =====================================================

st.set_page_config(
    page_title="ProdigeAibetbot",
    page_icon="⚽",
    layout="wide"
)

API_URL = "https://v3.football.api-sports.io"

def get_secret(name):
    try:
        return st.secrets.get(name, os.getenv(name, ""))
    except Exception:
        return os.getenv(name, "")

API_KEY = get_secret("API_FOOTBALL_KEY")
GEMINI_API_KEY = get_secret("GEMINI_API_KEY")

HEADERS = {"x-apisports-key": API_KEY}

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

# =====================================================
# SESSION STATE
# =====================================================

defaults = {
    "matches": [],
    "leagues": [],
    "selected_fixture": None,
    "selected_match": None,
    "loaded_date": None,
    "stats_cache": {},
    "last_analysis": None,
    "last_analysis_fixture": None
}

for key, value in defaults.items():
    if key not in st.session_state:
        st.session_state[key] = value

# =====================================================
# API FOOTBALL
# =====================================================

def football_api(endpoint, params=None):
    try:
        response = requests.get(
            f"{API_URL}/{endpoint}",
            headers=HEADERS,
            params=params or {},
            timeout=30
        )

        if response.status_code != 200:
            return None, (
                f"Erreur API Football ({response.status_code}) : "
                f"{response.text[:1000]}"
            )

        data = response.json()

        errors = data.get("errors")
        if errors:
            return None, f"Erreur API Football : {errors}"

        return data.get("response", []), None

    except requests.exceptions.RequestException as e:
        return None, f"Erreur de connexion : {e}"

    except ValueError:
        return None, "La réponse de l'API n'est pas un JSON valide."

# =====================================================
# GEMINI - MOTEUR D'ANALYSE
# =====================================================

def analyser_match_ia(match, statistiques, predictions):

    if not GEMINI_API_KEY:
        return "Clé GEMINI_API_KEY absente des Secrets Streamlit."

    home = match["teams"]["home"]["name"]
    away = match["teams"]["away"]["name"]
    league = match["league"]["name"]
    kickoff = match["fixture"]["date"]

    prompt = f"""
Tu es PRODIGE AI, un analyste spécialisé en football.

MATCH :
Domicile : {home}
Extérieur : {away}
Compétition : {league}
Date : {kickoff}

PRÉVISIONS API-FOOTBALL :
{json.dumps(predictions, ensure_ascii=False, indent=2)}

STATISTIQUES DU MATCH :
{json.dumps(statistiques, ensure_ascii=False, indent=2)}

MISSION :

Analyse cette rencontre en français.

1. Analyse des deux équipes.
2. Forces et faiblesses.
3. Forme et données disponibles.
4. Pronostic 1X2.
5. Probabilités estimées pour les trois issues.
6. Over/Under 1.5, 2.5 et 3.5 buts.
7. Les deux équipes marquent (BTTS).
8. Double chance.
9. Risques et incertitudes.
10. Conclusion et meilleur choix éventuel.

RÈGLES IMPORTANTES :

- Utilise prioritairement les données fournies.
- N'invente aucune statistique.
- Ne prétends pas connaître la forme récente si elle
  n'est pas fournie.
- Ne transforme pas une estimation en certitude.
- Si les données sont insuffisantes, dis-le clairement.
- Ne recommande aucun pari si les informations sont
  trop faibles.
- Distingue les probabilités calculées par la source
  des estimations qualitatives de ton analyse.
- Les probabilités ne sont jamais des garanties de gain.

Présente une analyse claire, structurée et détaillée.
"""

    url = (
        "https://generativelanguage.googleapis.com/"
        "v1beta/models/gemini-2.5-flash:generateContent"
    )

    try:
        response = requests.post(
            url,
            params={"key": GEMINI_API_KEY},
            json={
                "contents": [{
                    "parts": [{"text": prompt}]
                }],
                "generationConfig": {
                    "temperature": 0.3,
                    "maxOutputTokens": 1800
                }
            },
            timeout=60
        )

        if response.status_code != 200:
            return (
                f"Erreur Gemini ({response.status_code}) : "
                f"{response.text[:1500]}"
            )

        data = response.json()

        candidates = data.get("candidates", [])

        if not candidates:
            return (
                "Gemini n'a retourné aucune analyse. "
                f"Détails : {data.get('promptFeedback', data)}"
            )

        parts = candidates[0].get("content", {}).get("parts", [])

        texte = "\n".join(
            part.get("text", "")
            for part in parts
            if part.get("text")
        )

        return texte or "Gemini a retourné une réponse vide."

    except requests.exceptions.RequestException as e:
        return f"Erreur de connexion Gemini : {e}"

    except Exception as e:
        return f"Erreur pendant l'analyse : {e}"

# =====================================================
# CHARGEMENT DES CHAMPIONNATS
# =====================================================

def charger_championnats():
    leagues, error = football_api(
        "leagues",
        {"current": "true"}
    )

    if error:
        st.error(error)
        return

    st.session_state.leagues = leagues
    st.success(f"{len(leagues)} compétitions chargées.")

# =====================================================
# CHARGEMENT DES MATCHS
# =====================================================

def charger_matchs(selected_date, league_id):

    params = {
        "date": selected_date.strftime("%Y-%m-%d"),
        "timezone": "Africa/Lubumbashi"
    }

    if league_id:
        params["league"] = league_id

    with st.spinner("Chargement des rencontres..."):

        matches, error = football_api("fixtures", params)

        if error:
            st.error(error)
            return

        st.session_state.matches = matches
        st.session_state.loaded_date = selected_date
        st.session_state.selected_fixture = None
        st.session_state.selected_match = None
        st.session_state.last_analysis = None

        st.success(f"{len(matches)} rencontres trouvées.")

# =====================================================
# STATISTIQUES
# =====================================================

def charger_statistiques(fixture_id):

    cache_key = str(fixture_id)

    if cache_key in st.session_state.stats_cache:
        return st.session_state.stats_cache[cache_key], None

    statistics, error = football_api(
        "fixtures/statistics",
        {"fixture": fixture_id}
    )

    if error:
        return None, error

    st.session_state.stats_cache[cache_key] = statistics

    return statistics, None

# =====================================================
# PRÉVISIONS API FOOTBALL
# =====================================================

def charger_predictions(fixture_id):

    predictions, error = football_api(
        "predictions",
        {"fixture": fixture_id}
    )

    if error:
        return None, error

    if not predictions:
        return None, "Aucune prévision disponible pour cette rencontre."

    return predictions, None

# =====================================================
# SÉLECTION D'UN MATCH
# =====================================================

def selectionner_match(match):
    st.session_state.selected_fixture = match["fixture"]["id"]
    st.session_state.selected_match = match
    st.session_state.last_analysis = None
    st.session_state.last_analysis_fixture = None

# =====================================================
# MATCHS À LA UNE
# =====================================================

def is_featured(match):

    league = match.get("league", {})
    league_id = league.get("id")
    league_name = league.get("name", "").lower()

    if league_id in POPULAR_LEAGUES.values():
        return True

    important_words = [
        "champions league",
        "premier league",
        "europa league",
        "conference league",
        "world cup",
        "afcon"
    ]

    return any(
        word in league_name
        for word in important_words
    )

# =====================================================
# INTERFACE
# =====================================================

st.title("⚽ PRODIGEAIBETBOT")
st.subheader("L'intelligence artificielle au service du football")

st.caption(
    "Analyse des rencontres • Statistiques • Pronostics IA"
)

if not API_KEY:
    st.error("Clé API_FOOTBALL_KEY absente des Secrets.")
    st.stop()

# CHARGEMENT INITIAL DES CHAMPIONNATS

if not st.session_state.leagues:
    with st.spinner("Initialisation des championnats..."):
        leagues, error = football_api(
            "leagues",
            {"current": "true"}
        )

        if error:
            st.warning(
                "Impossible de charger automatiquement les "
                "championnats. Utilise le bouton d'actualisation."
            )
        else:
            st.session_state.leagues = leagues

# =====================================================
# DATE ET CHAMPIONNATS
# =====================================================

st.divider()
st.subheader("📅 PROGRAMME DES RENCONTRES")

selected_date = st.date_input(
    "Choisir une date",
    value=date.today()
)

if st.button("🌍 ACTUALISER LES CHAMPIONNATS"):
    charger_championnats()

st.subheader("🏆 RECHERCHER UN CHAMPIONNAT")

league_search = st.text_input(
    "Nom du championnat",
    placeholder="Ex : Premier League, Liga..."
)

country_search = st.text_input(
    "Pays",
    placeholder="Ex : England, Spain..."
)

league_options = {
    "Tous les championnats": 0
}

for name, league_id in POPULAR_LEAGUES.items():
    league_options[f"⭐ {name}"] = league_id

for league in st.session_state.leagues:

    item = league.get("league", {})
    country = league.get("country", {}).get("name", "")

    if item.get("id") and item.get("name"):
        label = f'{item["name"]} - {country}'
        league_options[label] = item["id"]

filtered_options = {}

for name, league_id in league_options.items():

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

if not filtered_options:
    st.warning("Aucun championnat correspondant.")
    st.stop()

selected_league = st.selectbox(
    "Choisir une compétition",
    list(filtered_options.keys())
)

match_mode = st.radio(
    "Type de matchs",
    ["⭐ Matchs à la une", "Tous les matchs"],
    horizontal=True
)

if st.button("🔍 ANALYSER LES MATCHS", type="primary"):

    charger_matchs(
        selected_date,
        filtered_options[selected_league]
    )

# =====================================================
# AFFICHAGE DES MATCHS
# =====================================================

matches = st.session_state.matches

if matches:

    featured = [
        match for match in matches
        if is_featured(match)
    ]

    if match_mode == "⭐ Matchs à la une":
        display_matches = featured
    else:
        display_matches = matches

    st.divider()
    st.subheader("⚽ RENCONTRES DISPONIBLES")

    if st.session_state.loaded_date:
        st.caption(
            f"Date chargée : {st.session_state.loaded_date}"
        )

    st.success(
        f"{len(display_matches)} rencontres affichées."
    )

    if not display_matches:
        st.info(
            "Aucun match prioritaire. "
            "Choisis Tous les matchs pour voir les autres rencontres."
        )

    for match in display_matches:

        home = match["teams"]["home"]["name"]
        away = match["teams"]["away"]["name"]
        league = match["league"]["name"]
        country = match["league"]["country"]
        kickoff = match["fixture"]["date"]
        fixture_id = match["fixture"]["id"]

        status = match["fixture"]["status"]["long"]

        with st.expander(
            f"⚽ {home} vs {away}"
        ):

            st.write(f"🏆 {league} - {country}")
            st.write(f"🕒 Coup d'envoi : {kickoff}")
            st.write(f"📌 Statut : {status}")

            if is_featured(match):
                st.caption("⭐ Compétition prioritaire")

            st.button(
                "📊 Sélectionner ce match",
                key=f"select_{fixture_id}",
                on_click=selectionner_match,
                args=(match,)
            )

else:
    st.info(
        "Choisis une date et clique sur ANALYSER LES MATCHS "
        "pour charger les rencontres."
    )

# =====================================================
# ANALYSE DU MATCH SÉLECTIONNÉ
# =====================================================

selected_match = st.session_state.selected_match

if selected_match is not None:

    st.divider()
    st.subheader("📊 ANALYSE DU MATCH")

    home = selected_match["teams"]["home"]["name"]
    away = selected_match["teams"]["away"]["name"]
    fixture_id = selected_match["fixture"]["id"]

    st.markdown(f"### ⚽ {home} vs {away}")

    # STATISTIQUES DU MATCH

    st.markdown("#### 📈 Statistiques disponibles")

    statistics, stats_error = charger_statistiques(fixture_id)

    if stats_error:
        st.warning(stats_error)

    elif statistics:

        for team in statistics:

            team_name = team.get("team", {}).get(
                "name", "Équipe"
            )

            st.markdown(f"**{team_name}**")

            for stat in team.get("statistics", []):

                stat_type = stat.get("type", "Statistique")
                stat_value = stat.get("value")

                st.write(f"{stat_type} : {stat_value}")

    else:
        st.info(
            "Les statistiques détaillées ne sont pas encore "
            "disponibles pour cette rencontre. "
            "Cela est fréquent avant le coup d'envoi."
        )

    # PRONOSTIC AUTOMATIQUE

    st.divider()
    st.subheader("🤖 PRONOSTIC INTELLIGENT PRODIGE AI")

    st.write(
        "L'IA combine les prévisions d'API-Football et "
        "les statistiques disponibles pour produire une analyse."
    )

    if not GEMINI_API_KEY:
        st.warning(
            "La clé GEMINI_API_KEY est absente. "
            "Les prévisions API-Football restent accessibles."
        )

    if st.button(
        "🔥 GÉNÉRER LE PRONOSTIC IA",
        type="primary",
        disabled=not bool(GEMINI_API_KEY)
    ):

        with st.spinner(
            "Prodige AI analyse cette rencontre..."
        ):

            predictions, prediction_error = charger_predictions(
                fixture_id
            )

            if prediction_error:
                st.warning(
                    "Prévisions API-Football : "
                    + prediction_error
                )
                predictions = {}

            if stats_error or not statistics:
                stats_for_ai = []
            else:
                stats_for_ai = statistics

            analyse = analyser_match_ia(
                selected_match,
                stats_for_ai,
                predictions
            )

            st.session_state.last_analysis = analyse
            st.session_state.last_analysis_fixture = fixture_id

    if (
        st.session_state.last_analysis
        and st.session_state.last_analysis_fixture == fixture_id
    ):

        st.markdown("### 🧠 ANALYSE DE PRODIGE AI")

        st.markdown(st.session_state.last_analysis)

# =====================================================
# PRÉSENTATION
# =====================================================

st.divider()

st.subheader("🧠 L'INTELLIGENCE DE PRODIGEAIBETBOT")

st.write("""
Prodige AI a pour mission de :

- Analyser les rencontres de football.
- Exploiter les prévisions et données disponibles.
- Examiner les statistiques offensives et défensives.
- Évaluer les probabilités.
- Identifier les risques.
- Présenter des pronostics argumentés.
""")

st.warning(
    "Les pronostics sont des estimations statistiques. "
    "Ils ne garantissent jamais un résultat ni un gain."
)

st.caption("© 2026 ProdigeAibetbot")
