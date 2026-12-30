"""Dialogue de configuration et réglages enregistrés."""

from .demarrage import activer_demarrage, demarrage_actif
from .qt import QtGui, QtWidgets


class Configuration(QtWidgets.QDialog):
    def __init__(self, fenetre, reglages):
        super().__init__()
        self.fenetre = fenetre
        self.reglages = reglages
        self.setWindowTitle("Configuration de mousetrail")
        opts = fenetre.opts

        self.bouton_couleur = QtWidgets.QPushButton()
        self.bouton_couleur.clicked.connect(self.choisir_couleur)
        self.montrer_couleur(QtGui.QColor(opts.couleur))
        self.arc_en_ciel = QtWidgets.QCheckBox()
        self.arc_en_ciel.setChecked(opts.arc_en_ciel)
        self.duree = self.champ_nombre(opts.duree, 60)
        self.taille = self.champ_nombre(opts.taille, 1000)
        self.au_demarrage = QtWidgets.QCheckBox()
        self.au_demarrage.setChecked(demarrage_actif())

        b = QtWidgets.QDialogButtonBox.StandardButton
        boutons = QtWidgets.QDialogButtonBox(b.Ok | b.Cancel)
        boutons.button(b.Cancel).setText("Annuler")
        boutons.accepted.connect(self.accept)
        boutons.rejected.connect(self.reject)
        self.accepted.connect(self.appliquer)

        formulaire = QtWidgets.QFormLayout(self)
        formulaire.addRow("Couleur", self.bouton_couleur)
        formulaire.addRow("Arc-en-ciel", self.arc_en_ciel)
        formulaire.addRow("Durée (s)", self.duree)
        formulaire.addRow("Taille (px)", self.taille)
        formulaire.addRow("Lancer à l'ouverture de session", self.au_demarrage)
        formulaire.addRow(boutons)

    def champ_nombre(self, valeur, maximum):
        champ = QtWidgets.QDoubleSpinBox()
        champ.setRange(0.01, maximum)
        champ.setValue(valeur)
        return champ

    def montrer_couleur(self, couleur):
        self.couleur = couleur
        pastille = QtGui.QPixmap(16, 16)
        pastille.fill(couleur)
        self.bouton_couleur.setIcon(QtGui.QIcon(pastille))
        self.bouton_couleur.setText(couleur.name())

    def choisir_couleur(self):
        couleur = QtWidgets.QColorDialog.getColor(self.couleur, self, "Couleur")
        if couleur.isValid():
            self.montrer_couleur(couleur)

    def appliquer(self):
        valeurs = {
            "couleur": self.couleur.name(),
            "arc_en_ciel": self.arc_en_ciel.isChecked(),
            "duree": self.duree.value(),
            "taille": self.taille.value(),
        }
        for cle, valeur in valeurs.items():
            setattr(self.fenetre.opts, cle, valeur)
            self.reglages.setValue(cle, valeur)
        self.fenetre.couleur = self.couleur
        # Sans changement, le fichier existant (et ses retouches) est laissé tel quel.
        if self.au_demarrage.isChecked() != demarrage_actif():
            activer_demarrage(self.au_demarrage.isChecked())


def valeurs_enregistrees(reglages):
    """Réglages sauvegardés, sans les valeurs invalides."""

    def positif(v):
        return 0 < v < float("inf")

    valeurs = {}
    for cle, genre, valide in (
        ("couleur", str, lambda v: QtGui.QColor(v).isValid()),
        ("arc_en_ciel", bool, lambda v: True),
        ("duree", float, positif),
        ("taille", float, positif),
    ):
        if reglages.contains(cle):
            try:
                valeur = reglages.value(cle, type=genre)
            except TypeError:  # valeur illisible
                continue
            # type= laisse passer les listes (valeur contenant une virgule)
            if isinstance(valeur, genre) and valide(valeur):
                valeurs[cle] = valeur
    return valeurs
