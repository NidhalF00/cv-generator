# Journal des interactions avec l'IA générative

**Projet :** CV Generator, application web Flask + LLM
**Outils IA utilisés :** Claude (conception, code, débogage, tests, documentation), Groq API avec openai/gpt-oss-120b (modules IA de l'application)

L'IA est utilisée de deux façons : **comme assistant de développement** (partie A) et **comme composant de l'application** (partie B).

---

## Partie A : L'IA tout au long du cycle de développement

### Phase 1 : Analyse et conception

**Prompt :**

> Analyse l'énoncé  ci-dessous pour un projet d'IA appliquée au génie logiciel. Résume les contraintes obligatoires (données personnelles, validation de la sortie, gestion des erreurs), liste les livrables attendus et propose un plan de travail pas à pas. Je travaille seul, je connais HTML et JavaScript, et je n'ai aucune expérience en développement back-end.

**Apport de l'IA :** extraction des contraintes (anonymisation, validation de sortie, gestion d'erreurs API), choix du sujet « Générateur de CV », stack Flask + HTML/JS + API LLM, découpage en 2 modules.
**Mon travail :** j'ai validé le choix et adapté le plan à mon niveau (HTML/JS, pas de framework front).

### Phase 2 : Développement

**Prompt 1 (Module 1) :**
> Écris la route Flask /generate d'un générateur de CV : elle reçoit du JSON, anonymise les données, appelle l'API d'un LLM avec un prompt système RH, valide la réponse JSON et gère les erreurs (timeout, quota, clé absente).

**Apport de l'IA :** fonctions `anonymiser()` (regex email/téléphone) et `valider_sortie()`, gestion des codes 401, 429, 502 et 504.

**Prompt 2 (Module 2) :**
> Ajoute un second module : l'utilisateur écrit un point d'expérience simple, l'IA propose 3 reformulations professionnelles, sans inventer de faits. Route Flask, validation de la sortie et section dans le front-end.

**Apport de l'IA :** route `/reformulate`, fonction `valider_suggestions()`, limites de taille du texte (10 à 500 caractères), section HTML et fonction JavaScript `reformuler()`.

**Mon travail :** intégration dans `app.py` et `index.html`, tests manuels dans le navigateur (cas normal, texte trop court, texte contenant un email).

### Phase 3 : Sécurité et conformité

**Prompt :**
> Comment respecter la règle « jamais de données personnelles brutes envoyées au LLM » dans un formulaire de CV ?

**Apport de l'IA :** séparation du formulaire en deux blocs : données personnelles (nom, email, téléphone) qui ne quittent jamais le navigateur, et données professionnelles envoyées au serveur. Anonymisation en seconde barrière côté serveur.
**Incident de sécurité :** j'ai collé ma clé API dans une conversation par erreur. L'IA m'a signalé le risque ; j'ai révoqué la clé et créé une nouvelle clé, stockée dans `.env` (ignoré par Git).

### Phase 4 : Débogage et maintenance

**Incident 1 : erreur 404 de l'API**

**Prompt :**
> J'ai l'erreur « Erreur de l'API (404) » alors que ma clé est dans .env. Aide-moi à trouver la cause.

**Démarche :**
1. Le 404 n'est pas une erreur de clé (ce serait un 401).
2. Ajout d'un `print` de débogage pour lire la réponse brute de l'API.
3. Message trouvé : `model_not_found` pour `llama-3.3-70b-versatile`.
4. L'IA a recherché la documentation à jour : le modèle a été retiré par Groq le 16 août 2026.
5. Migration vers `openai/gpt-oss-120b`, puis suppression du `print`.

**Leçon :** un modèle d'IA hébergé peut disparaître. Le nom du modèle doit être une constante facile à changer (`MODEL` dans `app.py`).

**Incident 2 : route `/reformulate` introuvable (404 du serveur)**

**Prompt :**
> Les logs montrent « POST /reformulate 404 » alors que j'ai collé le code de la route.

