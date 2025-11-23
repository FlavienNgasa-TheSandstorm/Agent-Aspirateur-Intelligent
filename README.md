# Agent-Aspirateur-Intelligent
L'agent aspirateur repose sur une architecture à réflexe simple, un paradigme fondamental en intelligence artificielle où les décisions sont prises exclusivement sur la base de l'état courant de l'environnement, sans considération des états antérieurs. L'agent nettoie simultanément  deux chambres A et B.

#Analyse du problème
L'agent doit suivre les étapes suivantes:

-Nettoie deux chambres (A et B)
-Si les deux sont sales, il nettoie l'une après l'autre
-Si seule A est sale, il nettoie A
-Si seule B est sale, il nettoie B
-Toutes les 30 sec, il passe dans chaque chambre pour la nettoyer

#Librairies nécessaires

-Pygame (pour l'interface graphique)
-time (pour gérer le temps - incluse dans Python)
-random (pour simuler la saleté - incluse dans Python)
-sys (pour quitter le programme - incluse dans Python)
