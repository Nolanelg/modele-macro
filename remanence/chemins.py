"""Emplacements des fichiers du projet."""
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
DONNEES = RACINE / "donnees"
CACHE = DONNEES / "cache"
LIVREES = DONNEES / "livrees"        # dans le dépôt : seulement ce qui est librement republiable
INSTANTANE = DONNEES / "instantane"  # sur cet ordinateur seulement : la copie complète
APPLICATION = RACINE / "application"
SORTIE_APP = APPLICATION / "donnees"
