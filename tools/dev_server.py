#!/usr/bin/env python3
"""
Lokale testserver die php/api.php nabootst, zodat je de speler kunt testen
zonder webhosting.   Starten:   python tools/dev_server.py [--port 8765]

Zet in settings.json tijdelijk:  "server_url": "http://127.0.0.1:8765/api.php"

Meerdere spelers: elke speler meldt zich met zijn "id"; opdrachten gaan per speler
(parameter player=<id>, zonder parameter de eerste bekende speler).

Opdrachten geven (geen login nodig, alleen lokaal):
  curl -X POST "http://127.0.0.1:8765/api.php?action=command&player=lp" -d '{"cmd":"play","video":"Testvideo A.mp4"}'
  curl -X POST "http://127.0.0.1:8765/api.php?action=command" -d '{"cmd":"next"}'
  curl -X POST "http://127.0.0.1:8765/api.php?action=command" -d '{"cmd":"playlist","name":"Avond"}'
  curl -X POST "http://127.0.0.1:8765/api.php?action=command" -d '{"cmd":"seek","delta":30}'
  curl -X POST "http://127.0.0.1:8765/api.php?action=command" -d '{"cmd":"seek","naar":5100}'   (seconden vanaf het begin)
  curl -X POST "http://127.0.0.1:8765/api.php?action=command" -d '{"cmd":"overlay","stand":"aan","modus":"avond","geschiedenis":30}'
  curl -X POST "http://127.0.0.1:8765/api.php?action=command" -d '{"cmd":"overlay","stand":"af_en_toe"}'   (uit | aan | af_en_toe)
  curl -X POST "http://127.0.0.1:8765/api.php?action=command" -d '{"cmd":"overlay","tekst_s":20,"schoon_s":90}'   (seconden bij af en toe)
  curl -X POST "http://127.0.0.1:8765/api.php?action=command" -d '{"cmd":"overlay","eigen_tekst":"Vanavond\nbesloten feest"}'   (leeg = programma)
  curl -X POST "http://127.0.0.1:8765/api.php?action=command" -d '{"cmd":"overlay","eigen_opmaak":{"s":70,"x":-50,"y":50,"lijn":"links","kleur":"#f0b454","regels":[{"s":150},{"letter":"dun"}]}}'
      (opmaak van de eigen tekst: grootte, plek, kleur, per regel; alleen de velden die je meestuurt veranderen)
  curl -X POST "http://127.0.0.1:8765/api.php?action=command" -d '{"cmd":"uitlijnen","element":"titel","dy":-0.5}'
  curl -X POST "http://127.0.0.1:8765/api.php?action=command" -d '{"cmd":"spotlight","naam":"behemoth"}'   (naam leeg = stoppen; next/prev = scène)
  curl -X POST "http://127.0.0.1:8765/api.php?action=command" -d '{"cmd":"youtube","url":"https://www.youtube.com/watch?v=bFivPcgQARo"}'
      (YouTube als achtergrond, in een lus; url leeg = stoppen; een film of speellijst kiezen stopt hem ook)
  curl -X POST "http://127.0.0.1:8765/api.php?action=afbeeldingen" --data-binary @logo.png
      (een afbeelding aanbieden; het antwoord geeft de naam, bijvoorbeeld 3f2a9c0d1b7e4a55.png)
  curl -X POST "http://127.0.0.1:8765/api.php?action=command" -d '{"cmd":"overlay","afbeelding":{"naam":"3f2a9c0d1b7e4a55.png","s":40,"x":50,"y":-50}}'
      (afbeelding over de film: s = procent van het scherm, x en y = plek van -50 tot 50; naam leeg = weghalen;
      meer tegelijk: "afbeeldingen":[{"naam":…,"s":…,"x":…,"y":…}, …], de onderste eerst)
  curl        "http://127.0.0.1:8765/api.php?action=players"
  curl        "http://127.0.0.1:8765/api.php?action=status&player=lp"
"""

from __future__ import annotations

import argparse
import base64
import copy
import json
import re
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

API_KEY = json.loads((Path(__file__).resolve().parent.parent / "settings.json").read_text("utf-8")).get("api_key", "")

