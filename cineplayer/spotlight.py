"""
CinePlayer — Spotlight: één film of één evenement uitgelicht, zonder Qt.

Een spotlight is een map `spotlight/<naam>/` naast player.py (niet in git) met:

    film.json     titel, regie, cast, een paar zinnen, feiten, perscitaten, adres voor tickets,
                  en welke stukken van de trailer gebruikt worden
    poster.jpg    de poster (of .png)
    trailer.mp4   de trailer (elk formaat dat mpv speelt)
    foto's        optioneel, hooguit vier: komen als losse kaarten in beeld (scène `fotos`)

Een evenement is dezelfde map met in film.json `"soort": "evenement"`. Het staat niet in het
filmprogramma van lab-1.nl, dus de data staan in film.json zelf (`"data"`: datum, begintijd, eindtijd).
De kleine opschriften passen zich aan (LABELS) en zijn per spotlight te overschrijven (`"labels"`);
zo wordt de cast-scène bij een dansavond "DE MUZIEK" met de stijlen. `"confetti"` (een lijst
kleuren) laat het confetti regenen over de titel, de foto's en de slotkaart.

De speler maakt daar een doorlopende voorstelling van (zie `draaiboek`): het LAB-1-logo, de titel
die in beeld komt, stukken trailer met geluid, de cast naast de poster, de agenda (alle komende
dagen met tijden en zalen, uit het programma van lab-1.nl), perscitaten, het verhaal, de
eerstvolgende voorstelling met aftellen, en een slotkaart met een QR-code naar de tickets.
Daarna begint het opnieuw.

Dit bestand is de inhoud en de regie: `laad_film`, `vind_films`, de speeltijden van deze film uit
het programma (`voorstellingen`, `stand_op`) en het draaiboek (`draaiboek`, `plek`). Het tekenen
staat in spotlight_beeld.py, het aansturen van mpv in spotlight_laag.py.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Any

from .programma import Dag

# de kleine opschriften per soort spotlight; film.json mag ze stuk voor stuk overschrijven ("labels")
LABELS: dict[str, dict[str, str]] = {
    "film": {
        "titel": "NU TE ZIEN IN LAB-1", "geen": "BINNENKORT IN LAB-1", "trailer": "TRAILER",
        "cast": "MET", "regie": "REGIE", "fotos": "BEELDEN UIT DE FILM",
        "agenda": "TE ZIEN IN LAB-1", "agenda_logo": "NU IN DE BIOSCOOP",
        "geen_tijden": "KIJK OP LAB-1.NL VOOR DE SPEELTIJDEN", "verhaal": "HET VERHAAL",
        "wanneer": "EERSTVOLGENDE VOORSTELLING", "daarna": "DAARNA",
        "tickets": "SCAN VOOR TICKETS", "kassa": "OF AAN DE KASSA",
    },
    "evenement": {
        "titel": "EVENEMENT IN LAB-1", "geen": "BINNENKORT IN LAB-1", "trailer": "SFEERIMPRESSIE",
        "cast": "MET", "regie": "DOOR", "fotos": "ZO ZIET DAT ERUIT",
        "agenda": "KOM NAAR LAB-1", "agenda_logo": "KEIZERSGRACHT 19 · EINDHOVEN",
        "geen_tijden": "KIJK OP LAB-1.NL VOOR DE DATA", "verhaal": "WAT IS HET",
        "wanneer": "DE EERSTVOLGENDE KEER", "daarna": "DAARNA",
        "tickets": "SCAN VOOR TICKETS", "kassa": "KEIZERSGRACHT 19 · EINDHOVEN",
    },
}

APP_ROOT = Path(__file__).resolve().parent.parent
SPOTLIGHT_DIR = APP_ROOT / "spotlight"

IN_S = 0.5          # elke scène komt uit zwart ...
UIT_S = 0.35        # ... en gaat naar zwart; onder dat zwart springt de trailer naar het volgende stuk
SFEER_TEMPO = 0.5   # onder de kaarten speelt de trailer vertraagd en zonder geluid

_MAANDEN = {m: i + 1 for i, m in enumerate(
    "januari februari maart april mei juni juli augustus september oktober november december".split())}
_DAGEN = ("MAANDAG", "DINSDAG", "WOENSDAG", "DONDERDAG", "VRIJDAG", "ZATERDAG", "ZONDAG")
_DAGEN_KORT = ("MA", "DI", "WO", "DO", "VR", "ZA", "ZO")
_MND_KORT = ("JAN", "FEB", "MRT", "APR", "MEI", "JUN", "JUL", "AUG", "SEP", "OKT", "NOV", "DEC")
_RE_DATUM = re.compile(r"(\d{1,2})\s+([a-zé]+)\s+(\d{4})", re.I)
_RE_HAAKJES = re.compile(r"\s*\(.*?\)\s*$", re.U)
_RE_NAAM = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.-]{0,39}$")
_RE_KLEUR = re.compile(r"^#[0-9a-fA-F]{6}$")
_RE_UUR = re.compile(r"^(\d{1,2}):(\d{2})$")


@dataclass
class Voorstelling:
    wanneer: datetime
    zaal: str
    tot: datetime | None = None     # eindtijd (alleen bij een evenement bekend)


# ── de film ─────────────────────────────────────────────────────────────
@dataclass
class Film:
    naam: str                       # naam van de map; zo heet de spotlight in opdracht en status
    map: Path
    titel: str
    regie: str = ""
    cast: list[str] = field(default_factory=list)
    kop: str = ""                   # één regel onder de titel
    tekst: str = ""                 # een paar zinnen over de film
    feiten: list[str] = field(default_factory=list)                 # genre, speelduur, taal, …
    citaten: list[tuple[str, str]] = field(default_factory=list)    # (citaat, bron)
    url: str = ""                   # waar je tickets koopt (wordt de QR-code)
    poster: Path | None = None
    trailer: Path | None = None
    stukken: list[tuple[float, float]] = field(default_factory=list)   # trailer op gewone snelheid, met geluid
    sfeer: list[tuple[float, float]] = field(default_factory=list)     # trailer vertraagd achter de kaarten
    geluid: bool = True
    soort: str = "film"             # film of evenement
    labels: dict[str, str] = field(default_factory=lambda: dict(LABELS["film"]))
    aanhaling: bool = True          # de citaten tussen aanhalingstekens (bij een evenement zijn het geen citaten)
    fotos: list[Path] = field(default_factory=list)                 # hooguit vier, voor de scène `fotos`
    fotos_tekst: str = ""           # de regel onder de foto's
    data: list[Voorstelling] = field(default_factory=list)          # vaste data (evenement): staan niet in het programma
    accent: str = ""                # "#rrggbb"; leeg = uit de poster halen
    confetti: list[str] = field(default_factory=list)               # kleuren "#rrggbb"; leeg = geen confetti
    qr: list[list[bool]] | None = None                              # de QR-code naar `url`, als blokjes (rijen van 0 en 1)


def _tekst(v: Any, maxlen: int = 400) -> str:
    return " ".join(str(v).split())[:maxlen] if isinstance(v, (str, int, float)) else ""


def _lijst(v: Any) -> list:
    return v if isinstance(v, list) else []


def _bestand(map_: Path, v: Any, standaard: tuple[str, ...]) -> Path | None:
    """Een bestand ín de map van de spotlight (alleen een bestandsnaam, geen pad naar elders)."""
    namen = [Path(str(v)).name] if isinstance(v, str) and v.strip() else list(standaard)
    for n in namen:
        p = map_ / n
        if p.is_file():
            return p
    return None


def _stukken(v: Any) -> list[tuple[float, float]]:
    uit: list[tuple[float, float]] = []
    for s in _lijst(v):
        try:
            van, tot = float(s[0]), float(s[1])
        except (TypeError, ValueError, IndexError, KeyError):
            continue
        if van >= 0 and tot - van >= 0.3:
            uit.append((van, tot))
    return uit


def _qr(v: Any) -> list[list[bool]] | None:
    """`"qr": ["1110101…", …]`: de blokjes van de QR-code, zodat de laptop geen pakket nodig heeft om hem te maken."""
    rijen = _lijst(v)
    if not 21 <= len(rijen) <= 177 or any(not isinstance(r, str) or len(r) != len(rijen) or set(r) - {"0", "1"} for r in rijen):
        return None
    return [[c == "1" for c in r] for r in rijen]


def _uur(v: Any) -> tuple[int, int] | None:
    m = _RE_UUR.match(str(v).strip()) if isinstance(v, str) else None
    if not m or int(m.group(1)) > 23 or int(m.group(2)) > 59:
        return None
    return int(m.group(1)), int(m.group(2))


def _data(v: Any) -> list[Voorstelling]:
    """`"data": [{"datum": "2026-12-04", "tijd": "20:00", "tot": "00:30", "zaal": ""}]` → voorstellingen.
    Een eindtijd die vóór de begintijd ligt, is de volgende dag (na middernacht)."""
    uit: list[Voorstelling] = []
    for d in _lijst(v)[:60]:
        if not isinstance(d, dict):
            continue
        begin = _uur(d.get("tijd"))
        try:
            dag = date.fromisoformat(str(d.get("datum")))
        except ValueError:
            continue
        if begin is None:
            continue
        wanneer = datetime(dag.year, dag.month, dag.day, *begin)
        tot, eind = None, _uur(d.get("tot"))
        if eind is not None:
            tot = datetime(dag.year, dag.month, dag.day, *eind)
            if tot <= wanneer:
                tot += timedelta(days=1)
        uit.append(Voorstelling(wanneer, _tekst(d.get("zaal"), 24).upper(), tot))
    uit.sort(key=lambda x: x.wanneer)
    return uit


def laad_film(map_: Path) -> Film | None:
    """Eén spotlight lezen; None als film.json ontbreekt of onleesbaar is."""
    try:
        d = json.loads((map_ / "film.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    if not isinstance(d, dict) or not _RE_NAAM.match(map_.name):
        return None
    tr = d.get("trailer")
    tr = tr if isinstance(tr, dict) else {"bestand": tr}
    soort = "evenement" if d.get("soort") == "evenement" else "film"
    labels = dict(LABELS[soort])
    eigen = d.get("labels")
    for k, t in (eigen.items() if isinstance(eigen, dict) else ()):
        if k in labels and isinstance(t, str):
            labels[k] = _tekst(t, 48).upper()
    fotos = [f for f in (_bestand(map_, n, ()) for n in _lijst(d.get("fotos"))[:8]) if f is not None][:4]
    confetti = d.get("confetti")
    citaten = []
    for c in _lijst(d.get("citaten")):
        if isinstance(c, dict) and _tekst(c.get("tekst")):
            citaten.append((_tekst(c.get("tekst"), 80), _tekst(c.get("bron"), 40)))
    return Film(
        naam=map_.name, map=map_,
        titel=_tekst(d.get("titel"), 80) or map_.name,
        regie=_tekst(d.get("regie"), 80),
        cast=[t for t in (_tekst(c, 60) for c in _lijst(d.get("cast"))) if t][:8],
        kop=_tekst(d.get("kop"), 90),
        tekst=_tekst(d.get("tekst"), 320),
        feiten=[t for t in (_tekst(f, 40) for f in _lijst(d.get("feiten"))) if t][:5],
        citaten=citaten[:4],
        url=_tekst(d.get("url"), 200),
        poster=_bestand(map_, d.get("poster"), ("poster.jpg", "poster.png", "poster.webp")),
        trailer=_bestand(map_, tr.get("bestand"), ("trailer.mp4", "trailer.mkv", "trailer.webm", "trailer.mov")),
        stukken=_stukken(tr.get("stukken")),
        sfeer=_stukken(tr.get("sfeer")),
        geluid=d.get("geluid", True) is not False,
        soort=soort, labels=labels,
        aanhaling=d.get("aanhalingstekens", soort == "film") is not False,
        fotos=fotos, fotos_tekst=_tekst(d.get("fotos_tekst"), 80),
        data=_data(d.get("data")),
        accent=d["accent"] if isinstance(d.get("accent"), str) and _RE_KLEUR.match(d["accent"]) else "",
        confetti=[k for k in _lijst(confetti) if isinstance(k, str) and _RE_KLEUR.match(k)][:8],
        qr=_qr(d.get("qr")),
    )


def vind_films(root: Path = SPOTLIGHT_DIR) -> list[Film]:
    """Alle spotlights op deze laptop die te spelen zijn (met film.json en een trailer), op naam."""
    if not root.is_dir():
        return []
    films = []
    for m in sorted(root.iterdir(), key=lambda p: p.name.lower()):
        if m.is_dir():
            f = laad_film(m)
            if f is not None and f.trailer is not None:
                films.append(f)
    return films


# ── speeltijden van deze film, uit het programma van de site ────────────
def _sleutel(titel: str) -> str:
    return re.sub(r"[^0-9a-z]+", "", _RE_HAAKJES.sub("", titel).casefold())


def dag_datum(kop: str) -> date | None:
    """'Vrijdag  4 december 2026' → datum; None als de dagkop er anders uitziet."""
    m = _RE_DATUM.search(kop or "")
    if not m or m.group(2).lower() not in _MAANDEN:
        return None
    try:
        return date(int(m.group(3)), _MAANDEN[m.group(2).lower()], int(m.group(1)))
    except ValueError:
        return None


def voorstellingen(dagen: list[Dag] | None, titel: str, vandaag: date) -> list[Voorstelling]:
    """Alle voorstellingen van deze film in het programma, op tijd. De datum komt uit de dagkop van
    de feed; staat die er niet in, dan telt de eerste dag als vandaag, de tweede als morgen, enz."""
    sleutel = _sleutel(titel)
    uit: list[Voorstelling] = []
    for i, dag in enumerate(dagen or []):
        d = dag_datum(dag.dag) or vandaag + timedelta(days=i)
        for f in dag.films:
            if _sleutel(f.titel) != sleutel:
                continue
            try:
                uur, minuut = (int(x) for x in f.tijd.split(":"))
                uit.append(Voorstelling(datetime(d.year, d.month, d.day, uur, minuut),
                                        _RE_HAAKJES.sub("", f.zaal).strip().upper()))
            except ValueError:
                continue
    uit.sort(key=lambda v: v.wanneer)
    return uit


def alle_voorstellingen(film: Film, dagen: list[Dag] | None, vandaag: date) -> list[Voorstelling]:
    """Wat er over deze spotlight te weten is: de voorstellingen uit het programma van de site plus
    de vaste data uit film.json (een evenement staat niet in het filmprogramma)."""
    uit = voorstellingen(dagen, film.titel, vandaag) + list(film.data)
    uit.sort(key=lambda v: v.wanneer)
    return uit


def dag_label(d: date, vandaag: date, uur: int | None = None) -> str:
    if d == vandaag:
        return "VANAVOND" if uur is not None and uur >= 18 else "VANDAAG"
    if d == vandaag + timedelta(days=1):
        return "MORGEN"
    return f"{_DAGEN[d.weekday()]} {d.day} {_MND_KORT[d.month - 1]}"


def dag_kort(d: date, vandaag: date) -> str:
    if d == vandaag:
        return "VANDAAG"
    if d == vandaag + timedelta(days=1):
        return "MORGEN"
    return f"{_DAGEN_KORT[d.weekday()]} {d.day} {_MND_KORT[d.month - 1]}"


def aftellen(seconden: float) -> str:
    """Hoe lang nog: onder het uur als minuten en seconden (dat tikt op het scherm), anders uren en minuten."""
    s = max(0, int(seconden))
    if s < 3600:
        return f"{s // 60}:{s % 60:02d}"
    u, m = s // 3600, (s % 3600) // 60
    return f"{u} UUR {m} MIN" if m else f"{u} UUR"


@dataclass
class Stand:
    """Wat er op dit moment over de speeltijden te zeggen valt."""
    eerst: Voorstelling | None = None       # de eerstvolgende voorstelling
    kop: str = ""                           # VANDAAG / VANAVOND / MORGEN / ZONDAG 6 DEC; NU BEZIG als het loopt
    tijd: str = ""                          # 21:05; TOT 00:30 als het loopt
    zaal: str = ""                          # CINEMA 1; bij een evenement met eindtijd: TOT 00:30
    aftel: str = ""                         # BEGINT OVER 42:10 (vandaag) of NOG 84 DAGEN (evenement, verder weg)
    regel: str = ""                         # VANAVOND 21:05 · CINEMA 1 (onderbalk en titelkaart)
    daarna: list[tuple[str, list[str]]] = field(default_factory=list)   # [(ZA 5 DEC, [12:05, 19:15]), …]
    # alle komende voorstellingen per dag, de eerstvolgende inbegrepen: [(VANDAAG, [(21:05, CINEMA 1)]), …]
    agenda: list[tuple[str, list[tuple[str, str]]]] = field(default_factory=list)


def stand_op(vs: list[Voorstelling], nu: datetime, max_dagen: int = 4, agenda_dagen: int = 7) -> Stand:
    komend = [v for v in vs if (v.tot or v.wanneer) >= nu]      # met eindtijd: telt mee zolang het loopt
    if not komend:
        return Stand()
    e = komend[0]
    vandaag = nu.date()
    tot = e.tot.strftime("%H:%M") if e.tot else ""
    if e.wanneer < nu:                                          # het evenement is nu bezig
        st = Stand(eerst=e, kop="NU BEZIG", tijd=f"TOT {tot}", zaal=e.zaal)
        st.regel = " · ".join(x for x in ("NU BEZIG", st.tijd, e.zaal) if x)
    else:
        st = Stand(eerst=e, kop=dag_label(e.wanneer.date(), vandaag, e.wanneer.hour),
                   tijd=e.wanneer.strftime("%H:%M"), zaal=" · ".join(x for x in (f"TOT {tot}" if tot else "", e.zaal) if x))
        dagen = (e.wanneer.date() - vandaag).days
        if dagen == 0:
            st.aftel = "BEGINT OVER " + aftellen((e.wanneer - nu).total_seconds())
        elif dagen >= 2 and e.tot is not None:                  # een evenement verder weg: de dagen aftellen
            st.aftel = f"NOG {dagen} DAGEN"
        st.regel = " · ".join(x for x in (f"{st.kop} {st.tijd}" + (f" – {tot}" if tot else ""), e.zaal) if x)
    for v in komend[1:]:
        label = dag_kort(v.wanneer.date(), vandaag)
        if not st.daarna or st.daarna[-1][0] != label:
            if len(st.daarna) >= max_dagen:
                break
            st.daarna.append((label, []))
        st.daarna[-1][1].append(v.wanneer.strftime("%H:%M"))
    for v in komend:
        label = dag_label(v.wanneer.date(), vandaag)
        if not st.agenda or st.agenda[-1][0] != label:
            if len(st.agenda) >= agenda_dagen:
                break
            st.agenda.append((label, []))
        st.agenda[-1][1].append((v.wanneer.strftime("%H:%M") + (v.tot.strftime(" – %H:%M") if v.tot else ""), v.zaal))
    return st


# ── het draaiboek ───────────────────────────────────────────────────────
@dataclass
class Scene:
    soort: str                      # opening, titel, trailer, cast, fotos, agenda, pers, verhaal, wanneer, slot
    duur: float                     # seconden op het scherm
    clips: list[tuple[float, float]] = field(default_factory=list)   # wat de trailer eronder speelt (van, tot)
    tempo: float = 1.0
    geluid: bool = False

    def clip_op(self, t: float) -> tuple[int, int, float]:
        """Welke clip er op moment t (seconden in de scène) hoort te spelen: (volgnummer, clip, seconden
        in die clip). Zijn de clips op, dan beginnen ze opnieuw; het volgnummer telt dan door."""
        if not self.clips:
            return -1, -1, 0.0
        rest = max(0.0, t) * self.tempo
        ronde = 0
        while True:
            for i, (van, tot) in enumerate(self.clips):
                lengte = max(0.3, tot - van)
                if rest < lengte:
                    return ronde * len(self.clips) + i, i, rest
                rest -= lengte
            ronde += 1


def _auto_stukken(duur: float) -> list[tuple[float, float]]:
    """Geen stukken opgegeven: drie stukken van tien seconden, verspreid over het midden van de trailer
    (het begin is vaak een logo, het eind de titelkaart)."""
    if duur < 40:
        return [(max(0.0, duur * 0.15), max(1.0, duur * 0.85))] if duur > 3 else []
    lengte = 10.0
    return [(round(duur * f, 1), round(duur * f + lengte, 1)) for f in (0.14, 0.40, 0.66)]


def draaiboek(film: Film, trailer_duur: float) -> list[Scene]:
    """De volgorde van de scènes voor deze film. `trailer_duur` (seconden) is nodig om stukken te
    kiezen als film.json ze niet noemt, en om opgegeven stukken binnen de trailer te houden."""
    eind = max(1.0, trailer_duur - 0.3) if trailer_duur > 0 else 1e9
    def binnen(lijst: list[tuple[float, float]]) -> list[tuple[float, float]]:
        return [(van, min(tot, eind)) for van, tot in lijst if van < eind - 0.5]
    stukken = binnen(film.stukken) or binnen(_auto_stukken(trailer_duur))
    sfeer = binnen(film.sfeer) or stukken or [(0.0, eind if eind < 1e8 else 10.0)]

    volgende = 0
    def kaart(soort: str, duur: float) -> Scene:
        """Een kaart met vertraagde trailer erachter: neemt zoveel sfeerclips als nodig om de duur te vullen."""
        nonlocal volgende
        nodig, clips = duur * SFEER_TEMPO, []
        while nodig > 0 and len(clips) < len(sfeer):
            van, tot = sfeer[volgende % len(sfeer)]
            volgende += 1
            clips.append((van, tot))
            nodig -= tot - van
        return Scene(soort, duur, clips, SFEER_TEMPO, False)

    def trailer(i: int) -> Scene | None:
        if i >= len(stukken):
            return None
        van, tot = stukken[i]
        return Scene("trailer", round(min(14.0, tot - van), 2), [(van, tot)], 1.0, film.geluid)

    scenes: list[Scene | None] = [
        Scene("opening", 5.0, sfeer[:1], SFEER_TEMPO, False),
        kaart("titel", 8.0),
        trailer(0),
        kaart("cast", 7.0 + 0.7 * min(6, len(film.cast))) if film.cast or film.regie else None,
        kaart("fotos", 5.0 + 1.6 * len(film.fotos)) if film.fotos else None,
        trailer(1),
        kaart("agenda", 11.0),
        kaart("pers", 3.4 * len(film.citaten) + 0.6) if film.citaten else None,
        kaart("verhaal", 10.0) if film.tekst else None,
        trailer(2),
        kaart("wanneer", 12.0),
        Scene("slot", 9.0, sfeer[:1], SFEER_TEMPO, False),
    ]
    return [s for s in scenes if s is not None]


def totaal(scenes: list[Scene]) -> float:
    return sum(s.duur for s in scenes)


def plek(scenes: list[Scene], t: float) -> tuple[int, float]:
    """Welke scène er op moment t (seconden sinds het begin, loopt rond) speelt en hoever die is."""
    if not scenes:
        return -1, 0.0
    t %= totaal(scenes)
    for i, s in enumerate(scenes):
        if t < s.duur:
            return i, t
        t -= s.duur
    return len(scenes) - 1, scenes[-1].duur


def begin_van(scenes: list[Scene], index: int) -> float:
    return sum(s.duur for s in scenes[: index % len(scenes)]) if scenes else 0.0
