#<code Alexis>
# =====================================================================================
# bibliotheque.py : la bibliothèque musicale (lecture des fichiers audio et cache CSV).
#  - Musique       : une musique et ses informations (titre, artiste, album, durée, chemin).
#  - Bibliotheque  : scanne le dossier de musiques et sauvegarde/relit le fichier CSV.
# =====================================================================================
import csv                  # Pour lire et écrire notre fichier de sauvegarde CSV
from pathlib import Path    # Pour gérer les dossiers et les chemins de fichiers facilement
from tinytag import TinyTag # Pour lire les infos cachées dans les fichiers audio (titre, artiste...)

# Les formats audio qu'on accepte (en tuple pour pouvoir tous les tester d'un coup)
EXTENSIONSAUTORISEES = ('.mp3', '.flac')

# Les noms des colonnes de notre fichier CSV
COLONNES = ['titre', 'artiste', 'album', 'duree', 'chemin']

# On sépare les colonnes avec un point-virgule parce que certains titres de musique ont une virgule
SEPARATEUR = ';'


class Musique:
    # Cette classe représente une seule musique avec toutes ses infos

    def __init__(self, chemin, donneescache=None):
        fichier = Path(chemin)
        self.chemin = str(fichier)

        if donneescache is not None:
            # Si la musique est déjà dans le CSV, on reprend ses infos directement (plus rapide)
            self.titre = donneescache['titre']
            self.artiste = donneescache['artiste']
            self.album = donneescache['album']
            self.duree = donneescache['duree']
        else:
            # Sinon, c'est une nouvelle musique : on lit ses métadonnées sur le disque avec TinyTag
            tag = TinyTag.get(self.chemin)
            # fichier.stem prend juste le nom du fichier sans l'extension du fichier si le titre n'est pas renseigné
            self.titre = tag.title or fichier.stem
            self.artiste = tag.artist or 'Artiste inconnu'
            self.album = tag.album or 'Album inconnu'
            self.duree = self.formaterduree(tag.duration)

    def formaterduree(self, secondes):
        # Transforme une durée en format minute+seconde
        if secondes is None:
            return "inconnu"

        secondes = int(round(float(secondes)))
        # divmod fait la division entière et le modulo d'un coup pour avoir les minutes et les secondes restantes
        minutes, secondesrestantes = divmod(secondes, 60)
        # :02d permet d'afficher "05" au lieu de "5" quand il y a moins de 10 secondes
        return f"{minutes}min{secondesrestantes:02d}s"

    def extraireinformations(self):
        # Renvoie les infos de la musique sous forme de dictionnaire pour le CSV et l'interface graphique
        return {
            'titre': self.titre,
            'artiste': self.artiste,
            'album': self.album,
            'duree': self.duree,
            'chemin': self.chemin
        }


class Bibliotheque:
    # Cette classe gère tout le dossier de musiques et la sauvegarde dans le CSV

    def __init__(self, dossiermusic='./music', fichiercache='bibliotheque.csv'):
        self.dossier = Path(dossiermusic)
        self.fichiercache = Path(fichiercache)
        self.musiques = []      # Liste qui va contenir tous nos objets Musique
        self.erreurs = []       # Liste pour noter les fichiers cassés sans faire planter le programme
        self.achange = False    # Sert à savoir s'il faut réécrire le CSV ou pas

    def chargercache(self):
        # Ouvre le CSV s'il existe et range chaque ligne dans un dictionnaire avec le chemin comme clé
        cache = {}
        if not self.fichiercache.exists():
            return cache

        # try/except évite que l'appli plante si le fichier CSV est corrompu ou ouvert ailleurs
        try:
            # utf-8-sig gère bien les accents sous Windows et newline='' évite les lignes vides en trop
            with self.fichiercache.open('r', encoding='utf-8-sig', newline='') as f:
                for ligne in csv.DictReader(f, delimiter=SEPARATEUR):
                    # On vérifie que la ligne a bien toutes ses colonnes
                    if all(ligne.get(col) is not None for col in COLONNES):
                        # On remet le chemin au propre pour être sûr qu'il corresponde exactement à celui du disque
                        cheminnorm = str(Path(ligne['chemin']))
                        ligne['chemin'] = cheminnorm
                        cache[cheminnorm] = ligne
        except (OSError, csv.Error, UnicodeDecodeError):
            # En cas de problème de lecture, on repart de zéro avec un cache vide
            return {}

        return cache

    def importermusiques(self):
        # Scanne le dossier ./music et remplit self.musiques
        cache = self.chargercache()
        self.musiques = []
        self.erreurs = []
        nouveauxajouts = False

        # Crée le dossier ./music s'il n'existe pas encore (ne fait rien s'il est déjà là)
        self.dossier.mkdir(parents=True, exist_ok=True)

        # On regarde chaque élément dans le dossier
        for fichier in self.dossier.iterdir():
            # On ignore les sous-dossiers et les fichiers qui ne sont pas des .mp3 ou .flac
            if not fichier.is_file() or fichier.suffix.lower() not in EXTENSIONSAUTORISEES:
                continue

            # Si un fichier mp3 est corrompu, TinyTag va planter : except attrape l'erreur et passe au suivant
            try:
                infos = cache.get(str(fichier))
                if infos is None:
                    nouveauxajouts = True

                self.musiques.append(Musique(fichier, infos))
            except Exception as e:
                self.erreurs.append((fichier.name, str(e)))

        # On compare l'ensemble (set) des chemins avant et après pour voir si un fichier a été supprimé
        cheminsactuels = {m.chemin for m in self.musiques}
        self.achange = nouveauxajouts or set(cache) != cheminsactuels

    def sauvegarderbibliotheque(self, forcer=False):
        # Sauvegarde dans le CSV si un fichier a été ajouté/supprimé ou si l'API a mis à jour des tags
        if not forcer and not self.achange and self.fichiercache.exists():
            return

        with self.fichiercache.open('w', encoding='utf-8-sig', newline='') as f:
            ecriture = csv.DictWriter(f, fieldnames=COLONNES, delimiter=SEPARATEUR)
            ecriture.writeheader()
            for musique in self.musiques:
                ecriture.writerow(musique.extraireinformations())
#<fin code Alexis>
