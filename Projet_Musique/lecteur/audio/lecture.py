import pygame
#<code samy>
# On initialise le "mixer" de pygame c'est lui qui gère le son
pygame.mixer.init()
#  activer le système d'événements de pygame
pygame.display.init()
# On crée notre propre numéro d'événement pygame l'enverra à chaque fois qu'un morceau se termine
FIN_MORCEAU = pygame.USEREVENT + 1
pygame.mixer.music.set_endevent(FIN_MORCEAU)


# si la musique est en pause (True) ou non (False)
en_pause = False

def jouer(chemin):
    #"""Lance une musique depuis le début. 'chemin' = emplacement du mp3."""
    global en_pause, musique_chargee, decalage_position_ms
    pygame.mixer.music.load(chemin)
    pygame.mixer.music.play()
    en_pause = False
    
    #<Code Hendy> Réinitialise la position de lecture à 0 pour que la prochaine lecture reparte du début
    musique_chargee = True
    decalage_position_ms = 0
    #<Code Hendy>

    preparer_suivant()

def pause():
    #"""Met la musique en pause."""
    global en_pause
    pygame.mixer.music.pause()
    en_pause = True

def reprendre():
    #"""Reprend la musique là où elle s'était arrêtée."""
    global en_pause
    pygame.mixer.music.unpause()
    en_pause = False

def basculer_pause():
    #"""Un seul bouton : pause si ça joue, reprise si c'est en pause."""
    if en_pause:
        reprendre()
    else:
        pause()

def stopper():
    #"""Arrête la musique (elle repartira du début)."""
    global en_pause, musique_chargee, decalage_position_ms
    pygame.mixer.music.stop()
    en_pause = False

    #<Code Hendy> Réinitialise la position de lecture à 0 pour que la prochaine lecture reparte du début
    musique_chargee = False
    decalage_position_ms = 0
    #<Code Hendy>

    global chemin_en_queue
    chemin_en_queue = None
#<code samy>



#<code Hendy Position de lecture>

musique_chargee = False
decalage_position_ms = 0

def position_lecture():
    """Retourne la position actuelle du morceau en millisecondes."""

    # Pygame retourne sa propre position interne depuis le chargement du morceau. 
    # Cette valeur peut devenir négative si elle est temporairement indéterminée.
    position_ms = pygame.mixer.music.get_pos()
    if position_ms < 0:
        return -1

    # Après un set_pos(), Pygame utilise une position interne différente de celle affichée.
    # On ajoute donc le décalage calculé pour que l'affichage corresponde 
    # à la position demandée par l'utilisateur.
    return position_ms + decalage_position_ms

def positionner_lecture(position_secondes):
    """Déplace la lecture vers la position choisie en secondes."""

    global decalage_position_ms

    # Si aucun morceau n'est chargé, set_pos() ne doit pas être appelé.
    if not musique_chargee:
        return

    # Demande à Pygame de reprendre la lecture à partir du nombre
    # de secondes sélectionné sur la barre de progression.
    pygame.mixer.music.set_pos(position_secondes)

    # Pygame ne retourne pas toujours exactement la même valeur que celle demandée. 
    # On récupère donc sa position réelle après set_pos().
    position_ms = pygame.mixer.music.get_pos()
    if position_ms >= 0:
        # Calcule l'écart entre la position demandée et la position réelle.
        decalage_position_ms = int(position_secondes * 1000) - position_ms
#<Fin code Hendy>


   

def changement_volume(var):
    pygame.mixer.music.set_volume(var/100)

 #<code samy>
#<code enchaînement automatique>

# Chemin du morceau que pygame jouera automatiquement après le morceau en cours
chemin_en_queue = None

# on ne peut pas importer navigation ici car navigation importe déjà lecture  ça ferait une boucle d'imports
_fournisseur_suivant = None

def definir_fournisseur(fonction):
    # Permet à l'interface (affichage.py) de nous donner sa fonction "morceau suivant de la bibliothèque"
    # On passe par une fonction car "from lecture import *" copie les variables : modifier la variable depuis
    # affichage.py ne changerait pas celle de lecture.py
    global _fournisseur_suivant
    _fournisseur_suivant = fonction

def preparer_suivant():
    # Choisit le prochain morceau et le donne à pygame avec queue()
    global chemin_en_queue

    # Rien n'est en train de jouer inutile de préparer quoi que ce soit
    if not musique_chargee:
        return

    if _fournisseur_suivant:
        chemin_en_queue = _fournisseur_suivant()
    else:
        chemin_en_queue = None

    if chemin_en_queue:
        # queue() remplace automatiquement l'ancien morceau en attente s'il y en avait un
        pygame.mixer.music.queue(chemin_en_queue)

def verifier_fin_morceau():
    
    # Renvoie le chemin du nouveau morceau si pygame vient d'enchaîner tout seul sinon None
    global musique_chargee, decalage_position_ms, chemin_en_queue
    nouveau = None

    # pygame.event.get() récupère tous les événements arrivés depuis le dernier appel
    for evenement in pygame.event.get():
        if evenement.type == FIN_MORCEAU:
            # Un morceau vient de se terminer. Deux cas possibles :
            if chemin_en_queue and pygame.mixer.music.get_busy():
                # Cas 1 : pygame joue déjà autre chose, donc le morceau en queue vient de démarrer tout seul
                nouveau = chemin_en_queue
                chemin_en_queue = None

                # Le compteur de position de pygame repart à 0 sur le nouveau morceau :
                # on supprime donc le décalage créé par le curseur de progression
                decalage_position_ms = 0
            else:
                # Cas 2 : plus rien ne joue on était au dernier morceau
                musique_chargee = False

    return nouveau
#<fin code enchaînement automatique samy>