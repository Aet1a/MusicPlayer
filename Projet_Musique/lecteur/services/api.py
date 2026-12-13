#<code Alexis>
# =====================================================================================
# api.py : complète les informations manquantes (artiste, album) en les cherchant sur internet.
import json                 # Pour lire les réponses des sites (format JSON)
import urllib.error         # Pour reconnaître les erreurs d'internet (site qui refuse, pas de connexion)
import urllib.parse         # Pour fabriquer les adresses de recherche
import urllib.request       # Pour interroger les sites


def nettoyer_titre(titre):
    # Les titres téléchargés contiennent du "bruit" qui empêche de retrouver le morceau.
    # On le retire étape par étape avec des méthodes de texte simples.
    # Exemple : "12. Daft Punk - One More Time (Official Audio)" -> "Daft Punk - One More Time"

    # 1. numéro de piste au début : "12. Titre" -> "Titre"
    debut, point, reste = titre.partition(". ")   # coupe au premier ". "
    if point and debut.isdigit():                  # isdigit : il n'y a que des chiffres avant le point
        titre = reste

    # 2. tout ce qui suit un "|"
    titre = titre.split("|")[0].split("｜")[0]

    # 3. guillemets "larges"
    titre = titre.replace("＂", "")

    # 4. on enlève ce qui est entre parenthèses ou crochets : (Official Video), [HD]
    for ouvrant, fermant in (("(", ")"), ("[", "]")):
        while ouvrant in titre and fermant in titre:
            debut = titre.find(ouvrant)
            fin = titre.find(fermant, debut)
            if fin == -1:
                break
            titre = titre[:debut].rstrip() + titre[fin + 1:]   # on garde ce qu'il y a avant et après

    # 5. mots-clés de fin de titre : on coupe à partir de leur position
    for mot in (" - remaster", " - official", " - live", " official"):
        position = titre.lower().find(mot)   # lower : on ignore majuscules/minuscules
        if position != -1:
            titre = titre[:position]
    return titre.strip()


def lire_json(adresse):
    # Interroge un site et renvoie sa réponse sous forme de dictionnaire Python.
    # Le "User-Agent" dit au site qui lui parle (c'est poli, et certains sites l'exigent).
    requete = urllib.request.Request(adresse, headers={"User-Agent": "LecteurMusiqueL2/0.1"})
    with urllib.request.urlopen(requete, timeout=5) as reponse:   # timeout : on n'attend pas plus de 5 s
        return json.load(reponse)


def resultats_itunes(titre, artiste):
    # Envoie la recherche à iTunes. Renvoie une liste de (artiste, album, nom du morceau).
    # urlencode fabrique la fin de l'adresse : term=...&entity=song&limit=5 (on garde 5 résultats au maximum)
    parametres = urllib.parse.urlencode({"term": f"{artiste} {titre}".strip(), "entity": "song", "limit": 5})
    donnees = lire_json("https://itunes.apple.com/search?" + parametres)
    resultats = []
    for r in donnees.get("results", []):   # .get(..., []) : si la clé manque, on obtient une liste vide
        resultats.append((r.get("artistName", ""), r.get("collectionName", ""), r.get("trackName", "")))
    return resultats


def resultats_deezer(titre, artiste):
    # Même principe avec Deezer (autre site, autre format de réponse, mais on renvoie la même chose).
    recherche = f'track:"{titre}"'
    if artiste:
        recherche += f' artist:"{artiste}"'
    donnees = lire_json("https://api.deezer.com/search?" + urllib.parse.urlencode({"q": recherche, "limit": 5}))
    resultats = []
    for r in donnees.get("data", []):
        resultats.append((r["artist"]["name"], r["album"]["title"], r.get("title", "")))
    return resultats


