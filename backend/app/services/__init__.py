"""Règles métier pures, sans base de données ni HTTP.

claims.py       calcul part payeur / part patient, contrôles avant envoi
receivables.py  reste dû et ancienneté des créances

Les routes (app/api) appellent ces fonctions puis enregistrent le résultat.
Tout ce qui touche à l'argent vit ici et est couvert par des tests.
"""
