#<code nolan & hendy>
# widgets.py : éléments d'interface réutilisables (cartes d'albums, lignes de musiques, boutons du menu).
# Sections 3 (fonctions d'affichage <hendy>) et 4 (création des boutons <nolan>) du sommaire d'origine.

import customtkinter as ctk

from .theme import (BUTTON, FRAME, NB_COLONNES_CARTES, SECONDARY, TEXT)


# -------------------------------
# 3. FONCTIONS D'AFFICHAGE
# -------------------------------


# ---- 3.1 Cartes (albums et playlists) ----

# ligne et colonne : position de la carte dans la grille.
# commande : fonction appelée au clic sur la carte (utile pour les playlists).
def afficher_album(parent, album, ligne=0, colonne=0, commande=None):
    """Affiche une carte contenant le nom et l'artiste d'un album."""

    # Cadre principal de la carte.
    carte = ctk.CTkFrame(
        parent,
        width=145,
        height=170,
        fg_color=FRAME,
        corner_radius=10
    )

    # grid à la place de pack(side="left") : les cartes passent à la ligne.
    carte.grid(row=ligne, column=colonne, padx=(0, 15), pady=(0, 15), sticky="nw")
    carte.grid_propagate(False)
    carte.pack_propagate(False)

    # Zone de la pochette (un simple carré gris avec une note de musique).
    cover = ctk.CTkFrame(
        carte,
        width=110,
        height=95,
        fg_color="#303030",
        corner_radius=5
    )
    cover.pack(pady=(10, 8))
    cover.pack_propagate(False)

    ctk.CTkLabel(
        cover,
        text="♫",
        font=("Arial", 35),
        text_color="#AAAAAA"
    ).place(relx=0.5, rely=0.5, anchor="center")

    # Nom de l'album.
    ctk.CTkLabel(
        carte,
        text=album["nom"],
        font=("Arial", 13, "bold"),
        text_color=TEXT
    ).pack()

    # Nom de l'artiste.
    ctk.CTkLabel(
        carte,
        text=album["artiste"],
        font=("Arial", 11),
        text_color=SECONDARY
    ).pack()

    # Rend la carte cliquable : un clic sur un de ses widgets appelle commande().
    # Il faut lier chaque widget de la carte, car un clic ne remonte pas au parent.
    if commande is not None:
        for widget in (carte, cover, *carte.winfo_children(), *cover.winfo_children()):
            widget.bind("<Button-1>", lambda _e: commande())


def afficher_albums(parent, liste, txt, commande=None):
    """Affiche les albums/playlists dont le nom ou l'artiste correspond."""

    # i compte les cartes affichées pour calculer leur ligne et leur colonne.
    # commande (optionnelle) reçoit le nom de la carte cliquée.
    i = 0
    for album in liste:
        if txt in album["nom"].lower() or txt in album["artiste"].lower():
            afficher_album(
                parent,
                album,
                i // NB_COLONNES_CARTES,
                i % NB_COLONNES_CARTES,
                (lambda nom=album["nom"]: commande(nom)) if commande else None
            )
            i += 1


# ---- 3.2 Lignes de musiques ----

# actions : liste optionnelle de (texte, fonction). Chaque fonction reçoit la musique.
# Sert pour le bouton « + » (ajouter à une playlist) et « ✕ » (retirer d'une playlist).
def afficher_titre(parent, musique, fonction_jouer, actions=None):
    """Affiche une ligne de musique avec son bouton de lecture."""

    # Ligne complète (une par musique).
    ligne = ctk.CTkFrame(
        parent,
        height=55,
        fg_color="transparent"
    )

    ligne.pack(fill="x", pady=3)
    ligne.pack_propagate(False)

    # Bouton de lecture à gauche de la ligne.
    ctk.CTkButton(
        ligne,
        text="▶",
        font=("Arial", 20),
        text_color=SECONDARY,
        width=35,
        fg_color="transparent",
        hover_color=BUTTON,
        # La lambda attend le clic pour lancer la musique.
        # m=musique mémorise la musique associée à cette ligne.
        command=lambda m=musique: fonction_jouer(m["chemin"])
    ).pack(side="left", padx=5)

    # Bloc central : titre + artiste.
    infos = ctk.CTkFrame(
        ligne,
        fg_color="transparent"
    )
    infos.pack(side="left", fill="y", padx=10)

    ctk.CTkLabel(
        infos,
        text=musique["titre"],
        font=("Arial", 13, "bold"),
        text_color=TEXT
    ).pack(anchor="w")

    ctk.CTkLabel(
        infos,
        text=musique["artiste"],
        font=("Arial", 11),
        text_color=SECONDARY
    ).pack(anchor="w")

    # Durée affichée à droite de la ligne.
    ctk.CTkLabel(
        ligne,
        text=musique["duree"],
        font=("Arial", 12),
        text_color=SECONDARY
    ).pack(side="right", padx=20)

    # Un bouton par action, placé à gauche de la durée.
    for texte_action, fonction_action in (actions or []):
        ctk.CTkButton(
            ligne,
            text=texte_action,
            font=("Arial", 18),
            text_color=SECONDARY,
            width=35,
            fg_color="transparent",
            hover_color=BUTTON,
            command=lambda m=musique, f=fonction_action: f(m)
        ).pack(side="right", padx=2)


# -------------------------------
# 4. CREATION DES BOUTONS
# -------------------------------


def creer_bouton(parent, texte, commande):
    """Crée un bouton de menu et lui associe la commande reçue."""

    bouton = ctk.CTkButton(
        parent,
        text=texte,
        fg_color="transparent",
        hover_color=BUTTON,
        text_color=TEXT,
        font=("Arial", 14),
        anchor="w",
        corner_radius=8,
        height=40,
        command=commande
    )

    bouton.pack(fill="x", padx=10, pady=3)

    return bouton


#</code nolan & hendy>
