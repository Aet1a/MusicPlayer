#<code samy>
# Regroupe les musiques par album
class GestionnaireAlbums:

    def __init__(self):
        # { "Nom de l'album": [musique, musique, ...] }
        self.albums = {}

    def construire(self, toutes_les_musiques):
        # Reconstruit les albums à partir de la liste de dictionnaires de script.py.
        # À rappeler à chaque affichage : api.py complète les albums en arrière-plan.

        # Étape 1 : on regroupe par nom d'album, en gardant aussi le détail par artiste principal.
        # tous[album]      = toutes les musiques de cet album (dans l'ordre d'origine)
        # par_artiste[album] = { artiste principal : musiques de cet artiste }
        tous = {}
        par_artiste = {}
        for musique in toutes_les_musiques:
            album = musique.get('album') or 'Album inconnu'
            # Artiste principal : s'il y en a plusieurs ("A; B"), on garde le premier
            artiste = (musique.get('artiste') or 'Artiste inconnu').split(';')[0].strip()
            tous.setdefault(album, []).append(musique)
            par_artiste.setdefault(album, {}).setdefault(artiste, []).append(musique)

        # Étape 2 : un album n'est coupé par artiste que si le même nom est utilisé par
        # plusieurs artistes (ex : "Greatest Hits"). "Album inconnu" reste un seul groupe.
        self.albums = {}
        for album, musiques in tous.items():
            artistes = par_artiste[album]
            if len(artistes) == 1 or album == 'Album inconnu':
                self.albums[album] = musiques
            else:
                for artiste, musiques_artiste in artistes.items():
                    self.albums[f"{album} ({artiste})"] = musiques_artiste

    def musiques_de(self, nom_album):
        return self.albums.get(nom_album, [])

    def pour_affichage(self):
        # Même format que pour les playlists : 'nom' et 'artiste' (ici artiste + nombre de morceaux)
        return [
            {
                'nom': nom,
                'artiste': f"{musiques[0].get('artiste') or 'Artiste inconnu'} · {len(musiques)} morceau(x)"
            }
            for nom, musiques in self.albums.items()
            if musiques
        ]