DEFAULT_COMMAND: dict = {"seq": 0, "video": None, "playlist": None, "spotlight": None, "youtube": None,
                         "rescan": 0, "issued_at": 0,
                         "seek": {"n": 0, "delta": 0}, "skip": {"n": 0, "delta": 0},
                         "overlay": {"aan": False, "af_en_toe": False, "ritme": {"tekst": 30, "schoon": 30},
                                     "modus": "highlight", "geschiedenis": 30,
                                     "uitlijning": {"geheel": {"x": 0, "y": 7, "s": 95}, "titel": {"x": 0, "y": 3, "s": 60},
                                                    "lijst": {"x": 1, "y": 0, "s": 55}},
                                     "eigen_tekst": "",
                                     "eigen_opmaak": {"s": 100, "x": 0, "y": 0, "lijn": "midden", "kleur": "#ffffff",
                                                      "letter": "dik", "regels": []},
                                     "afbeelding": {"naam": "", "s": 40, "x": 0, "y": 0}, "afbeeldingen": [],
                                     "evenementen": {"aan": False, "s": 100, "x": -50, "y": 50}}}
_lock = threading.Lock()
_afbeeldingen: dict[str, bytes] = {}    # naam → inhoud (alleen in het geheugen; het echte paneel bewaart ze in data/)


def eigen_tekst_van(v: str) -> str:
    """Zoals clean_eigen_tekst() in php/lib.php (en cineplayer.config): regels netjes, lege regels aan de randen weg."""
    regels = [" ".join(r.split()) for r in v.replace("\r\n", "\n").replace("\r", "\n").split("\n")]
    while regels and not regels[0]:
        regels.pop(0)
    while regels and not regels[-1]:
        regels.pop()
    return "\n".join(regels[:8])[:300].strip()


_players: dict[str, dict] = {}      # id → {"status": {}, "command": {}, "preview": bytes}


def _clean_id(s: str) -> str:
    s = re.sub(r"[^A-Za-z0-9_.-]", "", s)[:40].strip(".")
    return s or "onbekend"


def _player(pid: str) -> dict:
    return _players.setdefault(pid, {"status": {}, "command": copy.deepcopy(DEFAULT_COMMAND), "preview": b""})


def _pick(q: dict) -> str | None:
    pid = (q.get("player") or [""])[0]
    if pid:
        return _clean_id(pid)
    return next(iter(_players), None)


