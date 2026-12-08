import os
import re
import json
import requests
from flask import Flask, render_template, request, jsonify
from dotenv import load_dotenv

load_dotenv()  # lit le fichier .env

app = Flask(__name__)

API_URL = "https://api.groq.com/openai/v1/chat/completions"
MODEL = "openai/gpt-oss-120b"

SYSTEM_PROMPT = (
    "Tu es un expert RH. À partir des informations fournies "
    "(poste visé, années d'expérience, compétences, formation), "
    "génère un résumé professionnel de 3 phrases, avec le ton demandé. "
    "Réponds uniquement en JSON valide, au format : "
    '{"resume": "...", "mots_cles": ["...", "..."]}'
)

SYSTEM_PROMPT_REFORMULATION = (
    "Tu es un expert RH et coach de carrière. L'utilisateur te donne un point "
    "d'expérience professionnelle écrit de façon simple. Propose exactement "
    "3 reformulations plus professionnelles : verbe d'action au début, "
    "résultat concret mis en avant, une seule phrase chacune. N'invente "
    "aucun chiffre ni aucun fait absent du texte d'origine. "
    "Réponds uniquement en JSON valide, au format : "
    '{"suggestions": ["...", "...", "..."]}'
)


def anonymiser(texte):
    """Supprime emails et numéros de téléphone d'un texte."""
    texte = re.sub(r"[\w\.-]+@[\w\.-]+\.\w+", "[email supprimé]", texte)
    texte = re.sub(r"\+?\d[\d\s\.\-]{7,}\d", "[numéro supprimé]", texte)
    return texte


def valider_sortie(contenu):
    """Vérifie que la réponse de l'IA est un JSON correct (résumé)."""
    data = json.loads(contenu)
    if not isinstance(data.get("resume"), str) or not data["resume"].strip():
        raise ValueError("Résumé manquant")
    mots = data.get("mots_cles")
    if not isinstance(mots, list) or not all(isinstance(m, str) for m in mots):
        raise ValueError("Mots-clés invalides")
    return {"resume": data["resume"].strip(), "mots_cles": mots}


def valider_suggestions(contenu):
    """Vérifie que l'IA renvoie bien une liste de 1 à 5 phrases."""
    data = json.loads(contenu)
    liste = data.get("suggestions")
    if not isinstance(liste, list) or not (1 <= len(liste) <= 5):
        raise ValueError("Suggestions invalides")
    if not all(isinstance(s, str) and s.strip() for s in liste):
        raise ValueError("Suggestion vide ou invalide")
    return {"suggestions": [s.strip() for s in liste]}


def appeler_llm(system_prompt, message_utilisateur):
    """Appelle l'API et renvoie (contenu, None) ou (None, (erreur, code))."""
    api_key = os.getenv("API_KEY")
    if not api_key:
        return None, ("Clé API absente : vérifie le fichier .env", 500)

    try:
        reponse = requests.post(
            API_URL,
            headers={"Authorization": f"Bearer {api_key}"},
            json={
                "model": MODEL,
                "messages": [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": message_utilisateur},
                ],
                "response_format": {"type": "json_object"},
                "temperature": 0.7,
            },
            timeout=20,
        )
    except requests.exceptions.Timeout:
        return None, ("L'IA met trop de temps à répondre (timeout).", 504)
    except requests.exceptions.RequestException:
        return None, ("Impossible de contacter l'API de l'IA.", 502)

    if reponse.status_code == 401:
        return None, ("Clé API invalide.", 401)
    if reponse.status_code == 429:
        return None, ("Quota dépassé, réessaie plus tard.", 429)
    if reponse.status_code != 200:
        return None, (f"Erreur de l'API ({reponse.status_code}).", 502)

    try:
        return reponse.json()["choices"][0]["message"]["content"], None
    except (ValueError, KeyError, IndexError):
        return None, ("Réponse de l'IA invalide, réessaie.", 502)


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/generate", methods=["POST"])
def generate():
    donnees = request.get_json(silent=True) or {}
    poste = anonymiser(str(donnees.get("poste", "")))
    annees = anonymiser(str(donnees.get("annees", "")))
    competences = anonymiser(str(donnees.get("competences", "")))
    formation = anonymiser(str(donnees.get("formation", "")))
    style = anonymiser(str(donnees.get("style", "professionnel")))

    if not poste.strip() or not competences.strip():
        return jsonify({"erreur": "Le poste et les compétences sont obligatoires."}), 400

    message_utilisateur = (
        f"Poste visé : {poste}\n"
        f"Années d'expérience : {annees}\n"
        f"Compétences : {competences}\n"
        f"Formation : {formation}\n"
        f"Ton : {style}"
    )

    contenu, erreur = appeler_llm(SYSTEM_PROMPT, message_utilisateur)
    if erreur:
        return jsonify({"erreur": erreur[0]}), erreur[1]

    try:
        return jsonify(valider_sortie(contenu))
    except ValueError:
        return jsonify({"erreur": "Réponse de l'IA invalide, réessaie."}), 502


@app.route("/reformulate", methods=["POST"])
def reformulate():
    donnees = request.get_json(silent=True) or {}
    texte = anonymiser(str(donnees.get("texte", ""))).strip()

    if len(texte) < 10:
        return jsonify({"erreur": "Écris au moins une phrase (10 caractères)."}), 400
    if len(texte) > 500:
        return jsonify({"erreur": "Texte trop long (500 caractères maximum)."}), 400

    contenu, erreur = appeler_llm(SYSTEM_PROMPT_REFORMULATION, texte)
    if erreur:
        return jsonify({"erreur": erreur[0]}), erreur[1]

    try:
        return jsonify(valider_suggestions(contenu))
    except ValueError:
        return jsonify({"erreur": "Réponse de l'IA invalide, réessaie."}), 502


if __name__ == "__main__":
    app.run(debug=True)