#<code Alexis>
# =====================================================================================
# playlist.py : gestion des playlists (créer, renommer, supprimer, ajouter/retirer des
# musiques) avec sauvegarde automatique dans un fichier JSON.
#  - Une playlist = un nom + une liste de chemins de fichiers. On ne copie pas les infos des
#    musiques (titre, artiste...) : elles restent dans la bibliothèque (script.py).
#  - Tout est rangé dans un dictionnaire :  { "Rock": ["music/a.mp3", "music/b.mp3"], ... }
#    Le nom sert de clé, donc deux playlists ne peuvent pas avoir le même nom.
#  - Après chaque modification, on sauvegarde dans playlists.json : rien n'est perdu à la
#    fermeture. Au lancement suivant, charger() relit ce fichier.
#  - Les erreurs de l'utilisateur (nom vide, playlist inexistante...) lèvent une ValueError.
#    Les cas "normaux" (musique déjà présente...) renvoient True/False.
# =====================================================================================
import json                 # Pour écrire/lire les playlists dans un fichier texte (format JSON)
import os                   # Pour os.replace : remplacer un fichier d'un seul coup
from pathlib import Path    # Pour manipuler les chemins de fichiers (comme dans script.py)


class GestionnairePlaylists:

    def __init__(self, fichier='playlists.json'):
        self.fichier = Path(fichier)   # où sont sauvegardées les playlists
        self.playlists = {}            # nom de la playlist + liste de chemins

    def _chemins_de(self, nom_playlist):
        # Renvoie la liste de chemins d'une playlist, ou lève une erreur si elle n'existe pas.
        if nom_playlist not in self.playlists:
            raise ValueError(f"La playlist '{nom_playlist}' n'existe pas.")
        return self.playlists[nom_playlist]

    def creer(self, nom_playlist):
        nom_playlist = nom_playlist.strip()   # enlève les espaces au début et à la fin
        if not nom_playlist:
            raise ValueError("Le nom de la playlist est vide.")
        if nom_playlist in self.playlists:
            raise ValueError(f"La playlist '{nom_playlist}' existe déjà.")
        self.playlists[nom_playlist] = []
        self.sauvegarder()

    def supprimer(self, nom_playlist):
        # Supprime la playlist (pas les fichiers musicaux). True si supprimée, False sinon.
        if nom_playlist not in self.playlists:
            return False
        del self.playlists[nom_playlist]
        self.sauvegarder()
        return True

    
    def ajouter_musique(self, nom_playlist, chemin):
        # Ajoute à la fin de la playlist, sans doublon. True si ajoutée, False si déjà présente.
        chemins_playlist = self._chemins_de(nom_playlist)
        if chemin in chemins_playlist:
            return False
        chemins_playlist.append(chemin)
        self.sauvegarder()
        return True

    def retirer_musique(self, nom_playlist, chemin):
        # Retire la musique de la playlist (pas du disque). True si retirée, False si absente.
        chemins_playlist = self._chemins_de(nom_playlist)
        if chemin not in chemins_playlist:
            return False
        chemins_playlist.remove(chemin)
        self.sauvegarder()
        return True

    def musiques_de(self, nom_playlist, toutes_les_musiques):
        # Transforme les chemins d'une playlist en musiques complètes (titre, artiste...)
        # prises dans la liste de dictionnaires de script.py, dans l'ordre de la playlist.
        musique_par_chemin = {m['chemin']: m for m in toutes_les_musiques}
        return [musique_par_chemin[c] for c in self._chemins_de(nom_playlist)
                if c in musique_par_chemin]

    def pour_affichage(self):
        # Format attendu par l'interface (comme pour les albums) : le champ 'artiste'
        # sert ici à afficher le nombre de morceaux.
        return [{'nom': nom, 'artiste': f"{len(chemins)} morceau(x)"}
                for nom, chemins in self.playlists.items()]

    def charger(self, chemins_existants=None):
        # Lit playlists.json au lancement. chemins_existants = chemins présents dans la
        # bibliothèque : on retire des playlists les fichiers qui n'existent plus.
        self.playlists = {}
        try:
            with self.fichier.open('r', encoding='utf-8') as fichier_json:
                contenu_json = json.load(fichier_json)
        except (OSError, ValueError):   # pas de fichier (1er lancement) ou JSON invalide
            return
        if not isinstance(contenu_json, dict):
            return
        for nom, chemins in contenu_json.items():
            if not isinstance(chemins, list):   # entrée abîmée : on l'ignore
                continue
            if chemins_existants is not None:
                chemins = [c for c in chemins if c in chemins_existants]
            self.playlists[nom] = chemins

    def sauvegarder(self):
        # Écrit les playlists dans playlists.json. True si ça a marché, False sinon.
        # Écriture "en deux temps" : on écrit d'abord dans un fichier temporaire, puis on le renomme.
        # Si le programme plante PENDANT l'écriture, l'ancien playlists.json reste intact
        # (on n'a jamais un fichier à moitié écrit).
        fichier_temporaire = self.fichier.with_suffix('.tmp')
        try:
            with fichier_temporaire.open('w', encoding='utf-8') as fichier_json:
                json.dump(self.playlists, fichier_json, ensure_ascii=False, indent=2)
            os.replace(fichier_temporaire, self.fichier)   # remplace l'ancien fichier d'un seul coup
        except OSError:
            return False
        return True
#<fin code Alexis>
