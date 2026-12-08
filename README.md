# CV Generator

Application web (Flask + LLM) qui aide à rédiger un CV :
- **Module 1 :** génère un résumé professionnel et des mots-clés à partir du parcours.
- **Module 2 :** propose 3 reformulations professionnelles d'un point d'expérience.

Projet réalisé pour le module *AI for Software Engineering* , par Nidhal Fahem.

## Architecture

```mermaid
flowchart LR
    U["Utilisateur"] --> F["Front-end<br/>index.html (HTML/CSS/JS)"]
    F -->|"POST /generate<br/>POST /reformulate<br/>(JSON, sans données personnelles)"| B["Back-end Flask<br/>app.py"]
    B --> A["anonymiser()"]
    A --> L["appeler_llm()<br/>timeout 20 s"]
    L -->|"HTTPS + clé API (.env)"| G["API Groq<br/>openai/gpt-oss-120b"]
    G -->|"JSON"| V["valider_sortie()<br/>valider_suggestions()"]
    V -->|"JSON validé ou erreur"| F
```

- **Front-end :** `templates/index.html` (HTML, CSS, JavaScript, fetch vers l'API Flask)
- **Back-end :** `app.py` (routes `/`, `/generate`, `/reformulate`)
- **IA :** API Groq, modèle `openai/gpt-oss-120b`, sortie en JSON
- **Tests :** `test_app.py` (pytest, 17 tests, IA simulée)

## Sécurité et fiabilité

- Nom, email et téléphone ne quittent jamais le navigateur.
- `anonymiser()` supprime emails et numéros de téléphone avant tout appel à l'IA.
- La réponse de l'IA est validée (JSON, champs attendus) avant affichage.
- Erreurs gérées : clé absente, clé invalide, quota dépassé, timeout, réponse invalide.
- La clé API est dans `.env`, exclu de Git.

## Installation

```bash
git clone https://github.com/NidhalF00/cv-generator.git
cd cv-generator
python -m venv venv
venv\Scripts\activate       
pip install -r requirements.txt
```

Crée un fichier `.env` à la racine (modèle : `.env.example`) :
```
API_KEY=ta_cle_groq
```
Une clé gratuite s'obtient sur https://console.groq.com.

## Lancer l'application

```bash
python app.py
```
Ouvrir http://127.0.0.1:5000

## Lancer les tests

```bash
pytest -v
```

## Utilisation de l'IA dans le projet

Les prompts et interactions avec les outils d'IA générative sont décrits dans [PROMPTS.md](PROMPTS.md).