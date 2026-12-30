"""Tests des réglages, du dialogue et de l'activation, sous un serveur X virtuel."""

import os
import sys
from argparse import Namespace
from unittest.mock import Mock

import pytest

from mousetrail import __main__
from mousetrail.configuration import Configuration, valeurs_enregistrees
from mousetrail.qt import QtCore, QtGui, QtWidgets
from mousetrail.trainee import Trainee

# Les tests ouvrent des fenêtres : jamais sur le bureau de l'utilisateur.
if "xvfb-run" not in os.environ.get("XAUTHORITY", ""):
    pytest.exit("Lancer les tests avec : xvfb-run -a uv run --locked pytest", returncode=1)


@pytest.fixture(autouse=True)
def fichier(tmp_path):
    """Fichier de réglages temporaire, à la place de celui de l'utilisateur."""
    s = QtCore.QSettings
    s.setPath(s.Format.NativeFormat, s.Scope.UserScope, str(tmp_path))
    chemin = tmp_path / "mousetrail" / "mousetrail.conf"
    chemin.parent.mkdir()
    return chemin


@pytest.fixture(scope="session")
def app():
    return QtWidgets.QApplication([])


@pytest.fixture
def trainee(app):
    fenetre = Trainee(Namespace(couleur="#00c8ff", arc_en_ciel=False, duree=0.4, taille=10))
    fenetre.show()
    yield fenetre
    fenetre.activer(False)


def reglages():
    return QtCore.QSettings("mousetrail", "mousetrail")


def enregistrer(fichier, contenu):
    fichier.write_text(f"[General]\n{contenu}\n")


def test_valeurs_valides_restaurees_avec_leur_type(fichier):
    enregistrer(fichier, "couleur=red\narc_en_ciel=false\nduree=2\ntaille=12.5")
    valeurs = valeurs_enregistrees(reglages())
    assert valeurs == {"couleur": "red", "arc_en_ciel": False, "duree": 2.0, "taille": 12.5}
    assert [type(v) for v in valeurs.values()] == [str, bool, float, float]


@pytest.mark.parametrize(
    "contenu",
    [
        "couleur=zzz\nduree=-1\ntaille=abc",
        "couleur=a, b\narc_en_ciel=1, 2\nduree=1, 2\ntaille=",
        "couleur=@Invalid()\nduree=inf\ntaille=nan",
        "\x00[[[",
    ],
    ids=["invalides", "virgules", "speciales", "corrompu"],
)
def test_valeurs_invalides_ignorees(fichier, contenu):
    enregistrer(fichier, contenu)
    assert valeurs_enregistrees(reglages()) == {}


@pytest.fixture(autouse=True)
def verrou_isole(tmp_path, monkeypatch):
    """Le verrou d'instance unique ne doit pas être celui de l'utilisateur."""
    monkeypatch.setenv("XDG_RUNTIME_DIR", str(tmp_path))


class Arret(Exception):
    pass


def lancer(monkeypatch, *arguments):
    """Exécute main() jusqu'à la création de la traînée et rend ses options."""
    trainee = Mock(side_effect=Arret)
    monkeypatch.setattr(sys, "argv", ["mousetrail", *arguments])
    monkeypatch.setattr(__main__, "Trainee", trainee)
    monkeypatch.setattr(QtWidgets, "QApplication", Mock())
    with pytest.raises(Arret):
        __main__.main()
    return trainee.call_args.args[0]


def test_priorite_ligne_de_commande_puis_reglage_puis_defaut(fichier, monkeypatch):
    enregistrer(fichier, "couleur=red\nduree=2")
    opts = lancer(monkeypatch, "--couleur", "blue")
    assert (opts.couleur, opts.duree, opts.taille) == ("blue", 2.0, 10)


@pytest.mark.parametrize("arguments", [["--duree", "0"], ["--taille", "-1"], ["--couleur", "zzz"]])
def test_option_invalide_refusee(monkeypatch, arguments):
    with pytest.raises(SystemExit) as erreur:
        lancer(monkeypatch, *arguments)
    assert erreur.value.code == 2


def test_seconde_instance_refusee(monkeypatch):
    lancer(monkeypatch)
    with pytest.raises(SystemExit) as erreur:
        lancer(monkeypatch)
    assert erreur.value.code == "Mousetrail est déjà lancé."


@pytest.mark.parametrize("bouton", ["Ok", "Cancel"], ids=["ok", "annuler"])
def test_dialogue_applique_et_enregistre_seulement_sur_ok(trainee, bouton):
    avant = dict(vars(trainee.opts))
    dialogue = Configuration(trainee, reglages())
    dialogue.montrer_couleur(QtGui.QColor("#ff0000"))
    dialogue.arc_en_ciel.setChecked(True)
    dialogue.duree.setValue(1.5)
    dialogue.taille.setValue(20)
    boutons = dialogue.findChild(QtWidgets.QDialogButtonBox)
    boutons.button(getattr(QtWidgets.QDialogButtonBox.StandardButton, bouton)).click()

    choix = {"couleur": "#ff0000", "arc_en_ciel": True, "duree": 1.5, "taille": 20.0}
    ok = bouton == "Ok"
    assert vars(trainee.opts) == (choix if ok else avant)
    assert trainee.couleur.name() == (choix if ok else avant)["couleur"]
    assert valeurs_enregistrees(reglages()) == (choix if ok else {})


def test_desactiver_arrete_vide_et_masque(trainee):
    trainee.points.extend([(0, 0, 0.0), (5, 5, 0.0)])
    trainee.activer(False)
    assert not trainee.timer.isActive()
    assert not trainee.points
    assert not trainee.isVisible()
    trainee.activer(True)
    assert trainee.timer.isActive()
    assert trainee.isVisible()