def chercher(titre, artiste):
    # Cherche un morceau sur iTunes puis, en secours, sur Deezer. Renvoie (artiste, album) ou None.
    # artiste vaut "" quand on ne le connaît pas.
    for source in (resultats_itunes, resultats_deezer):   # on essaie les sites dans cet ordre
        try:
            resultats = source(titre, artiste)
        except urllib.error.HTTPError:
            continue   # le site a refusé la requête (trop de demandes...) : on essaie l'autre
        for nom_artiste, album, morceau in resultats:
            # Un site peut répondre à côté : on n'accepte un résultat que si c'est bien le même
            # morceau (et le même artiste si on le connaît).
            meme_titre = titre.lower() in morceau.lower() or morceau.lower() in titre.lower()
            meme_artiste = artiste.lower() in nom_artiste.lower()   # toujours vrai si artiste vaut ""
            if album and meme_titre and meme_artiste:
                return nom_artiste, album
    return None   # rien trouvé sur aucun des deux sites


def trouver_metadonnees(titre_brut, artiste_tag):
    # Les fichiers téléchargés ont souvent le nom de la chaîne YouTube à la place de l'artiste dans
    # leurs tags. Mais le titre ressemble souvent à "Artiste - Titre" : on essaie donc d'abord de
    # lire l'artiste directement dans le titre.
    titre = nettoyer_titre(titre_brut)

    # Essai 1 : titre de la forme "Artiste - Titre", ou l'inverse "Titre - Artiste"
    if " - " in titre:
        gauche, droite = titre.split(" - ", 1)   # coupe au premier " - " seulement
        for morceau, artiste in ((droite, gauche), (gauche, droite)):   # on essaie les deux sens
            resultat = chercher(morceau.strip(), artiste.strip())
            if resultat:
                return resultat

    # Essai 2 : le titre avec l'artiste du tag, puis le titre tout seul (dernier recours)
    if artiste_tag:
        resultat = chercher(titre, artiste_tag.split(';')[0].strip())   # s'il y en a plusieurs, on prend le 1er
        if resultat:
            return resultat
    return chercher(titre, "")


def enregistrer(biblio):
    # achange=True oblige script.py à réécrire le CSV (sinon il pense qu'il n'y a rien de nouveau)
    biblio.achange = True
    biblio.sauvegarderbibliotheque()


def completer_metadonnees(biblio, dictionnaires):
    # Fonction principale, lancée dans un thread (voir script.py) pour ne pas bloquer la fenêtre.
    # Elle parcourt les musiques et complète celles dont l'album ou l'artiste est inconnu.
    # "dictionnaires" = la liste que l'interface affiche : on la met à jour en même temps que les objets.
    modifications = 0
    for musique, dico in zip(biblio.musiques, dictionnaires):   # zip : parcourt les deux listes ensemble
        artiste_inconnu = musique.artiste == 'Artiste inconnu'
        album_inconnu = musique.album == 'Album inconnu'
        if not artiste_inconnu and not album_inconnu:
            continue   # rien à compléter pour cette musique

        artiste_tag = '' if artiste_inconnu else musique.artiste
        try:
            resultat = trouver_metadonnees(musique.titre, artiste_tag)
        except OSError:
            break      # pas de connexion : on arrête tout, on réessaiera au prochain lancement
        except (ValueError, KeyError, TypeError):
            continue   # réponse inattendue du site : on passe à la musique suivante
        if resultat is None:
            continue   # rien trouvé : on garde "inconnu"

        nom_artiste, album = resultat
        # Si l'artiste du tag ne correspond pas à celui trouvé (ex : nom d'une chaîne YouTube), on le remplace
        if artiste_inconnu or musique.artiste.split(';')[0].strip().lower() not in nom_artiste.lower():
            musique.artiste = nom_artiste
        if album_inconnu:
            musique.album = album
        dico.update(musique.extraireinformations())   # met à jour ce que voit l'interface

        modifications += 1
        if modifications % 10 == 0:
            enregistrer(biblio)   # sauvegarde régulière : rien n'est perdu si on ferme l'appli en cours de route

    if modifications % 10 != 0:   # sauvegarde finale (s'il reste des modifications non enregistrées)
        enregistrer(biblio)
#<fin code Alexis>