class Handler(BaseHTTPRequestHandler):
    def _send(self, data: dict, code: int = 200) -> None:
        body = json.dumps(data, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _body(self) -> dict:
        n = int(self.headers.get("Content-Length") or 0)
        raw = self.rfile.read(n) if n else b""
        try:
            d = json.loads(raw.decode("utf-8")) if raw else {}
        except ValueError:
            d = {}
        return d if isinstance(d, dict) else {}

    def do_GET(self) -> None:  # noqa: N802
        q = parse_qs(urlparse(self.path).query)
        action = (q.get("action") or [""])[0]
        with _lock:
            if action == "players":
                self._send({"ok": True, "players": [
                    {"id": pid, "online": time.time() - p["status"].get("updated_at", 0) <= 12,
                     "status": p["status"], "command": p["command"]} for pid, p in sorted(_players.items())],
                    "server_time": int(time.time())})
                return
            if action == "afbeelding_bestand":      # de laptop haalt de afbeelding op (met de API-sleutel)
                data = _afbeeldingen.get((q.get("naam") or [""])[0])
                if self.headers.get("X-Api-Key") != API_KEY:
                    self._send({"ok": False, "error": "Ongeldige API-sleutel"}, 401)
                elif data is None:
                    self._send({"ok": False, "error": "Die afbeelding is er niet"}, 404)
                else:
                    self.send_response(200)
                    self.send_header("Content-Type", "application/octet-stream")
                    self.send_header("Content-Length", str(len(data)))
                    self.end_headers()
                    self.wfile.write(data)
                return
            pid = _pick(q)
            if action == "preview":
                data = _players.get(pid, {}).get("preview", b"") if pid else b""
                self.send_response(200 if data else 404)
                self.send_header("Content-Type", "image/jpeg")
                self.end_headers()
                self.wfile.write(data)
                return
            if action == "status":
                p = _player(pid) if pid else {"status": {}, "command": copy.deepcopy(DEFAULT_COMMAND)}
                online = time.time() - p["status"].get("updated_at", 0) <= 12
                self._send({"ok": True, "player": pid, "online": online, "status": p["status"],
                            "command": p["command"], "server_time": int(time.time())})
                return
        self._send({"ok": False, "error": "Onbekende actie"}, 404)

    def do_POST(self) -> None:  # noqa: N802
        q = parse_qs(urlparse(self.path).query)
        action = (q.get("action") or [""])[0]
        if action == "afbeeldingen":                # een afbeelding aanbieden: de inhoud is de hele aanvraag
            from cineplayer.afbeelding import naam_voor
            n = int(self.headers.get("Content-Length") or 0)
            data = self.rfile.read(n) if n else b""
            try:
                naam = naam_voor(data)
            except ValueError:
                self._send({"ok": False, "error": "Dat is geen PNG, JPG, GIF of WebP"}, 400)
                return
            with _lock:
                _afbeeldingen[naam] = data
            print(f"afbeelding {naam} ({len(data)} bytes)", flush=True)
            self._send({"ok": True, "naam": naam})
            return
        body = self._body()
        if action == "poll":
            key = self.headers.get("X-Api-Key") or body.pop("key", None)
            if key != API_KEY:
                self._send({"ok": False, "error": "Ongeldige API-sleutel"}, 401)
                return
            pid = _clean_id(str(body.get("id") or body.get("hostname") or ""))
            with _lock:
                p = _player(pid)
                if isinstance(body.get("overlay"), dict) and body["overlay"].get("preview"):
                    p["preview"] = base64.b64decode(body["overlay"].pop("preview"))
                body["id"] = pid
                p["status"].update(body)
                p["status"]["updated_at"] = int(time.time())
                cmd = dict(p["command"])
            self._send({"ok": True, "command": cmd, "server_time": int(time.time())})
            return
        if action == "command":
            with _lock:
                pid = _pick(q) or _clean_id(str(body.get("player") or ""))
                p = _player(pid)
                _command, _status = p["command"], p["status"]
                videos = [v for v in _status.get("videos", []) if isinstance(v, str)]
                c = body.get("cmd")
                if c == "play":
                    _command["video"] = body.get("video")
                    _command["playlist"] = None
                    _command["spotlight"] = None        # een film of speellijst kiezen stopt de spotlight
                    _command["youtube"] = None          # en YouTube
                elif c == "playlist":
                    _command["playlist"] = body.get("name")
                    _command["video"] = None
                    _command["spotlight"] = None
                    _command["youtube"] = None
                elif c == "youtube":
                    from cineplayer.youtube import video_id
                    url = body.get("url")
                    yt = video_id(url) if url else None
                    if url and yt is None:
                        self._send({"ok": False, "error": "Dit is geen link naar een YouTube-video."}, 400)
                        return
                    _command["youtube"] = yt            # de laptop krijgt alleen het nummer, nooit de link
                    if yt:
                        _command["spotlight"] = None
                elif c in ("next", "prev") and _command.get("youtube") and not _command.get("spotlight"):
                    pass                                # YouTube speelt: er is geen vorige of volgende
                elif c == "spotlight":
                    naam = body.get("naam")
                    _command["spotlight"] = naam if isinstance(naam, str) and re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,39}", naam) else None
                elif c in ("next", "prev") and (_command.get("playlist") or _command.get("spotlight")):
                    sk = _command.setdefault("skip", {"n": 0, "delta": 0})
                    sk["n"] = int(sk.get("n", 0)) + 1
                    sk["delta"] = 1 if c == "next" else -1
                elif c in ("next", "prev") and videos:
                    huidig = _status.get("video") if _status.get("video") in videos else _command.get("video")
                    try:
                        i = videos.index(huidig)    # vanaf de film die echt speelt (de speler loopt door de map)
                    except ValueError:
                        i = -1 if c == "next" else 0
                    i = (i + 1) % len(videos) if c == "next" else (i - 1) % len(videos)
                    _command["video"] = videos[i]
                elif c == "rescan":
                    _command["rescan"] = int(_command.get("rescan", 0)) + 1
                elif c == "seek":
                    sk = _command.setdefault("seek", {"n": 0, "delta": 0})
                    sk["n"] = int(sk.get("n", 0)) + 1
                    if body.get("naar") is not None:        # naar een vast moment, seconden vanaf het begin
                        sk["delta"], sk["naar"] = 0, max(0.0, min(86400.0, round(float(body["naar"]), 1)))
                    else:
                        sk["delta"], sk["naar"] = max(-600, min(600, int(body.get("delta", 30)))), None
                elif c == "overlay":
                    ov = _command["overlay"]
                    if body.get("stand") in ("uit", "aan", "af_en_toe"):
                        ov["aan"] = body["stand"] != "uit"
                        ov["af_en_toe"] = body["stand"] == "af_en_toe"
                    elif "aan" in body:                     # oude manier: alleen aan of uit
                        ov["aan"] = bool(body["aan"])
                        ov["af_en_toe"] = False
                    if body.get("modus") in ("highlight", "avond", "gewoon"):
                        ov["modus"] = body["modus"]
                    if "geschiedenis" in body:
                        ov["geschiedenis"] = max(0, min(720, int(body["geschiedenis"])))
                    for veld, sleutel in (("tekst_s", "tekst"), ("schoon_s", "schoon")):   # seconden bij 'af en toe'
                        if body.get(veld) is not None:
                            ov.setdefault("ritme", {"tekst": 30, "schoon": 30})[sleutel] = max(3, min(3600, int(round(float(body[veld])))))
                    if isinstance(body.get("eigen_tekst"), str):        # eigen tekst in plaats van het programma
                        ov["eigen_tekst"] = eigen_tekst_van(body["eigen_tekst"])
                        if ov["eigen_tekst"]:
                            ov["evenementen"] = {**ov.get("evenementen", {}), "aan": False}
                    if isinstance(body.get("evenementen"), dict):       # de evenementen van LAB-1 in plaats van het programma
                        from cineplayer.config import evenementen_van
                        ov["evenementen"] = evenementen_van({**ov.get("evenementen", {}), **body["evenementen"]})
                        if ov["evenementen"]["aan"]:
                            ov["eigen_tekst"] = ""
                    if isinstance(body.get("eigen_opmaak"), dict):      # opmaak van de eigen tekst: meegestuurde velden vervangen
                        from cineplayer.config import eigen_opmaak_van
                        ov["eigen_opmaak"] = eigen_opmaak_van({**ov.get("eigen_opmaak", {}), **body["eigen_opmaak"]})
                    if isinstance(body.get("afbeelding"), dict):        # afbeelding over de film: meegestuurde velden vervangen
                        from cineplayer.config import afbeelding_van
                        nieuw = afbeelding_van({**ov.get("afbeelding", {}), **body["afbeelding"]})
                        if nieuw["naam"] and nieuw["naam"] not in _afbeeldingen:
                            self._send({"ok": False, "error": "Die afbeelding is er niet (eerst aanbieden met action=afbeeldingen)"}, 400)
                            return
                        ov["afbeelding"], ov["afbeeldingen"] = nieuw, [nieuw] if nieuw["naam"] else []
                    if isinstance(body.get("afbeeldingen"), list):      # meer tegelijk: de hele lijst, de onderste eerst
                        from cineplayer.config import afbeeldingen_van
                        lijst = afbeeldingen_van({"afbeeldingen": body["afbeeldingen"]})
                        if any(a["naam"] not in _afbeeldingen for a in lijst):
                            self._send({"ok": False, "error": "Die afbeelding is er niet (eerst aanbieden met action=afbeeldingen)"}, 400)
                            return
                        ov["afbeeldingen"] = lijst
                        ov["afbeelding"] = dict(lijst[0]) if lijst else {**ov.get("afbeelding", {}), "naam": ""}
                elif c == "uitlijnen" and body.get("element") in ("geheel", "titel", "lijst"):
                    u = _command["overlay"]["uitlijning"][body["element"]]
                    if body.get("reset"):
                        u.update(copy.deepcopy(DEFAULT_COMMAND["overlay"]["uitlijning"][body["element"]]))
                    else:
                        u["x"] = max(-60, min(60, round(u["x"] + float(body.get("dx", 0)), 2)))
                        u["y"] = max(-60, min(60, round(u["y"] + float(body.get("dy", 0)), 2)))
                        u["s"] = max(20, min(400, int(round(u["s"] + float(body.get("ds", 0))))))
                else:
                    self._send({"ok": False, "error": "Onbekende opdracht"}, 400)
                    return
                _command["seq"] = int(_command.get("seq", 0)) + 1
                _command["issued_at"] = int(time.time())
                cmd = dict(_command)
            print(f"opdracht voor {pid}:", json.dumps(cmd, ensure_ascii=False), flush=True)
            self._send({"ok": True, "command": cmd})
            return
        self._send({"ok": False, "error": "Onbekende actie"}, 404)

    def log_message(self, fmt: str, *args) -> None:  # stiller
        if "action=poll" not in (args[0] if args else ""):
            super().log_message(fmt, *args)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=8765)
    a = ap.parse_args()
    srv = ThreadingHTTPServer(("127.0.0.1", a.port), Handler)
    print(f"dev_server op http://127.0.0.1:{a.port}/api.php  (Ctrl+C stopt)", flush=True)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
