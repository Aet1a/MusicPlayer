#<code Alexis>
# Importation de la fonction permettant de lancer la lecture audio d'un fichier
from .lecture import jouer


class Navigateur:
    # Gère la position de lecture (index) dans la liste de musiques
    def __init__(self):
        # Indice de la musique en cours de lecture (commence au premier morceau par défaut)
        self.indexactuel = 0

    def musiquesuivante(self, listemusiques):
        # Sécurité anti-crash : évite une division par zéro (% 0) si le dossier est vide
        if len(listemusiques) == 0:
            return

        # L'opérateur modulo (%) permet de revenir automatiquement à l'index 0 après la dernière musique
        self.indexactuel = (self.indexactuel + 1) % len(listemusiques)

        # Récupération du chemin du fichier suivant et lancement de la lecture
        cheminsuivant = listemusiques[self.indexactuel]["chemin"]
        jouer(cheminsuivant)

    def musiqueprecedente(self, listemusiques):
        # Sécurité anti-crash si la bibliothèque ne contient aucune musique
        if len(listemusiques) == 0:
            return

        # En Python, (-1) % len renvoie directement au dernier élément de la liste (boucle arrière)
        self.indexactuel = (self.indexactuel - 1) % len(listemusiques)

        # Récupération du chemin du fichier précédent et lancement de la lecture
        cheminprecedent = listemusiques[self.indexactuel]["chemin"]
        jouer(cheminprecedent)

    def synchroniserindex(self, cheminclique, listemusiques):
        # Parcours de la liste pour retrouver la position exacte du morceau cliqué
        for i in range(len(listemusiques)):
            if listemusiques[i]["chemin"] == cheminclique:
                self.indexactuel = i
                break  # Arrête la boucle dès que la musique est trouvée

    #<code samy>
    def chemin_suivant(self, listemusiques):
        # Renvoie le chemin du morceau suivant SANS le lancer (utile pour le donner à pygame.mixer.music.queue)
        if len(listemusiques) == 0:
            return None

        # Même logique que musiquesuivante : le modulo (%) revient au début après le dernier morceau
        # On ne modifie PAS self.indexactuel : le morceau n'est pas encore en cours de lecture
        return listemusiques[(self.indexactuel + 1) % len(listemusiques)]["chemin"]
    #<fin code samy>


# On crée l'objet navigateur une seule fois ici pour pouvoir le réutiliser dans l'interface (affichage.py)
mon_navigateur = Navigateur()
#<fin code Alexis>
