# Journal des interactions avec l'IA générative

**Projet :** CV Generator, application web Flask + LLM
**Outils IA utilisés :** Claude (conception, code, débogage), Groq API avec openai/gpt-oss-120b (module IA de l'application)

L'IA est utilisée de deux façons : **comme assistant de développement** (partie A) et **comme composant de l'application** (partie B).

---

## Partie A : L'IA tout au long du cycle de développement

### Phase 1 : Analyse et conception

**Prompt :**
> J'ai un projet noté d'IA pour le génie logiciel : application web (front + back) avec un module IA. Voici l'énoncé et le mail. Analyse les exigences, compare les 4 sujets proposés et recommande celui qui est réalisable seul en 24 h, avec une stack simple.

**Apport de l'IA :** extraction des contraintes (anonymisation, validation de sortie, gestion d'erreurs API), choix du sujet « Générateur de CV », stack Flask + HTML/JS + API LLM, découpage en 2 modules.
**Mon travail :** j'ai validé le choix et adapté le plan à mon niveau (HTML/JS, pas de framework front).

### Phase 2 : Développement

**Prompt :**
> Écris la route Flask /generate d'un générateur de CV : elle reçoit du JSON, anonymise les données, appelle l'API d'un LLM avec un prompt système RH, valide la réponse JSON et gère les erreurs (timeout, quota, clé absente).

**Apport de l'IA :** fonctions `anonymiser()` (regex email/téléphone) et `valider_sortie()`, gestion des codes 401, 429, 502 et 504.
**Mon travail :** intégration dans `app.py`, tests manuels dans le navigateur.

### Phase 3 : Sécurité et conformité

**Prompt :**
> Comment respecter la règle « jamais de données personnelles brutes envoyées au LLM » dans un formulaire de CV ?

**Apport de l'IA :** séparation du formulaire en deux blocs : données personnelles (nom, email, téléphone) qui ne quittent jamais le navigateur, et données professionnelles envoyées au serveur. Anonymisation en seconde barrière côté serveur.
**Incident de sécurité :** j'ai collé ma clé API dans une conversation par erreur. L'IA m'a signalé le risque ; j'ai révoqué la clé et créé une nouvelle clé, stockée dans `.env` (ignoré par Git).

### Phase 4 : Débogage et maintenance

**Prompt :**
> J'ai l'erreur « Erreur de l'API (404) » alors que ma clé est dans .env. Aide-moi à trouver la cause.

**Démarche :**
1. Le 404 n'est pas une erreur de clé (ce serait un 401).
2. Ajout d'un `print` de débogage pour lire la réponse brute de l'API.
3. Message trouvé : `model_not_found` pour `llama-3.3-70b-versatile`.
4. L'IA a recherché la documentation à jour : le modèle a été retiré par Groq le 16 août 2026.
5. Migration vers `openai/gpt-oss-120b`, puis suppression du `print`.

**Leçon :** un modèle d'IA hébergé peut disparaître. Le nom du modèle doit être une constante facile à changer (`MODEL` dans `app.py`).

### Phase 5 : Tests 

**Prompt prévu :**
> Génère des tests unitaires pytest pour `anonymiser()` et `valider_sortie()`, en incluant les cas limites (JSON invalide, champ manquant, email dans le texte).

**Résultat :** 

### Phase 6 : Documentation 

**Prompt prévu :**
> Génère un README.md pour ce projet : installation, configuration du .env, lancement, architecture.

**Résultat :** 

---

## Partie B : Prompts de l'application (IA intégrée au produit)

### Module 1 : Résumé professionnel

**Prompt système :**
```
Tu es un expert RH. À partir des informations fournies (poste visé, années
d'expérience, compétences, formation), génère un résumé professionnel de
3 phrases, avec le ton demandé. Réponds uniquement en JSON valide, au format :
{"resume": "...", "mots_cles": ["...", "..."]}
```

**Prompt utilisateur (construit par le serveur) :**
```
Poste visé : {poste}
Années d'expérience : {annees}
Compétences : {competences}
Formation : {formation}
Ton : {style}
```

**Choix de conception :**
- Sortie en JSON imposée (`response_format: json_object`) pour pouvoir la valider.
- Ton paramétrable (professionnel, dynamique, sobre).
- Température 0,7 : texte varié mais cohérent.

### Module 2 : Reformulation des expériences 

**Prompt système :** 

---

## Garde-fous appliqués

| Risque | Mesure |
|--------|--------|
| Fuite de données personnelles | Nom, email, téléphone jamais envoyés ; regex de suppression côté serveur |
| Sortie IA invalide | Validation du JSON (`valider_sortie`) avant affichage |
| Clé API absente ou invalide | Message d'erreur clair (500 / 401) |
| Quota dépassé | Code 429 géré |
| API lente | Timeout de 20 s (code 504) |
| Fuite de la clé | Fichier `.env` dans `.gitignore`, clé révoquée après exposition |