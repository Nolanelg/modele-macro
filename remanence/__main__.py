"""Commandes : ouvrir (par défaut), servir, collecter, calculer, livrer."""
import sys


def main() -> int:
    commande = sys.argv[1] if len(sys.argv) > 1 else "ouvrir"
    if commande == "collecter":
        from .collecte import collecter
        collecter(complet="--complet" in sys.argv)
    elif commande == "calculer":
        from .export import exporter
        from .instantane import existe
        if not existe():
            print("Pas encore de données : lance d'abord « python -m remanence collecter ».")
            return 1
        exporter()
    elif commande == "livrer":
        from .instantane import livrer
        from .chemins import DONNEES
        from .droits import document
        d = livrer()
        (DONNEES / "SOURCES.md").write_text(document(), encoding="utf-8", newline="\n")
        print(f"  donnees/livrees : {d.evenements['indicateur'].nunique()} séries d'annonces librement republiables")
    elif commande in ("servir", "ouvrir"):
        from .serveur import lancer
        lancer(ouvrir=commande == "ouvrir")
    else:
        print("Usage : python -m remanence [ouvrir | servir | collecter [--complet] | calculer | livrer]")
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
