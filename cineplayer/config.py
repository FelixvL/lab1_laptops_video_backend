"""
CinePlayer — instellingen (settings.json) en lokale toestand (state.json), geen Qt.

settings.json  wordt door jou ingevuld: serveradres, API-sleutel, videomap, polling-interval.
state.json     schrijft de speler zelf: laatst toegepaste opdracht en per video de positie,
               zodat hij na een herstart (of na wisselen) verdergaat waar die film was.
"""

from __future__ import annotations

import json
import logging
import os
import re
import socket
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

from .afbeelding import naam_ok
from .ritme import VERBORGEN_S, ZICHTBAAR_S

_log = logging.getLogger("cineplayer.config")

APP_ROOT = Path(__file__).resolve().parent.parent
SETTINGS_FILE = APP_ROOT / "settings.json"
STATE_FILE = APP_ROOT / "state.json"

MODI = ("highlight", "avond", "gewoon")      # zoals op de lobby-site; 'gewoon' = alles even wit


def clean_player_id(s: str) -> str:
    """Zelfde regels als clean_player_id() in php/lib.php: letters, cijfers, _ . -, max 40 tekens."""
    s = re.sub(r"[^A-Za-z0-9_.-]", "", s)[:40].strip(".")
    return s or "onbekend"
# Uitlijning per element: x in % van de breedte, y in % van de hoogte, s = schaal in %.
# Standaard = de stand van de lobby-site op 13 november 2026 (config.json → uitlijning.lobby).
DEFAULT_UITLIJNING: dict[str, dict[str, float]] = {
    "geheel": {"x": 0, "y": 7, "s": 95},
    "titel": {"x": 0, "y": 3, "s": 60},
    "lijst": {"x": 1, "y": 0, "s": 55},
}
# 'af en toe': hoeveel seconden de tekst in beeld is en hoeveel seconden de film schoon is (instelbaar op het paneel)
RITME_MIN_S, RITME_MAX_S = 3, 3600
DEFAULT_RITME: dict[str, int] = {"tekst": int(ZICHTBAAR_S), "schoon": int(VERBORGEN_S)}
# Eigen tekst van het paneel: staat die er, dan toont de tekstlaag die in plaats van het programma.
# Zelfde grenzen als in php/lib.php (het paneel weigert langer; hier alleen als vangnet).
EIGEN_TEKST_MAX, EIGEN_TEKST_REGELS = 300, 8
# Opmaak van de eigen tekst (wens van de eigenaar, 8 december: grootte, plek, kleur en per regel anders).
#   s      grootte in procent van de standaardmaat (de maat van de titel); past het niet, dan wordt alles kleiner
#   x, y   plek binnen de vrije ruimte: -50 = tegen de linker-/bovenrand, 0 = midden, 50 = tegen de rechter-/onderrand
#   lijn   de regels onder elkaar links, in het midden of rechts
#   kleur  #rrggbb      letter  dik (Bebas Neue Bold), dun (Bebas Neue Light) of gewoon (met kleine letters)
#   regels per regel van de tekst: s (procent van de grootte hierboven), kleur en letter (None = zoals het geheel)
EIGEN_LETTERS = ("dik", "dun", "gewoon")
EIGEN_LIJNEN = ("links", "midden", "rechts")
EIGEN_S = (20, 400)              # grootte van het geheel
EIGEN_REGEL_S = (30, 300)        # grootte van één regel ten opzichte van het geheel
DEFAULT_EIGEN_OPMAAK: dict[str, Any] = {"s": 100, "x": 0, "y": 0, "lijn": "midden", "kleur": "#ffffff",
                                        "letter": "dik", "regels": []}
