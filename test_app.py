import json
import pytest
import app as app_module
from app import anonymiser, valider_sortie, valider_suggestions


@pytest.fixture
def client():
    app_module.app.config["TESTING"] = True
    return app_module.app.test_client()


# ---------- anonymiser ----------

def test_anonymiser_supprime_email():
    resultat = anonymiser("Contactez moi a jean@mail.com")
    assert "jean@mail.com" not in resultat
    assert "[email supprimé]" in resultat


def test_anonymiser_supprime_telephone():
    resultat = anonymiser("Mon numero : 06 12 34 56 78")
    assert "06 12 34 56 78" not in resultat


def test_anonymiser_garde_texte_normal():
    assert anonymiser("Developpeur Python 3 ans") == "Developpeur Python 3 ans"


# ---------- valider_sortie ----------

def test_valider_sortie_ok():
    contenu = json.dumps({"resume": "Un resume.", "mots_cles": ["python"]})
    assert valider_sortie(contenu)["resume"] == "Un resume."


def test_valider_sortie_json_invalide():
    with pytest.raises(ValueError):
        valider_sortie("ceci n'est pas du json")


def test_valider_sortie_resume_manquant():
    with pytest.raises(ValueError):
        valider_sortie(json.dumps({"mots_cles": ["a"]}))


def test_valider_sortie_mots_cles_invalides():
    with pytest.raises(ValueError):
        valider_sortie(json.dumps({"resume": "ok", "mots_cles": "python"}))


# ---------- valider_suggestions ----------

def test_valider_suggestions_ok():
    contenu = json.dumps({"suggestions": ["A", "B", "C"]})
    assert len(valider_suggestions(contenu)["suggestions"]) == 3


def test_valider_suggestions_liste_vide():
    with pytest.raises(ValueError):
        valider_suggestions(json.dumps({"suggestions": []}))


def test_valider_suggestions_trop_longue():
    with pytest.raises(ValueError):
        valider_suggestions(json.dumps({"suggestions": ["x"] * 6}))


# ---------- routes (l'IA est simulée, aucun appel réseau) ----------

def test_generate_champs_obligatoires(client):
    reponse = client.post("/generate", json={"poste": "", "competences": ""})
    assert reponse.status_code == 400


def test_generate_succes(client, monkeypatch):
    faux = lambda sp, msg: (json.dumps({"resume": "ok", "mots_cles": ["a"]}), None)
    monkeypatch.setattr(app_module, "appeler_llm", faux)
    reponse = client.post("/generate", json={"poste": "Dev", "competences": "Python"})
    assert reponse.status_code == 200
    assert reponse.get_json()["resume"] == "ok"


def test_generate_n_envoie_pas_l_email_a_l_ia(client, monkeypatch):
    recu = {}

    def faux(sp, msg):
        recu["message"] = msg
        return json.dumps({"resume": "ok", "mots_cles": ["a"]}), None

    monkeypatch.setattr(app_module, "appeler_llm", faux)
    client.post("/generate", json={"poste": "Dev, mail a@b.com", "competences": "Python"})
    assert "a@b.com" not in recu["message"]


def test_generate_quota_depasse(client, monkeypatch):
    faux = lambda sp, msg: (None, ("Quota dépassé", 429))
    monkeypatch.setattr(app_module, "appeler_llm", faux)
    reponse = client.post("/generate", json={"poste": "Dev", "competences": "Python"})
    assert reponse.status_code == 429


def test_generate_reponse_ia_invalide(client, monkeypatch):
    faux = lambda sp, msg: ("pas du json", None)
    monkeypatch.setattr(app_module, "appeler_llm", faux)
    reponse = client.post("/generate", json={"poste": "Dev", "competences": "Python"})
    assert reponse.status_code == 502


def test_reformulate_texte_trop_court(client):
    reponse = client.post("/reformulate", json={"texte": "salut"})
    assert reponse.status_code == 400


def test_reformulate_succes(client, monkeypatch):
    faux = lambda sp, msg: (json.dumps({"suggestions": ["A", "B", "C"]}), None)
    monkeypatch.setattr(app_module, "appeler_llm", faux)
    reponse = client.post("/reformulate", json={"texte": "j'ai fait un site web"})
    assert reponse.status_code == 200
    assert len(reponse.get_json()["suggestions"]) == 3