**Démarche :** les logs Flask montraient que `/generate` répondait (200) mais pas `/reformulate` : la route n'était pas enregistrée, à cause d'un collage incomplet dans `app.py`. L'IA a fourni une version complète du fichier, et en a profité pour regrouper l'appel à l'API dans une seule fonction (voir phase 6).

**Leçon :** lire les logs du serveur permet de distinguer une erreur de l'API externe d'une erreur dans mon propre code.

### Phase 5 : Tests

**Prompt :**
> Génère des tests unitaires pytest pour `anonymiser()`, `valider_sortie()` et `valider_suggestions()`, avec les cas limites (JSON invalide, champ manquant, email dans le texte). Simule l'appel à l'IA pour ne pas consommer le quota.

**Apport de l'IA :** 17 tests, dont 4 sur les routes avec `monkeypatch` pour remplacer l'appel réseau, et un test qui vérifie qu'un email n'est jamais transmis à l'IA.
**Résultat :** 17 tests sur 17 réussis en 0,43 s.
**Mon travail :** exécution de `pytest -v` et lecture des résultats.

### Phase 6 : Documentation et refactoring

**Prompt :**
> Génère un README.md avec installation, configuration du .env, lancement, architecture et sécurité.

**Apport de l'IA :** `README.md` et `.env.example`.

**Refactoring :** après l'ajout du Module 2, l'appel à l'API était dupliqué. L'IA a proposé une fonction commune `appeler_llm()` utilisée par les deux routes.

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

**Test réel :** poste « Développeur web », 3 ans, Python, JavaScript, SQL, licence en informatique. L'IA a produit un résumé de 3 phrases et des mots-clés, validés par le serveur avant affichage.

### Module 2 : Reformulation des expériences

**Prompt système :**
```
Tu es un expert RH et coach de carrière. L'utilisateur te donne un point
d'expérience professionnelle écrit de façon simple. Propose exactement
3 reformulations plus professionnelles : verbe d'action au début, résultat
concret mis en avant, une seule phrase chacune. N'invente aucun chiffre ni
aucun fait absent du texte d'origine. Réponds uniquement en JSON valide,
au format : {"suggestions": ["...", "...", "..."]}
```

**Prompt utilisateur :** le texte saisi par l'utilisateur, après anonymisation.

**Choix de conception :**
- Consigne « n'invente rien » pour limiter les hallucinations (un CV ne doit pas contenir de faux résultats chiffrés).
- Format imposé (verbe d'action, une phrase) pour obtenir des propositions directement utilisables.
- Texte limité à 500 caractères pour contrôler le coût et la qualité.

**Test réel :** entrée « j'ai fait un site web pour une boutique ». L'IA a proposé 3 reformulations avec des verbes d'action. Elle a toutefois ajouté des bénéfices absents de la phrase d'origine (« améliorant la visibilité en ligne »). Le risque est réduit par le prompt mais pas supprimé : l'utilisateur doit relire les propositions avant de les utiliser.

---

## Garde-fous appliqués

| Risque | Mesure |
|--------|--------|
| Fuite de données personnelles | Nom, email, téléphone jamais envoyés ; regex de suppression côté serveur |
| Sortie IA invalide | Validation du JSON (`valider_sortie`, `valider_suggestions`) avant affichage |
| Hallucinations (faits inventés) | Consigne dans le prompt, relecture par l'utilisateur |
| Entrées abusives | Texte limité entre 10 et 500 caractères, champs obligatoires |
| Clé API absente ou invalide | Message d'erreur clair (500 / 401) |
| Quota dépassé | Code 429 géré |
| API lente | Timeout de 20 s (code 504) |
| Modèle retiré par le fournisseur | Nom du modèle dans une constante unique (`MODEL`) |
| Fuite de la clé | Fichier `.env` dans `.gitignore`, clé révoquée après exposition |
| Régressions | 17 tests automatisés avec IA simulée |