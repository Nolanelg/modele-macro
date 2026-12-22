"""Petit serveur local : sert l'application et lance les mises à jour. Rien n'est exposé au réseau."""
from __future__ import annotations

import json
import mimetypes
import threading
import traceback
import urllib.request
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import unquote, urlsplit

from . import instantane
from .chemins import RACINE

SITE = (RACINE / "application").resolve()
PORT = 8737
TYPES = {".js": "text/javascript; charset=utf-8", ".css": "text/css; charset=utf-8", ".html": "text/html; charset=utf-8",
         ".svg": "image/svg+xml", ".woff2": "font/woff2"}


class MiseAJour:
    """Une seule mise à jour à la fois, dans un fil séparé."""

    def __init__(self):
        self.verrou = threading.Lock()
        self.en_cours = False
        self.message = ""
        self.erreur = ""

    def etat(self) -> dict:
        return {"application": "remanence", "en_cours": self.en_cours, "message": self.message, "erreur": self.erreur}

    def lancer(self) -> bool:
        with self.verrou:
            if self.en_cours:
                return False
            self.en_cours, self.message, self.erreur = True, "Mise à jour en cours", ""
        threading.Thread(target=self._travailler, daemon=True).start()
        return True

    def _dire(self, texte: str) -> None:
        print(texte)
        self.message = "Mise à jour : " + texte.strip()[:70]

    def _travailler(self) -> None:
        try:
            from .collecte import collecter
            from .export import exporter
            d = collecter(dire=self._dire)
            self.message = "Mise à jour : calcul du modèle et du test"
            exporter(d, dire=self._dire)
        except Exception as e:  # les anciennes données restent en place
            traceback.print_exc()
            cause = str(e) if isinstance(e, RuntimeError) else type(e).__name__
            self.erreur = cause + (", les données précédentes sont conservées" if instantane.existe() else "")
        finally:
            self.en_cours = False


class Reponse(BaseHTTPRequestHandler):
    maj: MiseAJour
    server_version = "Remanence"
    sys_version = ""

    def log_message(self, *a):
        pass

    def _envoyer(self, code: int, corps: bytes, genre: str) -> None:
        self.send_response(code)
        self.send_header("Content-Type", genre)
        self.send_header("Content-Length", str(len(corps)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Security-Policy", "default-src 'self'; style-src 'self' 'unsafe-inline'; frame-ancestors 'none'")
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(corps)

    def _json(self, code: int, contenu: dict) -> None:
        self._envoyer(code, json.dumps(contenu, ensure_ascii=False).encode(), "application/json; charset=utf-8")

    def _hote_local(self) -> bool:
        """Refuse un site extérieur qui viserait ce port en se faisant passer pour l'adresse locale."""
        port = self.server.server_address[1]
        permis = {f"127.0.0.1:{port}", f"localhost:{port}"}
        origine = self.headers.get("Origin")
        return self.headers.get("Host") in permis and (origine is None or urlsplit(origine).netloc in permis)

    def do_GET(self):
        if not self._hote_local():
            return self._json(403, {"erreur": "accès local uniquement"})
        chemin = unquote(urlsplit(self.path).path)
        if chemin == "/api/etat":
            return self._json(200, self.maj.etat())
        fichier = (SITE / (chemin.lstrip("/") or "index.html")).resolve()
        if not fichier.is_relative_to(SITE) or not fichier.is_file():
            return self._json(404, {"erreur": "introuvable"})
        genre = TYPES.get(fichier.suffix) or mimetypes.guess_type(fichier.name)[0] or "application/octet-stream"
        self._envoyer(200, fichier.read_bytes(), genre)

    do_HEAD = do_GET

    def do_POST(self):
        if not self._hote_local() or self.headers.get("X-Remanence") != "1":
            return self._json(403, {"erreur": "accès local uniquement"})
        if urlsplit(self.path).path != "/api/actualiser":
            return self._json(404, {"erreur": "introuvable"})
        self._json(202, {"lancee": self.maj.lancer()})


def creer(port: int = 0) -> ThreadingHTTPServer:
    """Serveur prêt à tourner sur l'adresse locale. port=0 : un port libre."""
    classe = type("ReponseLocale", (Reponse,), {"maj": MiseAJour()})
    ThreadingHTTPServer.allow_reuse_address = False  # sous Windows, True laisserait deux serveurs sur le même port
    return ThreadingHTTPServer(("127.0.0.1", port), classe)


def _deja_lance(adresse: str) -> bool:
    try:
        with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(adresse + "api/etat", timeout=1.5) as r:
            return json.load(r).get("application") == "remanence"
    except Exception:
        return False


def lancer(ouvrir: bool = True) -> None:
    adresse = f"http://127.0.0.1:{PORT}/"
    if _deja_lance(adresse):
        print("Rémanence est déjà ouvert :", adresse)
        if ouvrir:
            webbrowser.open(adresse)
        return
    try:
        serveur = creer(PORT)
    except OSError:
        serveur = creer(0)
        adresse = f"http://127.0.0.1:{serveur.server_address[1]}/"
    print(f"\n  Rémanence tourne ici : {adresse}\n  Laisse cette fenêtre ouverte. Ferme-la pour arrêter.\n")
    if ouvrir:
        threading.Timer(0.6, webbrowser.open, (adresse,)).start()
    try:
        serveur.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        serveur.server_close()
