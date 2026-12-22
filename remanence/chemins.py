"""Emplacements des fichiers du projet."""
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
DONNEES = RACINE / "donnees"
CACHE = DONNEES / "cache"
INSTANTANE = DONNEES / "instantane"
APPLICATION = RACINE / "application"
SORTIE_APP = APPLICATION / "donnees"
