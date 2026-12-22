"""Commandes : collecter, calculer, servir, ouvrir (par défaut)."""
import sys


def main() -> int:
    commande = sys.argv[1] if len(sys.argv) > 1 else "ouvrir"
    if commande == "collecter":
        from .collecte import collecter
        collecter(complet="--complet" in sys.argv)
    elif commande == "calculer":
        from .export import exporter
        exporter()
    elif commande in ("servir", "ouvrir"):
        from .serveur import lancer
        lancer(ouvrir=commande == "ouvrir")
    else:
        print("Usage : python -m remanence [ouvrir | servir | collecter [--complet] | calculer]")
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
