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


def anonymiser(texte):
    """Supprime emails et numéros de téléphone d'un texte."""
    texte = re.sub(r"[\w\.-]+@[\w\.-]+\.\w+", "[email supprimé]", texte)
    texte = re.sub(r"\+?\d[\d\s\.\-]{7,}\d", "[numéro supprimé]", texte)
    return texte


def valider_sortie(contenu):
    """Vérifie que la réponse de l'IA est un JSON correct."""
    data = json.loads(contenu)
    if not isinstance(data.get("resume"), str) or not data["resume"].strip():
        raise ValueError("Résumé manquant")
    mots = data.get("mots_cles")
    if not isinstance(mots, list) or not all(isinstance(m, str) for m in mots):
        raise ValueError("Mots-clés invalides")
    return {"resume": data["resume"].strip(), "mots_cles": mots}


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/generate", methods=["POST"])
def generate():
    api_key = os.getenv("API_KEY")
    if not api_key:
        return jsonify({"erreur": "Clé API absente : vérifie le fichier .env"}), 500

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

    try:
        reponse = requests.post(
            API_URL,
            headers={"Authorization": f"Bearer {api_key}"},
            json={
                "model": MODEL,
                "messages": [
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user", "content": message_utilisateur},
                ],
                "response_format": {"type": "json_object"},
                "temperature": 0.7,
            },
            timeout=20,
        )
    except requests.exceptions.Timeout:
        return jsonify({"erreur": "L'IA met trop de temps à répondre (timeout)."}), 504
    except requests.exceptions.RequestException:
        return jsonify({"erreur": "Impossible de contacter l'API de l'IA."}), 502
    

    if reponse.status_code == 401:
        return jsonify({"erreur": "Clé API invalide."}), 401
    if reponse.status_code == 429:
        return jsonify({"erreur": "Quota dépassé, réessaie plus tard."}), 429
    if reponse.status_code != 200:
        return jsonify({"erreur": f"Erreur de l'API ({reponse.status_code})."}), 502

    try:
        contenu = reponse.json()["choices"][0]["message"]["content"]
        resultat = valider_sortie(contenu)
    except (ValueError, KeyError, IndexError):
        return jsonify({"erreur": "Réponse de l'IA invalide, réessaie."}), 502

    return jsonify(resultat)


if __name__ == "__main__":
    app.run(debug=True)