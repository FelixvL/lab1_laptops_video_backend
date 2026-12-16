"""
CinePlayer — de afbeeldingen over de film bijhouden (zie afbeelding.py voor waar ze vandaan komen).

Een eigen laag in mpv, **los van de tekstlaag**: de afbeeldingen staan er zolang het paneel ze aan heeft
staan en er een film speelt, ook als de tekst uit staat of bij 'af en toe' even weg is. De tekst komt
eroverheen (de afbeeldingen hebben in mpv het lagere nummer). Een PNG met doorzichtige delen blijft daar
doorzichtig: de film is er gewoon doorheen te zien.

Er kunnen er meer tegelijk staan (13 december 2026, gevraagd door de eigenaar), elk met een eigen plek en
grootte; de laatste van de lijst ligt bovenop. Voor mpv blijft het één laag: staan er meer, dan worden ze hier
samengevoegd tot één beeld.

- `configure([{naam, s, x, y}, …])`: wat het paneel wil. Staat een bestand nog niet op de laptop, dan wordt het
  in een eigen draad opgehaald, één tegelijk; lukt dat niet, dan na 10 seconden (oplopend tot 5 minuten)
  opnieuw. Een afbeelding die niet lukt houdt de andere niet tegen.
- `set_actief(actief, w, h)`: er speelt een film (en geen spotlight) en zo groot is het videovenster.
  Uitzetten gebeurt pas een tel later: wordt de laag meteen weer aangezet (een andere film), dan blijven de
  afbeeldingen gewoon staan en knipperen ze niet.
- `veranderd`: er is een afbeelding bij gekomen, weg, of verplaatst. De tekstlaag maakt dan een nieuwe
  miniatuur voor het paneel (`teken_in`), met het vak van elke afbeelding (`rects`).
"""

from __future__ import annotations

import logging
import threading
from pathlib import Path
from typing import Callable

from PyQt6.QtCore import QObject, QRectF, QSize, Qt, QTimer, pyqtSignal
from PyQt6.QtGui import QImage, QImageReader, QPainter

from . import afbeelding
from .afbeelding import AfbeeldingFout
from .config import afbeeldingen_van

_log = logging.getLogger("cineplayer.afbeelding")

WACHT_S = (10, 30, 60, 300)         # zo lang wachten tot de volgende poging om op te halen
MAX_ZIJDE = 3840                    # groter wordt bij het inlezen verkleind (scheelt geheugen; het scherm is kleiner)


def lees(pad: Path) -> QImage:
    """Het bestand inlezen als beeld met doorzichtigheid, rechtop (een foto van een telefoon ligt soms op zijn
    kant in het bestand). AfbeeldingFout als het geen leesbare afbeelding is."""
    lezer = QImageReader(str(pad))
    lezer.setAutoTransform(True)
    lezer.setDecideFormatFromContent(True)
    maat = lezer.size()
    if maat.isValid() and max(maat.width(), maat.height()) > MAX_ZIJDE:
        lezer.setScaledSize(maat.scaled(QSize(MAX_ZIJDE, MAX_ZIJDE), Qt.AspectRatioMode.KeepAspectRatio))
    beeld = lezer.read()
    if beeld.isNull():
        raise AfbeeldingFout(f"de laptop kan deze afbeelding niet lezen ({lezer.errorString()})")
    return beeld.convertToFormat(QImage.Format.Format_ARGB32_Premultiplied)


class _Stuk:
    """Eén afbeelding uit de lijst: het ingelezen bestand, het beeld op maat, en hoe het ophalen ervoor staat."""

    def __init__(self, naam: str) -> None:
        self.naam = naam
        self.beeld: QImage | None = None        # het ingelezen bestand
        self.kapot = False                      # het bestand bleek niet te lezen
        self.geschaald: QImage | None = None    # op maat voor het scherm
        self.fout = ""                          # waarom hij (nog) niet te zien is, voor het paneel
        self.poging = 0
        self.wacht = False                      # ophalen mislukt: wacht op de wekker


