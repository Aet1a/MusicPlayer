# 🎵 Projet Musique

## Sujet

Lecteur de musique de bureau (MP3 et FLAC) avec interface graphique, réalisé en Python dans le cadre du projet de L2.

L'application lit les fichiers du dossier `music/` et construit une bibliothèque. On peut la parcourir par musiques, albums et playlists, rechercher un morceau et piloter la lecture (pause, précédent/suivant, progression, volume). Les artistes et albums manquants sont complétés automatiquement via Internet (iTunes, Deezer).

## Utilisation

**Prérequis :** Python 3.10 ou plus récent.

1. Dézipper le projet, ouvrir un terminal dans le dossier `Projet_Musique`, puis installer :

```powershel
pip install .
```

&nbsp;

2. Placer vos fichiers `.mp3` / `.flac` dans le dossier `music/` (fourni vide).  
3. Lancer l'application (depuis le dossier `Projet_Musique`) :

```powershell
python main.py
```

&nbsp;

Dans la fenêtre :

- le menu de gauche donne accès aux **Musiques**, **Albums** et **Playlists** ;  
- **▶** lance un morceau, **\+** l'ajoute à une playlist ;  
- la barre du bas pilote la lecture (précédent, pause, suivant, progression, volume) ;  
- la barre de recherche filtre la liste affichée.

Au premier lancement, la lecture des tags peut prendre un peu de temps. Les fichiers `bibliotheque.csv` et `playlists.json` sont créés automatiquement.

## Membres du groupe et contributions

### Alexis

- **Bibliothèque** : lecture des tags, scan du dossier `music/`, cache CSV  
- **API** : enrichissement des artistes et albums inconnus (iTunes, Deezer)  
- **Playlists** : création, suppression, ajout et retrait de musiques, sauvegarde JSON  
- **Navigation** : morceau précédent / suivant

### Samy

- **Lecture audio** : lecture, pause, reprise, arrêt  
- **Enchaînement automatique** des morceaux  
- **Albums** : regroupement des musiques par album

### Hendy

- **Affichage** : cartes d'albums et de playlists, lignes de musiques  
- **Barre de progression** : temps, durée, déplacement dans le morceau  
- **Lecteur musical** : informations du morceau, commandes, volume

### Nolan

- **Structure de l'interface** : fenêtre principale, barre latérale, menu, thème  
- **Logique de l'interface** : recherche, sections Musiques / Albums / Playlists, gestion des playlists, lancement et pause des morceaux
