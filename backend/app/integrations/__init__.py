"""Intégrations avec des services externes (un fichier par service).

Prévu : WhatsApp Cloud API (OTP, alertes), ASACI Santé Connect.
Chaque intégration expose des fonctions simples et cache les détails HTTP,
pour pouvoir la remplacer par une fausse implémentation dans les tests.
"""