AFBEELDING_S = (5, 100)          # grootte van de afbeelding: procent van het scherm (100 = zo groot als past)
DEFAULT_AFBEELDING: dict[str, Any] = {"naam": "", "s": 40, "x": 0, "y": 0}
AFBEELDINGEN_MAX = 8             # zoveel afbeeldingen tegelijk over de film (zoals AFBEELDING_TEGELIJK in php/lib.php)
EVENEMENTEN_S = (40, 200)        # grootte van de evenementen: procent van de standaardmaat
EVENEMENTEN_VORMEN = ("poster", "stom")     # met de poster over de film, of als tussentitel van een stomme film
DEFAULT_EVENEMENTEN: dict[str, Any] = {"aan": False, "vorm": "poster", "s": 100, "x": -50, "y": 50}      # standaard linksonder
DEFAULT_OVERLAY: dict[str, Any] = {"aan": False, "af_en_toe": False, "ritme": dict(DEFAULT_RITME),
                                   "modus": "highlight", "geschiedenis": 30,
                                   "uitlijning": {k: dict(v) for k, v in DEFAULT_UITLIJNING.items()},
                                   "eigen_tekst": "",
                                   "eigen_opmaak": {**DEFAULT_EIGEN_OPMAAK, "regels": []},
                                   "evenementen": dict(DEFAULT_EVENEMENTEN),
                                   "afbeelding": dict(DEFAULT_AFBEELDING)}


def uitlijning_van(v: Any, basis: dict[str, dict[str, float]] | None = None) -> dict[str, dict[str, float]]:
    """Uitlijning samenvoegen met de standaard (of `basis`); ongeldige waarden genegeerd, begrensd
    zoals op de site (x/y -60..60, s 20..400)."""
    out = {k: dict(d) for k, d in (basis or DEFAULT_UITLIJNING).items()}
    if isinstance(v, dict):
        for el, d in v.items():
            if el in out and isinstance(d, dict):
                for key, lo, hi in (("x", -60, 60), ("y", -60, 60), ("s", 20, 400)):
                    try:
                        if key in d:
                            out[el][key] = max(lo, min(hi, round(float(d[key]), 2)))
                    except (TypeError, ValueError):
                        pass
    return out


def ritme_van(v: Any) -> dict[str, int]:
    """Seconden tekst en seconden schoon voor 'af en toe'; ontbrekend of ongeldig = 30, begrensd 3..3600."""
    out = dict(DEFAULT_RITME)
    if isinstance(v, dict):
        for k in out:
            try:
                if k in v and not isinstance(v[k], bool):
                    out[k] = max(RITME_MIN_S, min(RITME_MAX_S, int(round(float(v[k])))))
            except (TypeError, ValueError):
                pass
    return out


def eigen_tekst_van(v: Any) -> str:
    """Eigen tekst netjes maken zoals clean_eigen_tekst() in php/lib.php: regeleinden gelijkgetrokken, per regel
    dubbele spaties weg, lege regels aan begin en eind weg. Leeg = geen eigen tekst (dan het programma)."""
    if not isinstance(v, str):
        return ""
    regels = [" ".join(r.split()) for r in v.replace("\r\n", "\n").replace("\r", "\n").split("\n")]
    while regels and not regels[0]:
        regels.pop(0)
    while regels and not regels[-1]:
        regels.pop()
    return "\n".join(regels[:EIGEN_TEKST_REGELS])[:EIGEN_TEKST_MAX].strip()


def _getal(v: Any, lo: float, hi: float, std: float) -> float:
    """Een getal tussen lo en hi; ontbrekend of ongeldig = std. Hele getallen blijven heel."""
    try:
        if v is None or isinstance(v, bool):
            return std
        g = max(lo, min(hi, round(float(v), 1)))
    except (TypeError, ValueError):
        return std
    return int(g) if g == int(g) else g


def _kleur(v: Any) -> str | None:
    """Een kleur als #rrggbb (kleine letters), of None als het er geen is."""
    return v.lower() if isinstance(v, str) and re.fullmatch(r"#[0-9a-fA-F]{6}", v) else None