class Afbeeldinglaag(QObject):
    veranderd = pyqtSignal()                # in beeld gekomen, weg, of verplaatst: de miniatuur moet opnieuw
    _uitkomst = pyqtSignal(str, str)        # uit de ophaaldraad: naam, foutmelding ('' = gelukt)

    def __init__(self, ctrl, bron: Callable[[], tuple[str, str]], parent: QObject | None = None, *,
                 ophaler: Callable[..., Path] = afbeelding.haal_op, map_: Path | None = None,
                 in_draad: bool = True) -> None:
        super().__init__(parent)
        self.ctrl = ctrl
        self._bron = bron                       # geeft (adres van api.php, API-sleutel) van dit moment
        self._ophaler = ophaler
        self._map = map_ or afbeelding.MAP
        self._in_draad = in_draad               # tests halen op zonder draad, dan is alles meteen klaar
        self.instellingen: list[dict] = []      # wat het paneel wil, de onderste eerst
        self.rects: dict[str, dict[str, float]] = {}    # per naam waar hij staat, als fractie van het beeld (leeg = niet in beeld)
        self._stukken: dict[str, _Stuk] = {}
        self._actief = False
        self._w = self._h = 0
        self._getoond: tuple = ()               # wat er nu in mpv staat: per afbeelding (naam, links, boven, breedte, hoogte)
        self._haalt: str | None = None
        self._uitkomst.connect(self._op_uitkomst)
        self._later = QTimer(self)
        self._later.setSingleShot(True)
        self._later.timeout.connect(self._opnieuw)
        self._uit = QTimer(self)                # uitzetten, een tel later (zie set_actief)
        self._uit.setSingleShot(True)
        self._uit.setInterval(0)
        self._uit.timeout.connect(self._teken)

    # ── aansturing ──────────────────────────────────────────────────────
    @property
    def namen(self) -> list[str]:
        return [i["naam"] for i in self.instellingen]

    @property
    def zichtbaar(self) -> bool:
        return bool(self._getoond)

    @property
    def rect(self) -> dict[str, float] | None:
        """Het vak van de eerste afbeelding (voor een paneel dat er maar één kent)."""
        return self.rects.get(self.namen[0]) if self.instellingen else None

    def configure(self, afbeeldingen: list[dict] | None) -> None:
        nieuw = afbeeldingen_van({"afbeeldingen": afbeeldingen or []})
        if nieuw == self.instellingen:
            return
        oude_namen, self.instellingen = self.namen, nieuw
        if self.namen != oude_namen:
            _log.info("afbeeldingen: %s", ", ".join(self.namen) or "geen")
        self._stukken = {n: self._stukken.get(n) or _Stuk(n) for n in self.namen}
        self._haal_nu()
        self._teken()

    def set_actief(self, actief: bool, w: int = 0, h: int = 0) -> None:
        """Er speelt een film met beeld ja/nee, en de maat van het videovenster in pixels."""
        if w:
            self._w, self._h = int(w), int(h)
        self._actief = actief
        if actief:
            self._uit.stop()
            self._teken()
        elif self._getoond and not self._uit.isActive():
            self._uit.start()

    def sluit(self) -> None:
        self._later.stop()
        self._uit.stop()

    # ── ophalen ─────────────────────────────────────────────────────────
    def _klaar(self, naam: str) -> bool:
        """Staat het bestand van deze afbeelding op de laptop?"""
        try:
            return afbeelding.pad_van(naam, self._map).is_file()
        except ValueError:
            return False

    def _haal_nu(self) -> None:
        """De volgende afbeelding ophalen die er nog niet is; na afloop wordt opnieuw gekeken wat er gewild is."""
        if self._haalt:
            return                              # één tegelijk
        naam = next((s.naam for s in self._stukken.values() if not s.wacht and not self._klaar(s.naam)), None)
        if naam is None:
            return
        self._haalt = naam
        adres, sleutel = self._bron()
        doel = afbeelding.pad_van(naam, self._map)
        if self._in_draad:
            threading.Thread(target=self._werk, args=(naam, adres, sleutel, doel),
                             name="afbeelding-ophalen", daemon=True).start()
        else:
            self._werk(naam, adres, sleutel, doel)

    def _opnieuw(self) -> None:
        """De wekker na een mislukking: alles wat nog niet gelukt is mag weer."""
        for s in self._stukken.values():
            s.wacht = False
        self._haal_nu()

    def _werk(self, naam: str, adres: str, sleutel: str, doel: Path) -> None:
        """Loopt in een eigen draad: mag even duren, raakt geen Qt aan."""
        try:
            self._ophaler(adres, sleutel, naam, doel)
        except AfbeeldingFout as e:
            self._uitkomst.emit(naam, str(e) or "onbekende fout")
        except Exception as e:  # noqa: BLE001 — een fout hier mag de speler nooit raken
            _log.exception("afbeelding ophalen: onverwachte fout")
            self._uitkomst.emit(naam, f"onverwachte fout: {e}")
        else:
            self._uitkomst.emit(naam, "")

    def _op_uitkomst(self, naam: str, fout: str) -> None:
        self._haalt = None
        stuk = self._stukken.get(naam)          # None: intussen van het scherm gehaald
        if stuk is not None and fout:
            stuk.fout, stuk.wacht = f"Afbeelding: {fout}", True
            wacht = WACHT_S[min(stuk.poging, len(WACHT_S) - 1)]
            stuk.poging += 1
            _log.warning("%s (%s); nieuwe poging over %d s", stuk.fout, naam, wacht)
            if not self._later.isActive() or self._later.remainingTime() > wacht * 1000:
                self._later.start(wacht * 1000)
        elif stuk is not None:
            stuk.fout, stuk.poging = "", 0
            afbeelding.ruim_op(self._map, houd=self.namen)
            self._teken()
        self._haal_nu()

    # ── tekenen ─────────────────────────────────────────────────────────
    def _lees(self, stuk: _Stuk) -> QImage | None:
        """Het bestand van deze afbeelding als beeld (één keer ingelezen), of None als dat niet kan."""
        if stuk.beeld is None and not stuk.kapot and self._klaar(stuk.naam):
            try:
                stuk.beeld = lees(afbeelding.pad_van(stuk.naam, self._map))
            except AfbeeldingFout as e:
                stuk.kapot = True               # niet bij elke stap opnieuw proberen
                stuk.fout = f"Afbeelding: {e}"
                _log.warning("%s (%s)", stuk.fout, stuk.naam)
        return stuk.beeld

    def _teken(self) -> None:
        """De afbeeldingen op hun plek en maat in mpv zetten, of weghalen."""
        doel: list[tuple] = []
        if self._actief and self._w > 0:
            for i in self.instellingen:
                beeld = self._lees(self._stukken[i["naam"]])
                if beeld is not None:
                    doel.append((i["naam"], *afbeelding.plek(self._w, self._h, beeld.width(), beeld.height(),
                                                             i["s"], i["x"], i["y"])))
        if tuple(doel) == self._getoond:
            return
        self._getoond = tuple(doel)
        self.rects = {naam: {"x": round(links / self._w, 4), "y": round(boven / self._h, 4),
                             "w": round(tw / self._w, 4), "h": round(th / self._h, 4)}
                      for naam, links, boven, tw, th in doel}
        if not doel:
            self.ctrl.set_afbeelding(None)
            self.veranderd.emit()
            return
        for naam, _, _, tw, th in doel:
            stuk = self._stukken[naam]
            if stuk.geschaald is None or (stuk.geschaald.width(), stuk.geschaald.height()) != (tw, th):
                stuk.geschaald = stuk.beeld.scaled(tw, th, Qt.AspectRatioMode.IgnoreAspectRatio,
                                                   Qt.TransformationMode.SmoothTransformation)
        self.ctrl.set_afbeelding(*self._samen(doel))
        self.veranderd.emit()

    def _samen(self, doel: list[tuple]) -> tuple[QImage, int, int]:
        """Eén beeld voor mpv met zijn plek: de afbeelding zelf, of bij meer dan één het kleinste vak waar ze allemaal
        in passen, met de ruimte ertussen doorzichtig."""
        if len(doel) == 1:
            return self._stukken[doel[0][0]].geschaald, doel[0][1], doel[0][2]
        links, boven = min(d[1] for d in doel), min(d[2] for d in doel)
        rechts, onder = max(d[1] + d[3] for d in doel), max(d[2] + d[4] for d in doel)
        vel = QImage(rechts - links, onder - boven, QImage.Format.Format_ARGB32_Premultiplied)
        vel.fill(Qt.GlobalColor.transparent)
        p = QPainter(vel)
        for naam, x, y, _, _ in doel:
            p.drawImage(x - links, y - boven, self._stukken[naam].geschaald)
        p.end()
        return vel, links, boven

    def teken_in(self, p: QPainter, w: int, h: int) -> None:
        """De afbeeldingen in een miniatuur van w × h tekenen, op de plek waar ze op het scherm staan."""
        p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)
        for naam, r in self.rects.items():
            stuk = self._stukken.get(naam)
            if stuk is not None and stuk.geschaald is not None:
                p.drawImage(QRectF(r["x"] * w, r["y"] * h, r["w"] * w, r["h"] * h), stuk.geschaald)

    # ── status richting paneel ──────────────────────────────────────────
    def _staat(self, stuk: _Stuk) -> dict:
        if stuk.naam in self.rects:
            toestand = "toont"
        elif stuk.fout:
            toestand = "fout"
        elif self._klaar(stuk.naam):
            toestand = "klaar"
        else:
            toestand = "ophalen"
        return {"toestand": toestand, "fout": stuk.fout}

    def status_per_naam(self) -> dict[str, dict]:
        """Per afbeelding `toestand`: ophalen, klaar (op de laptop, nu niet in beeld), toont of fout, met de reden."""
        return {naam: self._staat(stuk) for naam, stuk in self._stukken.items()}

    def status(self) -> dict:
        """De stand van de eerste afbeelding (voor een paneel dat er maar één kent); '' = geen afbeelding."""
        return self._staat(self._stukken[self.namen[0]]) if self.instellingen else {"toestand": "", "fout": ""}
