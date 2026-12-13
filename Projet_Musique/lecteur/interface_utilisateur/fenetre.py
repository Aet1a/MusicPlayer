#<code nolan & hendy>

# fenetre.py : la fenêtre principale (fonction creer_fenetre), section 5 du sommaire d'origine.
# Les sections 1 à 4 sont dans theme.py (configuration) et widgets.py (cartes, lignes, boutons).

# ==============================================================================
#  SOMMAIRE DE creer_fenetre()
# ==============================================================================
#       5.1  Création de la fenêtre <nolan>
#       5.2  États (playlists, pagination) <nolan>
#       5.3  Logique de lecture (pause, lecture, morceau suivant/précédent) <nolan>
#       5.4  Logique de la barre de progression <hendy>
#       5.5  Logique de navigation, recherche et playlists <nolan>
#       5.6  Interface : grille principale <nolan>
#       5.7  Interface : barre latérale <nolan>
#       5.8  Interface : zone principale (recherche + contenu) <nolan>
#       5.9  Interface : lecteur musical (infos, commandes, progression, volume) <hendy>
#       5.10 Liaisons d'événements et lancement <nolan>
# ==============================================================================

import difflib
import tkinter as tk

import customtkinter as ctk

from ..donnees.playlist import GestionnairePlaylists
from ..donnees.album import GestionnaireAlbums
from ..audio import lecture as lecture_mod
from ..audio.navigation import mon_navigateur
from ..audio.lecture import (changement_volume, definir_fournisseur, position_lecture, positionner_lecture, preparer_suivant, verifier_fin_morceau)
from .theme import (BG, BUTTON, FONT, FRAME, SECONDARY, SIDEBAR, TEXT)
from .widgets import afficher_albums, afficher_titre, creer_bouton


# -------------------------------
# 5. CREATION DE LA FENETRE
# -------------------------------
# NOTE SUR L'ORGANISATION : toutes les fonctions ci-dessous sont définies AVANT
# les widgets. Elles utilisent des widgets créés plus bas (bouton_pause, search,
# music_frame...), ce qui est valable en Python car ces noms ne sont lus qu'au
# moment où la fonction est appelée (donc après la construction de l'interface).
# L'ordre de création des widgets, lui, est important : il détermine la
# disposition (pack) et l'empilement (le lecteur doit rester au-dessus).