def eigen_opmaak_van(v: Any) -> dict[str, Any]:
    """Opmaak van de eigen tekst netjes maken zoals clean_eigen_opmaak() in php/lib.php: onbekend of ongeldig =
    standaard, dus een paneel van ervoor (zonder dit veld) geeft de tekst zoals hij was: wit, groot, in het midden."""
    d = v if isinstance(v, dict) else {}
    uit: dict[str, Any] = {
        "s": _getal(d.get("s"), *EIGEN_S, 100),
        "x": _getal(d.get("x"), -50, 50, 0),
        "y": _getal(d.get("y"), -50, 50, 0),
        "lijn": d.get("lijn") if d.get("lijn") in EIGEN_LIJNEN else "midden",
        "kleur": _kleur(d.get("kleur")) or "#ffffff",
        "letter": d.get("letter") if d.get("letter") in EIGEN_LETTERS else "dik",
        "regels": [],
    }
    regels = d.get("regels")
    for r in (regels if isinstance(regels, list) else [])[:EIGEN_TEKST_REGELS]:
        r = r if isinstance(r, dict) else {}
        uit["regels"].append({"s": _getal(r.get("s"), *EIGEN_REGEL_S, 100),
                              "kleur": _kleur(r.get("kleur")),
                              "letter": r.get("letter") if r.get("letter") in EIGEN_LETTERS else None})
    while uit["regels"] and uit["regels"][-1] == {"s": 100, "kleur": None, "letter": None}:
        uit["regels"].pop()              # regels zonder eigen opmaak aan het eind hoeven er niet in
    return uit


def afbeelding_van(v: Any) -> dict[str, Any]:
    """De afbeelding over de film netjes maken zoals clean_afbeelding() in php/lib.php. `naam` is het bestand op
    het paneel (16 tekens van het controlegetal plus de extensie; leeg = geen afbeelding, en alles wat geen
    naam is ook), `s` de grootte in procent van het scherm, `x` en `y` de plek binnen de vrije ruimte."""
    d = v if isinstance(v, dict) else {}
    naam = d.get("naam")
    return {"naam": naam if naam_ok(naam) else "",
            "s": _getal(d.get("s"), *AFBEELDING_S, DEFAULT_AFBEELDING["s"]),
            "x": _getal(d.get("x"), -50, 50, 0),
            "y": _getal(d.get("y"), -50, 50, 0)}


def afbeeldingen_van(overlay: Any) -> list[dict[str, Any]]:
    """De afbeeldingen die tegelijk over de film staan, de onderste eerst. Een paneel van voor 13 december 2026 kent
    alleen `afbeelding` (één): die is dan de hele lijst. Elke afbeelding staat er hooguit één keer in."""
    d = overlay if isinstance(overlay, dict) else {}
    lijst = d.get("afbeeldingen")
    uit: dict[str, dict[str, Any]] = {}
    for v in lijst if isinstance(lijst, list) else [d.get("afbeelding")]:
        a = afbeelding_van(v)
        if a["naam"] and a["naam"] not in uit and len(uit) < AFBEELDINGEN_MAX:
            uit[a["naam"]] = a
    return list(uit.values())


def evenementen_van(v: Any) -> dict[str, Any]:
    """De evenementen van LAB-1 in plaats van het filmprogramma: `aan`, `vorm` ('poster', of 'stom': als tussentitel van
    een stomme film, dan vult de kaart het hele scherm), `s` de grootte (procent van de standaard), `x` en `y` de plek
    binnen de vrije ruimte (-50..50). Zoals clean_evenementen() in php/lib.php."""
    d = v if isinstance(v, dict) else {}
    return {"aan": d.get("aan") is True,
            "vorm": d["vorm"] if d.get("vorm") in EVENEMENTEN_VORMEN else DEFAULT_EVENEMENTEN["vorm"],
            "s": _getal(d.get("s"), *EVENEMENTEN_S, DEFAULT_EVENEMENTEN["s"]),
            "x": _getal(d.get("x"), -50, 50, DEFAULT_EVENEMENTEN["x"]),
            "y": _getal(d.get("y"), -50, 50, DEFAULT_EVENEMENTEN["y"])}


