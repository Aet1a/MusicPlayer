# =====================================================================================
# app.py : assemble l'application. Lancer avec :  python main.py   (ou  python -m lecteur)
# Il ne contient que le lancement ; chaque partie est dans son module :
#  - donnees/bibliotheque.py : lecture des fichiers audio et cache CSV
#  - services/api.py         : enrichissement des métadonnées en arrière-plan
#  - interface_utilisateur/fenetre.py : interface graphique
#  - audio/lecture.py        : lecture audio
# =====================================================================================
import threading            # Pour lancer l'enrichissement API sans bloquer l'interface

#<code Alexis>
from .donnees.bibliotheque import Bibliotheque
from .services.api import completer_metadonnees
#<fin code Alexis>

#<code nolan & hendy>
from .interface_utilisateur.fenetre import creer_fenetre
from .audio.lecture import jouer, basculer_pause
#<fin code nolan & hendy>

DOSSIER_MUSIQUE = './music'


#<code Alexis>
def charger_bibliotheque():
    # Lit le dossier de musiques, met à jour le CSV, et signale les fichiers illisibles
    biblio = Bibliotheque(DOSSIER_MUSIQUE)
    biblio.importermusiques()
    biblio.sauvegarderbibliotheque()

    # Si des fichiers n'ont pas pu être lus, on les affiche dans le terminal pour le savoir
    if biblio.erreurs:
        print(f"{len(biblio.erreurs)} fichier(s) ignoré(s) :")
        for nom, message in biblio.erreurs:
            print(f"  - {nom} : {message}")

    return biblio


def lancer_enrichissement(biblio, musiques):
    # Lancement de l'enrichissement des métadonnées manquantes en arrière-plan (sans bloquer la fenêtre)
    threading.Thread(
        target=completer_metadonnees,
        args=(biblio, musiques),
        daemon=True
    ).start()
#<fin code Alexis>


#<code nolan & hendy>
def main():
    biblio = charger_bibliotheque()

    # Conversion des objets Musique en liste de dictionnaires pour découpler les données de l'UI
    musiques = [musique.extraireinformations() for musique in biblio.musiques]

    lancer_enrichissement(biblio, musiques)
    creer_fenetre(musiques, jouer, basculer_pause)
#<fin code nolan & hendy>
