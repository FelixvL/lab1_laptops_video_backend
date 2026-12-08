"""
CinePlayer — de afbeelding over de film bijhouden (zie afbeelding.py voor waar hij vandaan komt).

Een eigen laag in mpv, **los van de tekstlaag**: de afbeelding staat er zolang het paneel hem aan heeft
staan en er een film speelt, ook als de tekst uit staat of bij 'af en toe' even weg is. De tekst komt
eroverheen (de afbeelding heeft in mpv het lagere nummer). Een PNG met doorzichtige delen blijft daar
doorzichtig: de film is er gewoon doorheen te zien.

- `configure({naam, s, x, y})`: wat het paneel wil. Staat het bestand nog niet op de laptop, dan wordt het
  in een eigen draad opgehaald; lukt dat niet, dan na 10 seconden (oplopend tot 5 minuten) opnieuw.
- `set_actief(actief, w, h)`: er speelt een film (en geen spotlight) en zo groot is het videovenster.
  Uitzetten gebeurt pas een tel later: wordt de laag meteen weer aangezet (een andere film), dan blijft de
  afbeelding gewoon staan en knippert hij niet.
- `veranderd`: de afbeelding is erbij gekomen, weg, of verplaatst. De tekstlaag maakt dan een nieuwe
  miniatuur voor het paneel (`teken_in`), met het vak van de afbeelding (`rect`).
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
from .config import afbeelding_van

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
        self.instellingen: dict = afbeelding_van(None)
        self.fout = ""                          # waarom hij (nog) niet te zien is, voor het paneel
        self.rect: dict[str, float] | None = None   # waar hij staat, als fractie van het beeld (None = niet in beeld)
        self._actief = False
        self._w = self._h = 0
        self._beeld: QImage | None = None       # het ingelezen bestand
        self._beeld_naam = ""
        self._kapot = ""                        # de naam van een bestand dat niet te lezen bleek
        self._geschaald: QImage | None = None   # op maat voor het scherm
        self._geschaald_voor: tuple = ()
        self._getoond: tuple = ()               # wat er nu in mpv staat (naam, links, boven, breedte, hoogte)
        self._haalt: str | None = None
        self._poging = 0
        self._uitkomst.connect(self._op_uitkomst)
        self._later = QTimer(self)
        self._later.setSingleShot(True)
        self._later.timeout.connect(self._haal_nu)
        self._uit = QTimer(self)                # uitzetten, een tel later (zie set_actief)
        self._uit.setSingleShot(True)
        self._uit.setInterval(0)
        self._uit.timeout.connect(self._teken)

    # ── aansturing ──────────────────────────────────────────────────────
    @property
    def naam(self) -> str:
        return str(self.instellingen.get("naam") or "")

    @property
    def zichtbaar(self) -> bool:
        return bool(self._getoond)

    def configure(self, instellingen: dict | None) -> None:
        instellingen = afbeelding_van(instellingen)
        if instellingen == self.instellingen:
            return
        andere = instellingen["naam"] != self.naam
        self.instellingen = instellingen
        if andere:
            self.fout, self._poging = "", 0
            self._later.stop()
            _log.info("afbeelding: %s", self.naam or "geen")
        if self.naam and not self._klaar():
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
    def _klaar(self) -> bool:
        """Staat het bestand van de gevraagde afbeelding op de laptop?"""
        try:
            return bool(self.naam) and afbeelding.pad_van(self.naam, self._map).is_file()
        except ValueError:
            return False

    def _haal_nu(self) -> None:
        if self._haalt or not self.naam or self._klaar():
            return                              # één tegelijk; na afloop wordt opnieuw gekeken wat er gewild is
        naam = self._haalt = self.naam
        adres, sleutel = self._bron()
        doel = afbeelding.pad_van(naam, self._map)
        if self._in_draad:
            threading.Thread(target=self._werk, args=(naam, adres, sleutel, doel),
                             name="afbeelding-ophalen", daemon=True).start()
        else:
            self._werk(naam, adres, sleutel, doel)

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
        if naam != self.naam:                   # intussen is er een andere gekozen (of geen)
            if self.naam and not self._klaar():
                self._haal_nu()
            return
        if fout:
            self.fout = f"Afbeelding: {fout}"
            wacht = WACHT_S[min(self._poging, len(WACHT_S) - 1)]
            self._poging += 1
            _log.warning("%s; nieuwe poging over %d s", self.fout, wacht)
            self._later.start(wacht * 1000)
            return
        self.fout, self._poging = "", 0
        afbeelding.ruim_op(self._map, houd=naam)
        self._teken()

    # ── tekenen ─────────────────────────────────────────────────────────
    def _lees(self) -> QImage | None:
        """Het bestand van de gevraagde afbeelding als beeld (één keer ingelezen), of None als dat niet kan."""
        if self._beeld is not None and self._beeld_naam == self.naam:
            return self._beeld
        self._beeld, self._beeld_naam, self._geschaald, self._geschaald_voor = None, "", None, ()
        if self._kapot == self.naam or not self._klaar():
            return None
        try:
            self._beeld = lees(afbeelding.pad_van(self.naam, self._map))
        except AfbeeldingFout as e:
            self._kapot = self.naam             # niet bij elke stap opnieuw proberen; een andere afbeelding kan wel
            self.fout = f"Afbeelding: {e}"
            _log.warning(self.fout)
            return None
        self._beeld_naam = self.naam
        return self._beeld

    def _teken(self) -> None:
        """De afbeelding op de goede plek en maat in mpv zetten, of weghalen."""
        beeld = self._lees() if (self._actief and self.naam and self._w > 0) else None
        if beeld is None:
            if self._getoond:
                self.ctrl.set_afbeelding(None)
                self._getoond, self.rect = (), None
                self.veranderd.emit()
            return
        i = self.instellingen
        links, boven, tw, th = afbeelding.plek(self._w, self._h, beeld.width(), beeld.height(), i["s"], i["x"], i["y"])
        doel = (self.naam, links, boven, tw, th)
        if doel == self._getoond:
            return
        if self._geschaald is None or self._geschaald_voor != (self.naam, tw, th):
            self._geschaald = beeld.scaled(tw, th, Qt.AspectRatioMode.IgnoreAspectRatio,
                                           Qt.TransformationMode.SmoothTransformation)
            self._geschaald_voor = (self.naam, tw, th)
        self.ctrl.set_afbeelding(self._geschaald, links, boven)
        self._getoond = doel
        self.rect = {"x": round(links / self._w, 4), "y": round(boven / self._h, 4),
                     "w": round(tw / self._w, 4), "h": round(th / self._h, 4)}
        self.veranderd.emit()

    def teken_in(self, p: QPainter, w: int, h: int) -> None:
        """De afbeelding in een miniatuur van w × h tekenen, op de plek waar hij op het scherm staat."""
        if self.rect is None or self._geschaald is None:
            return
        r = self.rect
        p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)
        p.drawImage(QRectF(r["x"] * w, r["y"] * h, r["w"] * w, r["h"] * h), self._geschaald)

    # ── status richting paneel ──────────────────────────────────────────
    def status(self) -> dict:
        """`toestand`: '' (geen afbeelding), ophalen, klaar (op de laptop, nu niet in beeld), toont of fout."""
        if not self.naam:
            toestand = ""
        elif self._getoond and self._getoond[0] == self.naam:
            toestand = "toont"
        elif self.fout:
            toestand = "fout"
        elif self._klaar():
            toestand = "klaar"
        else:
            toestand = "ophalen"
        return {"toestand": toestand, "fout": self.fout if self.naam else ""}