def parse_overlay(v: Any, basis_uitlijning: dict[str, dict[str, float]] | None = None) -> dict[str, Any]:
    """Tekstlaag-instellingen uit command.json/state.json netjes maken (onbekend = standaard)."""
    d = v if isinstance(v, dict) else {}
    try:
        geschiedenis = max(0, min(720, int(d.get("geschiedenis", 30))))
    except (TypeError, ValueError):
        geschiedenis = 30
    modus = d.get("modus")
    afbeeldingen = afbeeldingen_van(d)
    # aan + af_en_toe = de stand 'af en toe' (ritme.py); een paneel zonder dit veld geeft gewoon aan of uit
    return {"aan": bool(d.get("aan", False)),
            "af_en_toe": bool(d.get("af_en_toe", False)),
            "ritme": ritme_van(d.get("ritme")),
            "modus": modus if modus in MODI else "highlight",
            "geschiedenis": geschiedenis,
            "uitlijning": uitlijning_van(d.get("uitlijning"), basis_uitlijning),
            "eigen_tekst": eigen_tekst_van(d.get("eigen_tekst")),
            "eigen_opmaak": eigen_opmaak_van(d.get("eigen_opmaak")),
            "evenementen": evenementen_van(d.get("evenementen")),
            # afbeeldingen over de film, los van de stand van de tekst (afbeelding_laag.py); `afbeelding` is de eerste
            # ervan: die kijkt een paneel dat er maar één kent
            "afbeelding": dict(afbeeldingen[0]) if afbeeldingen else {**afbeelding_van(d.get("afbeelding")), "naam": ""},
            "afbeeldingen": afbeeldingen}