def creer_fenetre(musiques, jouer, basculer_pause):

    # ==========================================================================
    # 5.1 CREATION DE LA FENETRE
    # ==========================================================================

    fenetre = ctk.CTk()
    fenetre.title("Projet Musique")
    fenetre.geometry("1100x700")
    fenetre.configure(fg_color=BG)

    # ==========================================================================
    # 5.2 ETATS (variables partagées par les fonctions de la fenêtre)
    # ==========================================================================

    # Les playlists viennent de playlist.py (sauvegarde dans playlists.json).
    gestionnaire = GestionnairePlaylists()
    gestionnaire.charger({m["chemin"] for m in musiques})

    # Les albums viennent de album.py (regroupement des musiques par album).
    gestionnaire_albums = GestionnaireAlbums()

    # Nom de la playlist actuellement ouverte.
    playlist_ouverte = None
    
    # Nom de l'album actuellement ouvert.
    album_ouvert = None
        
    # Liste dans laquelle on navigue (précédent / suivant / enchaînement automatique).
    # Au départ : toute la bibliothèque. Elle change quand on lance une musique
    # depuis un album ou une playlist.
    file_lecture = musiques

    # Nombre maximal de lignes de musique créées en une seule fois.
    # On peut augmenter ou diminuer cette valeur selon les performances.
    NB_MUSIQUES_PAR_PAGE = 15

    # Résultats de recherche musicaux, stockés sous forme de données.
    musiques_filtrees = []

    # Nombre de musiques déjà affichées parmi les résultats filtrés.
    index_musiques_affichees = 0

    # Référence vers le bouton « Afficher plus ».
    bouton_plus = None

    # Identifiant du traitement de recherche différé avec after().
    recherche_planifiee = None

    # ==========================================================================
    # 5.3 LOGIQUE DE LECTURE
    # --------------------------------------------------------------------------
    # Gère l'état lecture/pause, le lancement d'une musique, le volume,
    # l'enchaînement automatique des morceaux et les boutons précédent/suivant.
    # ==========================================================================

    # musique_lancee : une musique a-t-elle déjà été lancée ?
    # en_lecture : la musique est-elle en cours de lecture (et non en pause) ?
    musique_lancee = False
    en_lecture = False

    def definir_lecture(etat):
        """Met à jour l'état de lecture et l'icône du bouton (⏸ ou ▶)."""

        nonlocal en_lecture

        en_lecture = etat
        bouton_pause.configure(text="⏸" if etat else "▶")

    def pause_lecture():
        """Met en pause ou reprend la lecture, puis change l'icône."""

        # Rien à mettre en pause tant qu'aucune musique n'a été lancée.
        if not musique_lancee:
            return

        basculer_pause()
        definir_lecture(not en_lecture)


    # Synchronise l'index du navigateur avant de jouer une musique.
    def jouer_selectionnee(chemin):
        nonlocal musique_lancee, file_lecture
        # On navigue désormais dans la liste d'où vient le clic (album, playlist ou bibliothèque).
        file_lecture = liste_courante()
        mon_navigateur.synchroniserindex(chemin, file_lecture)
        jouer(chemin)
        musique_lancee = True
        definir_lecture(True)
        actualiser_musique()

    # Applique la valeur du curseur de volume au moteur de lecture.
    def change_vol(_=None):
        changement_volume(volume.get())

    # Indique au moteur de lecture comment obtenir le chemin du morceau suivant.
    definir_fournisseur(lambda: mon_navigateur.chemin_suivant(file_lecture))

    # Appelée régulièrement : détecte la fin d'un morceau et passe au suivant.
    def surveiller_fin_morceau():
        nouveau = verifier_fin_morceau()
        if nouveau:
            mon_navigateur.synchroniserindex(nouveau, file_lecture)
            preparer_suivant()
            actualiser_musique()

        elif en_lecture and not lecture_mod.musique_chargee:
            musique_suivante()   # la queue n'a pas marché : on lance le suivant nous-mêmes

    # ---- Commandes des boutons précédent / suivant ----

    def musique_precedente():
        nonlocal musique_lancee
        mon_navigateur.musiqueprecedente(file_lecture)
        musique_lancee = True
        definir_lecture(True)
        actualiser_musique()


    def musique_suivante():
        nonlocal musique_lancee
        mon_navigateur.musiquesuivante(file_lecture)
        musique_lancee = True
        definir_lecture(True)
        actualiser_musique()

    # ==========================================================================
    # 5.4 LOGIQUE DE LA BARRE DE PROGRESSION <Hendy>
    # --------------------------------------------------------------------------
    # Formatage du temps, lecture de la durée du morceau, gestion du
    # glissement du curseur et actualisation périodique de la barre.
    # ==========================================================================

    # Convertit une durée en secondes au format lisible MM:SS.
    # max(0, ...) évite d'afficher une valeur négative.
    def formater_temps(secondes):
        """Convertit un nombre de secondes en minutes et secondes."""

        secondes = max(0, int(secondes))
        return f"{secondes // 60:02d}:{secondes % 60:02d}"


    # Lit la durée du morceau actuellement sélectionné.
    # Elle est stockée comme "MMminSSs" et doit être convertie
    # en secondes. Si elle est inconnue, retourne None.
    def duree_actuelle_secondes():
        """Retourne la durée actuelle en secondes, ou None si inconnue."""

        if file_lecture and 0 <= mon_navigateur.indexactuel < len(file_lecture):

            duree = file_lecture[mon_navigateur.indexactuel]["duree"]

            if duree != "inconnu":
                minutes, secondes = duree.removesuffix("s").split("min")
                return int(minutes) * 60 + int(secondes)

        return None


    # Ces variables empêchent la barre automatique d'écraser
    # la position choisie pendant que l'utilisateur la déplace.
    glissement_en_cours = False
    position_cible = None

    # Mémorise la position visée : la valeur du curseur va de 0
    # (début) à 1 (fin) et est convertie en secondes.
    def memoriser_position(valeur):
        """Convertit la valeur du curseur en position de lecture cible."""

        nonlocal position_cible

        duree_secondes = duree_actuelle_secondes()

        if duree_secondes is not None:
            position_cible = duree_secondes * valeur
            temps_ecoule.configure(text=formater_temps(position_cible))


    # Appelé au début du glissement : bloque temporairement les
    # mises à jour automatiques de la barre et du temps écoulé.
    def commencer_glissement(_evenement):
        """Indique que l'utilisateur déplace le curseur."""

        nonlocal glissement_en_cours

        glissement_en_cours = True


    # Appelé au relâchement du curseur : positionne réellement
    # la lecture et réinitialise la position cible mémorisée.
    def terminer_glissement(_evenement):
        """Applique la position choisie lorsque l'utilisateur relâche le curseur."""

        nonlocal glissement_en_cours, position_cible

        glissement_en_cours = False

        if position_cible is not None:
            positionner_lecture(position_cible)
            position_cible = None


    # Synchronise périodiquement la barre avec la position réelle
    # de lecture et vérifie aussi la fin du morceau.
    def actualiser_progression():
        """Actualise la position du curseur pendant la lecture."""
        # Vérifie si le morceau est terminé pour passer au suivant.
        surveiller_fin_morceau()
        # Récupère la durée totale et la position actuelle en ms.
        duree_secondes = duree_actuelle_secondes()
        position_ms = position_lecture()

        # Actualise l'étiquette de droite selon la durée connue.
        if duree_secondes is not None:
            temps_total.configure(text=formater_temps(duree_secondes))
        else:
            temps_total.configure(text="--:--")

        # Pendant un glissement, memoriser_position() gère déjà
        # l'affichage du temps et cette mise à jour doit être ignorée.
        if not glissement_en_cours:
            temps_ecoule.configure(
                text=formater_temps(position_ms / 1000 if position_ms >= 0 else 0)
            )

        # Convertit la position en millisecondes en fraction de 0 à 1.
        # Si la position ou la durée est inconnue, remet la barre à zéro.
        if not glissement_en_cours:

            if duree_secondes and position_ms >= 0:
                progression.set(
                    min(position_ms / (duree_secondes * 1000), 1)
                )
            else:
                progression.set(0)

        # Planifie la prochaine actualisation dans 200 ms.
        fenetre.after(200, actualiser_progression)

    # ==========================================================================
    # 5.5 LOGIQUE DE NAVIGATION, RECHERCHE ET PLAYLISTS
    # --------------------------------------------------------------------------
    # - correspondance : recherche approximative (tolère les fautes de frappe)
    # - afficher_prochain_lot : pagination des musiques (15 par 15)
    # - rechercher / programmer_recherche : filtrage de la catégorie affichée
    # - afficher_section : changement de catégorie (musiques / albums / ...)
    # - fonctions playlists : créer, ouvrir, supprimer, ajouter, retirer
    # ==========================================================================

    # La catégorie active est mémorisée pour savoir quoi filtrer.
    # Au lancement, la catégorie sélectionnée est « musiques ».
    section_actuelle = "musiques"
    
    def musiques_de_album(nom):
        """Retourne les musiques de l'album."""
        return gestionnaire_albums.musiques_de(nom)

    def ouvrir_album(nom):
        """Ouvre un album (appelée au clic sur sa carte)."""

        nonlocal album_ouvert

        album_ouvert = nom
        afficher_section("album")
        
    def liste_courante():
        """Retourne la liste de musiques de la section actuellement affichée."""

        if section_actuelle == "playlist":
            return gestionnaire.musiques_de(playlist_ouverte, musiques)
        if section_actuelle == "album":
            return musiques_de_album(album_ouvert)
        return musiques

    def correspondance(recherche, texte):
        return recherche.lower() in texte.lower() or bool(
            difflib.get_close_matches(
                recherche.lower(),
                texte.lower().split(),
                n=1,
                cutoff=0.8
            )
        )

    def afficher_prochain_lot():
        """Ajoute les 15 musiques suivantes dans la liste visible."""

        nonlocal index_musiques_affichees, bouton_plus

        # Retirer le bouton précédent avant de le recréer si nécessaire.
        if bouton_plus is not None:
            bouton_plus.destroy()
            bouton_plus = None

        # Calculer la tranche des prochains résultats à afficher.
        debut = index_musiques_affichees
        fin = debut + NB_MUSIQUES_PAR_PAGE
        lot = musiques_filtrees[debut:fin]

        # Créer une ligne graphique pour chaque musique de ce lot seulement.
        for musique in lot:
            # Dans une playlist : bouton « ✕ » pour retirer. Sinon : « + » pour ajouter.
            if section_actuelle == "playlist":
                actions = [("✕", retirer_de_playlist)]
            else:
                actions = [("+", menu_ajouter)]
            afficher_titre(
                music_frame,
                musique,
                jouer_selectionnee,
                actions
            )

        # Mettre à jour l'index sans dépasser le nombre de résultats.
        index_musiques_affichees = min(fin, len(musiques_filtrees))

        # S'il reste des musiques, ajouter le bouton pour charger la suite.
        if index_musiques_affichees < len(musiques_filtrees):
            bouton_plus = ctk.CTkButton(
                music_frame,
                text="Afficher plus",
                command=afficher_prochain_lot,
                fg_color=BUTTON,
                hover_color="#444444",
                text_color=TEXT
            )
            bouton_plus.pack(pady=15)

    def rechercher(event=None):
        """Filtre uniquement la catégorie actuellement affichée."""

        nonlocal index_musiques_affichees
        nonlocal musiques_filtrees
        nonlocal bouton_plus
        nonlocal recherche_planifiee

        # La recherche différée vient d'être exécutée.
        recherche_planifiee = None

        # Récupérer le texte, sans tenir compte des majuscules/minuscules.
        texte = search.get().lower().strip()

        if section_actuelle in ("musiques", "playlist", "album"):
            for widget in music_frame.winfo_children():
                widget.destroy()

            bouton_plus = None

            source = liste_courante()

            # Filtrer toutes les données, sans créer tous les widgets. Utilise la fonction correspondance qui vérifie si le contenu de la barre de recherche ressemble à peu près au titre ou à l'artiste
            musiques_filtrees = [
                musique for musique in source
                if correspondance(texte, musique["titre"])
                or correspondance(texte, musique["artiste"])
            ]

            # Une nouvelle recherche recommence au premier résultat.
            index_musiques_affichees = 0

            # Afficher seulement le premier groupe de 15 résultats.
            afficher_prochain_lot()

        elif section_actuelle == "albums":
            # Effacer uniquement les anciennes cartes d'albums.
            for widget in albums_frame.winfo_children():
                widget.destroy()

            # Un clic sur une carte ouvre l'album.
            # Les albums sont reconstruits à chaque affichage (api.py les complète en arrière-plan).
            gestionnaire_albums.construire(musiques)
            afficher_albums(
                albums_frame,
                gestionnaire_albums.pour_affichage(),
                texte,
                ouvrir_album
            )

        elif section_actuelle == "playlists":
            # Effacer uniquement les anciennes cartes de playlists.
            for widget in playlists_frame.winfo_children():
                widget.destroy()

            # Les playlists utilisent ici les clés « nom » et « artiste » (nombre de morceaux).
            # Un clic sur une carte ouvre la playlist.
            afficher_albums(
                playlists_frame,
                gestionnaire.pour_affichage(),
                texte,
                ouvrir_playlist
            )

    def programmer_recherche(event=None):
        """Attend 200 ms après la dernière frappe avant de filtrer."""

        nonlocal recherche_planifiee

        # Annuler le traitement précédent s'il n'a pas encore été exécuté.
        if recherche_planifiee is not None:
            fenetre.after_cancel(recherche_planifiee)

        # La recherche sera lancée 200 ms après la dernière frappe.
        recherche_planifiee = fenetre.after(200, rechercher)

    def afficher_section(section):
        """Masque les catégories et affiche uniquement celle demandée."""

        nonlocal section_actuelle, recherche_planifiee

        # Annuler une recherche en attente avant de changer de catégorie.
        if recherche_planifiee is not None:
            fenetre.after_cancel(recherche_planifiee)
            recherche_planifiee = None

        section_actuelle = section

        # Cacher les trois catégories.
        albums_title.pack_forget()
        albums_frame.pack_forget()
        playlists_title.pack_forget()
        playlists_bar.pack_forget()
        playlist_bar.pack_forget()
        album_bar.pack_forget()
        playlists_frame.pack_forget()
        music_title.pack_forget()
        music_frame.pack_forget()

        # Afficher uniquement la catégorie sélectionnée.
        if section == "musiques":
            music_title.configure(text="Musiques")
            music_title.pack(anchor="w", pady=(0, 15))
            music_frame.pack(fill="x")

        elif section == "albums":
            albums_title.pack(anchor="w", pady=(5, 15))
            albums_frame.pack(fill="x", pady=(0, 30))

        elif section == "playlists":
            playlists_title.pack(anchor="w", pady=(5, 15))
            playlists_bar.pack(anchor="w", pady=(0, 15))
            playlists_frame.pack(fill="x", pady=(0, 30))
            
        elif section == "album":
            # Album ouvert : son nom sert de titre, ses musiques s'affichent dans music_frame.
            music_title.configure(text=album_ouvert)
            music_title.pack(anchor="w", pady=(5, 10))
            album_bar.pack(anchor="w", pady=(0, 15))
            music_frame.pack(fill="x")

        elif section == "playlist":
            # Playlist ouverte : son nom sert de titre, ses musiques s'affichent dans music_frame.
            music_title.configure(text=playlist_ouverte)
            music_title.pack(anchor="w", pady=(5, 10))
            playlist_bar.pack(anchor="w", pady=(0, 15))
            music_frame.pack(fill="x")

        # Mettre à jour les éléments visibles avec le texte de recherche actuel.
        rechercher()

    def creer_playlist():
        """Demande un nom puis crée la playlist."""

        nom = ctk.CTkInputDialog(
            text="Nom de la nouvelle playlist :",
            title="Nouvelle playlist"
        ).get_input()

        # None si la fenêtre est fermée ou annulée.
        if nom is None:
            return

        try:
            gestionnaire.creer(nom)
            info_playlists.configure(text="")
        except ValueError as erreur:
            # Nom vide ou déjà utilisé : on affiche le message en rouge.
            info_playlists.configure(text=str(erreur))

        rechercher()

    def ouvrir_playlist(nom):
        """Ouvre une playlist (appelée au clic sur sa carte)."""

        nonlocal playlist_ouverte

        playlist_ouverte = nom
        afficher_section("playlist")

    def supprimer_playlist():
        """Supprime la playlist ouverte (pas les fichiers musicaux)."""

        gestionnaire.supprimer(playlist_ouverte)
        afficher_section("playlists")

    def retirer_de_playlist(musique):
        """Retire une musique de la playlist ouverte."""

        gestionnaire.retirer_musique(playlist_ouverte, musique["chemin"])
        rechercher()

    def menu_ajouter(musique):
        """Affiche un petit menu pour choisir la playlist où ajouter la musique."""

        petit_menu = tk.Menu(fenetre, tearoff=0)

        if not gestionnaire.playlists:
            petit_menu.add_command(
                label="Aucune playlist (créez-en une)",
                state="disabled"
            )

        for nom in gestionnaire.playlists:
            petit_menu.add_command(
                label=nom,
                command=lambda n=nom: gestionnaire.ajouter_musique(n, musique["chemin"])
            )

        # Le menu apparaît à la position de la souris.
        try:
            petit_menu.tk_popup(fenetre.winfo_pointerx(), fenetre.winfo_pointery())
        finally:
            petit_menu.grab_release()

    # ==========================================================================
    # 5.6 INTERFACE : GRILLE PRINCIPALE
    # ==========================================================================

    fenetre.grid_rowconfigure(0, weight=1)
    fenetre.grid_columnconfigure(1, weight=1)

    # ==========================================================================
    # 5.7 INTERFACE : BARRE LATERALE
    # ==========================================================================

    bleft = ctk.CTkFrame(
        fenetre,
        width=200,
        corner_radius=0,
        fg_color=SIDEBAR
    )

    bleft.grid(row=0, column=0, sticky="nsew")
    bleft.grid_propagate(False)

    menu = ctk.CTkLabel(
        bleft,
        text="Menu",
        font=(FONT, 24),
        text_color=TEXT
    )
    menu.pack(pady=(25, 35))

    navigation = ctk.CTkLabel(
        bleft,
        text="BIBLIOTHEQUE",
        font=("Arial", 11, "bold"),
        text_color=SECONDARY
    )
    navigation.pack(anchor="w", padx=20, pady=(0, 10))

    # Les boutons de la barre latérale affichent chacun une seule catégorie.
    # Les fonctions ne sont appelées qu'au clic grâce aux lambdas.
    creer_bouton(
        bleft,
        "Musiques",
        lambda: afficher_section("musiques")
    )

    creer_bouton(
        bleft,
        "Albums",
        lambda: afficher_section("albums")
    )

    creer_bouton(
        bleft,
        "Playlists",
        lambda: afficher_section("playlists")
    )

    # ==========================================================================
    # 5.8 INTERFACE : ZONE PRINCIPALE
    # ==========================================================================

    # -------------------------------
    # ZONE PRINCIPALE
    # -------------------------------

    main = ctk.CTkFrame(
        fenetre,
        fg_color=BG,
        corner_radius=0
    )

    main.grid(row=0, column=1, sticky="nsew")
    main.grid_columnconfigure(0, weight=1)
    main.grid_rowconfigure(1, weight=1)

    # -------------------------------
    # BARRE DE RECHERCHE
    # -------------------------------

    search_frame = ctk.CTkFrame(
        main,
        fg_color=BG
    )

    search_frame.grid(
        row=0,
        column=0,
        sticky="ew",
        padx=30,
        pady=25
    )

    search = ctk.CTkEntry(
        search_frame,
        placeholder_text="Rechercher une musique, un album...",
        height=40,
        corner_radius=10,
        fg_color=FRAME,
        border_color=FRAME,
        text_color=TEXT,
        font=("Arial", 13)
    )

    search.pack(fill="x", expand=True)

    # -------------------------------
    # CONTENU PRINCIPAL
    # -------------------------------

    content = ctk.CTkScrollableFrame(
        main,
        fg_color=BG,
        corner_radius=0
    )

    content.grid(
        row=1,
        column=0,
        sticky="nsew",
        padx=30,
        pady=(0, 120)
    )

    titre = ctk.CTkLabel(
        content,
        text="Votre bibliothèque",
        font=(FONT, 28),
        text_color=TEXT
    )
    titre.pack(anchor="w", pady=(10, 20))

    # Les trois catégories ont chacune un titre et un conteneur.
    # Elles sont créées ici, mais afficher_section() décide laquelle montrer.

    # ALBUMS
    albums_title = ctk.CTkLabel(
        content,
        text="Albums",
        font=(FONT, 20),
        text_color=TEXT
    )

    albums_frame = ctk.CTkFrame(
        content,
        fg_color="transparent"
    )

    # PLAYLISTS
    playlists_title = ctk.CTkLabel(
        content,
        text="Playlists",
        font=(FONT, 20),
        text_color=TEXT
    )
    
    # Barre affichée quand un album est ouvert : uniquement un bouton retour.
    # Pas de bouton « Supprimer » : un album ne se modifie pas.
    album_bar = ctk.CTkFrame(
        content,
        fg_color="transparent"
    )

    ctk.CTkButton(
        album_bar,
        text="← Retour",
        width=80,
        fg_color=BUTTON,
        hover_color="#444444",
        text_color=TEXT,
        command=lambda: afficher_section("albums")
    ).pack(side="left")

    # Barre au-dessus des cartes de playlists : bouton de création + message d'erreur.
    playlists_bar = ctk.CTkFrame(
        content,
        fg_color="transparent"
    )

    ctk.CTkButton(
        playlists_bar,
        text="+ Nouvelle playlist",
        fg_color=BUTTON,
        hover_color="#444444",
        text_color=TEXT,
        command=lambda: creer_playlist()
    ).pack(side="left")

    info_playlists = ctk.CTkLabel(
        playlists_bar,
        text="",
        font=("Arial", 12),
        text_color="#FF6B6B"
    )
    info_playlists.pack(side="left", padx=15)

    # Barre affichée quand une playlist est ouverte : retour + suppression.
    # Les musiques de la playlist réutilisent music_title et music_frame.
    playlist_bar = ctk.CTkFrame(
        content,
        fg_color="transparent"
    )

    ctk.CTkButton(
        playlist_bar,
        text="← Retour",
        width=80,
        fg_color=BUTTON,
        hover_color="#444444",
        text_color=TEXT,
        command=lambda: afficher_section("playlists")
    ).pack(side="left")

    ctk.CTkButton(
        playlist_bar,
        text="Supprimer",
        width=80,
        fg_color="#5A1E1E",
        hover_color="#7A2A2A",
        text_color=TEXT,
        command=lambda: supprimer_playlist()
    ).pack(side="left", padx=(10, 0))

    playlists_frame = ctk.CTkFrame(
        content,
        fg_color="transparent"
    )

    # MUSIQUES
    music_title = ctk.CTkLabel(
        content,
        text="Musiques",
        font=(FONT, 20),
        text_color=TEXT
    )

    music_frame = ctk.CTkFrame(
        content,
        fg_color="transparent"
    )

    # ==========================================================================
    # 5.9 INTERFACE : LECTEUR MUSICAL
    # ==========================================================================

    # -------------------------------
    # LECTEUR MUSICAL
    # -------------------------------

    player = ctk.CTkFrame(
        fenetre,
        height=100,
        fg_color="#151515",
        corner_radius=0,
        border_width=1,
        border_color="#292929"
    )

    player.place(
        relx=0,
        rely=1,
        anchor="sw",
        relwidth=1
    )

    # Répartition des trois colonnes
    player.grid_columnconfigure(0, weight=1, uniform="player")
    player.grid_columnconfigure(1, weight=2, uniform="player")
    player.grid_columnconfigure(2, weight=1, uniform="player")


    # -------------------------------
    # MUSIQUE ACTUELLE
    # -------------------------------

    current = ctk.CTkFrame(
        player,
        fg_color="transparent",
        width=180
    )

    current.grid(
        row=0,
        column=0,
        sticky="w",
        padx=15
    )

    current.grid_propagate(False)


    label_titre = ctk.CTkLabel(
        current,
        width=170,
        text="Aucune musique",
        font=("Arial", 12, "bold"),
        text_color=TEXT,
        anchor="w"
    )

    label_titre.pack(anchor="w", pady=(25, 2))

    label_artiste = ctk.CTkLabel(
        current,
        width=170,
        text="Sélectionnez un titre",
        font=("Arial", 10),
        text_color=SECONDARY,
        anchor="w"
    )

    label_artiste.pack(anchor="w")


    def actualiser_musique():
        """Actualise le titre et l'artiste affichés dans le lecteur."""

        if file_lecture and 0 <= mon_navigateur.indexactuel < len(file_lecture):

            musique = file_lecture[mon_navigateur.indexactuel]

            titre = musique["titre"]
            artiste = musique["artiste"]

            # Limite la longueur du texte pour éviter le chevauchement.
            if len(titre) > 23:
                titre = titre[:20] + "..."

            if len(artiste) > 27:
                artiste = artiste[:24] + "..."

            label_titre.configure(text=titre)
            label_artiste.configure(text=artiste)

        else:
            label_titre.configure(text="Aucune musique")
            label_artiste.configure(text="Sélectionnez un titre")



    # -------------------------------
    # COMMANDES (boutons précédent / pause / suivant)
    # -------------------------------

    controls = ctk.CTkFrame(
        player,
        fg_color="transparent"
    )

    controls.grid(
        row=0,
        column=1,
        pady=8,
        sticky="n"
    )

    # Boutons centrés
    buttons = ctk.CTkFrame(
        controls,
        fg_color="transparent"
    )

    buttons.pack(anchor="center", pady=(8, 0))

    ctk.CTkButton(
        buttons,
        text="|◀",
        width=35,
        height=30,
        fg_color="transparent",
        hover_color=BUTTON,
        font=("Arial", 16),
        text_color=TEXT,
        command=musique_precedente
    ).pack(side="left", padx=5)

    # Le bouton est mémorisé dans bouton_pause pour pouvoir changer son texte (▶ / ⏸).
    # Il appelle pause_lecture au lieu de basculer_pause directement.
    bouton_pause = ctk.CTkButton(
        buttons,
        text="▶",
        width=35,
        height=30,
        fg_color="transparent",
        hover_color=BUTTON,
        font=("Arial", 16),
        text_color=TEXT,
        command=pause_lecture
    )
    bouton_pause.pack(side="left", padx=5)

    ctk.CTkButton(
        buttons,
        text="▶|",
        width=35,
        height=30,
        fg_color="transparent",
        hover_color=BUTTON,
        font=("Arial", 16),
        text_color=TEXT,
        command=musique_suivante
    ).pack(side="left", padx=5)


    # -------------------------------
    # BARRE DE PROGRESSION <Hendy>
    # -------------------------------

    # Conteneur horizontal qui rassemble les deux temps
    # et le curseur de progression sur une seule ligne.
    ligne_progression = ctk.CTkFrame(
        controls,
        fg_color="transparent"
    )
    ligne_progression.pack(pady=(2, 0), anchor="center")

    # Affiche le temps déjà écoulé depuis le début du morceau.
    temps_ecoule = ctk.CTkLabel(
        ligne_progression,
        text="00:00",
        width=42,
        font=("Arial", 10),
        text_color=SECONDARY
    )
    temps_ecoule.pack(side="left", padx=(0, 5))

    # Curseur principal allant de 0 à 1.
    # memoriser_position() est appelé dès qu'il est déplacé.
    progression = ctk.CTkSlider(
        ligne_progression,
        from_=0,
        to=1,
        width=250,
        height=14,
        command=memoriser_position,
        progress_color=TEXT,
        button_color=TEXT,
        button_hover_color="#CCCCCC"
    )

    progression.pack(side="left")

    # Affiche la durée totale du morceau à droite du curseur.
    # "--:--" signifie que la durée n'est pas encore disponible.
    temps_total = ctk.CTkLabel(
        ligne_progression,
        text="--:--",
        width=42,
        font=("Arial", 10),
        text_color=SECONDARY
    )
    temps_total.pack(side="left", padx=(5, 0))

    # Initialise la barre au début lors de sa création.
    progression.set(0)

    # Détecte l'appui sur la barre pour suspendre les mises à jour
    # automatiques pendant le déplacement du curseur.
    progression._canvas.bind(
        "<Button-1>",
        commencer_glissement,
        add="+"
    )

    # Détecte le relâchement du bouton pour appliquer la position
    # choisie au moteur de lecture.
    progression._canvas.bind(
        "<ButtonRelease-1>",
        terminer_glissement,
        add="+"
    )


    # Premier appel immédiat : les appels suivants sont planifiés
    # automatiquement par fenetre.after() dans actualiser_progression().
    actualiser_progression()


    # -------------------------------
    # VOLUME
    # -------------------------------

    volume_frame = ctk.CTkFrame(
        player,
        fg_color="transparent"
    )

    volume_frame.grid(
        row=0,
        column=2,
        padx=20
    )

    ctk.CTkLabel(
        volume_frame,
        text="Volume",
        text_color=SECONDARY,
        font=("Arial", 10)
    ).pack(anchor="w")

    volume = ctk.CTkSlider(
        volume_frame,
        from_=0,
        to=100,
        width=110,
        command=change_vol
    )

    volume.pack(pady=5)
    volume.set(100)


    # ==========================================================================
    # 5.10 LIAISONS D'EVENEMENTS ET LANCEMENT
    # ==========================================================================

    # KeyRelease détecte les frappes dans la barre de recherche.
    # programmer_recherche attend 200 ms après la dernière frappe.
    search.bind("<KeyRelease>", programmer_recherche)

    # Afficher la catégorie Musiques au démarrage.
    # Cela lance aussi la première recherche avec une barre vide,
    # donc toutes les musiques sont affichées, par groupes de 15.
    afficher_section("musiques")

    # -------------------------------
    # LANCEMENT DE LA FENETRE
    # -------------------------------

    fenetre.mainloop()


#</code nolan & hendy>