def _read_json(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as e:
        _log.warning("%s onleesbaar: %s", path.name, e)
        return {}
    return data if isinstance(data, dict) else {}


def _write_json(path: Path, data: dict[str, Any]) -> bool:
    tmp = path.with_name(path.name + ".tmp")
    try:
        tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
        os.replace(tmp, path)
        return True
    except OSError as e:
        _log.warning("%s niet opgeslagen: %s", path.name, e)
        try:
            tmp.unlink(missing_ok=True)
        except OSError:
            pass
        return False


@dataclass
class Config:
    server_url: str = ""
    api_key: str = ""
    videos_dir: Path = APP_ROOT / "videos"
    poll_seconds: float = 3.0
    rescan_seconds: float = 30.0
    request_timeout: float = 6.0
    player_id: str = ""            # naam waarmee deze laptop zich meldt op het paneel (leeg = hostnaam)
    programma_url: str = "https://www.lab-1.nl/list2"   # feed met het filmprogramma (tekstlaag)
    overlay_uitlijning: dict[str, Any] | None = None     # optioneel: geheel/titel/lijst {x, y, s} zoals op de site
    scherm: str = ""                                     # op welk scherm: "" = waar cmd stond, "1", "2", … of een naam
    settings_path: Path = SETTINGS_FILE                  # waar deze instellingen vandaan komen (voor opslaan)

    @property
    def remote_enabled(self) -> bool:
        return bool(self.server_url and self.api_key)


def load_config(path: Path = SETTINGS_FILE) -> Config:
    d = _read_json(path)
    cfg = Config()
    cfg.settings_path = Path(path)
    cfg.server_url = str(d.get("server_url") or "").strip()
    cfg.api_key = str(d.get("api_key") or "").strip()
    videos = str(d.get("videos_dir") or "videos")
    vp = Path(videos)
    cfg.videos_dir = vp if vp.is_absolute() else (path.parent / vp)
    cfg.poll_seconds = max(1.0, float(d.get("poll_seconds") or 3.0))
    cfg.rescan_seconds = max(5.0, float(d.get("rescan_seconds") or 30.0))
    cfg.request_timeout = max(2.0, float(d.get("request_timeout") or 6.0))
    cfg.player_id = clean_player_id(str(d.get("player_id") or socket.gethostname()))
    cfg.programma_url = str(d.get("programma_url") or cfg.programma_url).strip()
    u = d.get("overlay_uitlijning")
    cfg.overlay_uitlijning = uitlijning_van(u) if isinstance(u, dict) else None
    s = d.get("scherm")
    cfg.scherm = str(s).strip() if isinstance(s, (str, int)) and not isinstance(s, bool) else ""
    return cfg


def update_settings(path: Path, **changes: Any) -> bool:
    """Sleutels in settings.json bijwerken (de rest blijft staan); voor het instellingenvenster."""
    d = _read_json(Path(path))
    d.update(changes)
    return _write_json(Path(path), d)


@dataclass
class State:
    video: str | None = None       # relatief pad binnen de videomap (één film in herhaling)
    playlist: str | None = None    # naam van de speellijst die speelt (dan is `video` leeg)
    spotlight: str | None = None   # naam van de spotlight die speelt (gaat voor op video en speellijst)
    youtube: str | None = None     # nummer van de YouTube-video die als achtergrond speelt (gaat voor op video en speellijst)
    playlist_pos: dict[str, dict[str, float]] = field(default_factory=dict)   # per speellijst: {index, pos}
    skip_n: int = -1               # laatst toegepaste vorige/volgende-opdracht binnen een speellijst
    seq: int = -1                  # laatst toegepaste opdrachtvolgnummer (-1 = nog geen)
    rescan: int = 0
    overlay: dict[str, Any] = field(default_factory=lambda: parse_overlay(None))   # tekstlaag over de video
    positions: dict[str, float] = field(default_factory=dict)   # per video: waar hij was (seconden), voor hervatten
    seek_n: int = -1               # laatst toegepaste spring-opdracht van het paneel (-1 = nog geen)
    extra: dict[str, Any] = field(default_factory=dict)

    @classmethod
    def load(cls, path: Path = STATE_FILE) -> "State":
        d = _read_json(path)
        st = cls()
        v = d.get("video")
        st.video = str(v) if isinstance(v, str) and v else None
        v = d.get("playlist")
        st.playlist = str(v) if isinstance(v, str) and v else None
        v = d.get("spotlight")
        st.spotlight = str(v) if isinstance(v, str) and v else None
        v = d.get("youtube")
        st.youtube = v if isinstance(v, str) and re.fullmatch(r"[A-Za-z0-9_-]{11}", v) else None
        pp = d.get("playlist_pos")
        if isinstance(pp, dict):
            for k, v in pp.items():
                try:
                    st.playlist_pos[str(k)] = {"index": int(v.get("index", 0)), "pos": round(float(v.get("pos", 0)), 1)}
                except (AttributeError, TypeError, ValueError):
                    pass
        try:
            st.skip_n = int(d.get("skip_n", -1))
        except (TypeError, ValueError):
            st.skip_n = -1
        try:
            st.seq = int(d.get("seq", -1))
        except (TypeError, ValueError):
            st.seq = -1
        try:
            st.rescan = int(d.get("rescan", 0))
        except (TypeError, ValueError):
            st.rescan = 0
        st.overlay = parse_overlay(d.get("overlay"))
        pos = d.get("positions")
        if isinstance(pos, dict):
            for k, v in pos.items():
                try:
                    if isinstance(k, str) and float(v) > 0:
                        st.positions[k] = round(float(v), 1)
                except (TypeError, ValueError):
                    pass
        try:
            st.seek_n = int(d.get("seek_n", -1))
        except (TypeError, ValueError):
            st.seek_n = -1
        return st

    def save(self, path: Path = STATE_FILE) -> bool:
        d = asdict(self)
        d.pop("extra", None)
        return _write_json(path, d)
