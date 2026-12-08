"""
CinePlayer — YouTube als achtergrond afspelen en in een lus houden (wens van de eigenaar, 8 december 2026:
"ik wil ook een youtube link kunnen afspelen als achtergrond ... hij moet blijven loopen").

Het paneel kiest een video (`wil`). De speler zoekt hem eerst op in een eigen draad (youtube.py: yt-dlp
ophalen als dat nodig is, daarna titel en lengte). Pas als dat gelukt is meldt hij `veranderd`, en dan
start het kioskvenster hem (`start`). Tot die tijd, en als het niet lukt, spelen de gewone films door.

De lus zelf doet mpv (`loop-file=inf`): aan het eind begint hij zonder onderbreking opnieuw. Maar het adres
dat YouTube uitgeeft verloopt na een uur of zes, en opnieuw laden geeft een paar seconden zwart (yt-dlp
vraagt dan een vers adres). Daarom kijkt de bewaker elke seconde of het nog loopt:

- **het adres is ouder dan 4,5 uur en de video begint net opnieuw**: op dat moment opnieuw laden, vanaf het
  begin. Bij een video van drie uur is dat dus eens per twee rondes, bij een korte video eens per 4,5 uur.
- **het adres is ouder dan 5 uur en een kwartier** (een video die langer duurt dan dat): opnieuw laden en
  verder op de plek waar hij was.
- **gestopt** (mpv herhaalt niet meer: de verbinding was weg of het adres toch verlopen): hetzelfde, of
  vanaf het begin als hij aan het eind stond.
- **staat stil** (een minuut geen beweging): opnieuw laden en verder waar hij was.
- **laden mislukt, of drie keer herladen zonder dat het weer loopt**: opgeven. `veranderd` meldt dat, het
  kioskvenster speelt dan weer de films, en hier wordt met steeds langere tussenpozen (30 seconden tot
  10 minuten) opnieuw gezocht. Lukt dat, dan komt YouTube terug op de plek waar hij was.
- **drie keer achter elkaar opgegeven zonder dat de video een halve minuut heeft gelopen**: dan ligt het aan
  deze laptop (mpv kan geen YouTube afspelen) en stopt het proberen, want elke poging onderbreekt de film.
  Klikt iemand de video op het paneel opnieuw aan (`nog_eens`), dan begint het weer.
"""

from __future__ import annotations

import logging
import threading
import time
from typing import Callable

from PyQt6.QtCore import QObject, QTimer, pyqtSignal

from . import youtube
from .youtube import Info, YoutubeFout, kijk_url

_log = logging.getLogger("cineplayer.youtube")

KIJK_MS = 1000
WACHT_S = (30, 60, 120, 300, 600)       # zo lang wachten tot de volgende poging, steeds langer
LADEN_S = 5.0                           # zo lang mag mpv 'leeg' zijn na een start voordat het als mislukt telt
STIL_S = 60.0                           # zo lang geen beweging = haperen
EINDE_S = 5.0                           # binnen zoveel seconden van het einde telt als afgelopen
MAX_HERLADEN = 3
VERS_S = 4.5 * 3600                     # is het adres ouder, dan bij de volgende ronde een vers adres halen
OUD_S = 5.25 * 3600                     # is het adres zo oud, dan meteen (het verloopt na een uur of zes)
MAX_MISLUKT = 3                         # zo vaak achter elkaar afspelen opgegeven = niet meer vanzelf proberen


class YoutubeSpeler(QObject):
    veranderd = pyqtSignal()                    # gevonden (mag gaan spelen) of afspelen opgegeven (weer de films)
    _uitkomst = pyqtSignal(str, object, str)    # uit de zoekdraad: nummer, Info of None, foutmelding
    _melding = pyqtSignal(str, str)             # uit de zoekdraad: nummer, wat er gebeurt ('ophalen')

    def __init__(self, ctrl, parent: QObject | None = None, *,
                 zoeker: Callable[..., Info] | None = None, klok: Callable[[], float] = time.monotonic,
                 in_draad: bool = True) -> None:
        super().__init__(parent)
        self.ctrl = ctrl
        self._zoeker = zoeker or youtube.zoek_met_ophalen
        self._klok = klok
        self._in_draad = in_draad               # tests zoeken zonder draad, dan is alles meteen klaar
        self.wens: str | None = None            # de video die het paneel wil
        self.fout = ""                          # waarom hij (nog) niet speelt, voor het paneel
        self.hervat: dict[str, float] = {}      # per video: waar hij was (seconden)
        self._gevonden: dict[str, Info] = {}
        self._zoekt: str | None = None
        self._ophalen = False                   # yt-dlp wordt opgehaald (duurt even)
        self._poging = 0
        self._speelt: str | None = None
        self._gestart = 0.0
        self._pos = -1.0
        self._pos_sinds = 0.0
        self._herladen = 0
        self._herlaad_pos = 0.0
        self._mislukt = 0                       # keren achter elkaar dat afspelen is opgegeven
        self._uitkomst.connect(self._op_uitkomst)
        self._melding.connect(self._op_melding)
        self._kijk = QTimer(self)
        self._kijk.setInterval(KIJK_MS)
        self._kijk.timeout.connect(self._tick)
        self._later = QTimer(self)
        self._later.setSingleShot(True)
        self._later.timeout.connect(self._opnieuw)

    # ── wat het paneel wil ──────────────────────────────────────────────
    def wil(self, yt: str | None) -> None:
        """De video die moet spelen (None = geen YouTube). Is hij nog niet gevonden, dan gaat het zoeken lopen."""
        if yt != self.wens:
            self.wens, self.fout, self._poging, self._mislukt = yt, "", 0, 0
            self._later.stop()
        if yt is None:
            self._los()
        elif not self.klaar(yt) and not self._later.isActive() and self._mislukt < MAX_MISLUKT:
            self._zoek_nu()

    def nog_eens(self) -> None:
        """Iemand klikte de video op het paneel opnieuw aan: niet langer wachten, en ook na opgeven weer proberen."""
        self._mislukt, self._poging = 0, 0
        if self.wens and not self.klaar(self.wens):
            self._later.stop()

    def klaar(self, yt: str) -> bool:
        """Is deze video gevonden en dus af te spelen?"""
        return yt in self._gevonden

    @property
    def speelt(self) -> str | None:
        """De video die nu in mpv zit, of None (ook als intussen iets anders is geladen)."""
        if self._speelt and self.ctrl.path == kijk_url(self._speelt):
            return self._speelt
        return None

    # ── zoeken ──────────────────────────────────────────────────────────
    def _zoek_nu(self) -> None:
        if self._zoekt or not self.wens:
            return                              # één tegelijk; na afloop wordt opnieuw gekeken wat er gewild is
        yt = self._zoekt = self.wens
        self._ophalen = False
        if self._in_draad:
            threading.Thread(target=self._werk, args=(yt,), name="youtube-zoeken", daemon=True).start()
        else:
            self._werk(yt)

    def _werk(self, yt: str) -> None:
        """Loopt in een eigen draad: mag lang duren (yt-dlp ophalen, YouTube vragen), raakt geen Qt aan."""
        try:
            info = self._zoeker(yt, meld=lambda wat: self._melding.emit(yt, wat))
        except YoutubeFout as e:
            self._uitkomst.emit(yt, None, str(e) or "onbekende fout")
        except Exception as e:  # noqa: BLE001 — een fout hier mag de speler nooit raken
            _log.exception("YouTube opzoeken: onverwachte fout")
            self._uitkomst.emit(yt, None, f"onverwachte fout: {e}")
        else:
            self._uitkomst.emit(yt, info, "")

    def _op_melding(self, yt: str, wat: str) -> None:
        if yt == self._zoekt and wat == "ophalen":
            self._ophalen = True
            _log.info("yt-dlp wordt opgehaald (eerste keer, of de oude werkt niet meer)")

    def _op_uitkomst(self, yt: str, info: Info | None, fout: str) -> None:
        self._zoekt, self._ophalen = None, False
        if yt != self.wens:                     # intussen is er iets anders gekozen
            if self.wens and not self.klaar(self.wens):
                self._zoek_nu()
            return
        if info is not None:
            self._gevonden[yt] = info
            self.fout, self._poging = "", 0
            _log.info("YouTube %s gevonden: %s (%s)", yt, info.titel,
                      f"{int(info.duur) // 60} min" if info.duur else "lengte onbekend")
            self.veranderd.emit()
        else:
            self._straks(f"YouTube: {fout}")

    def _straks(self, fout: str) -> None:
        """Niet gelukt: onthouden waarom en het later opnieuw proberen, steeds iets later."""
        self.fout = fout
        wacht = WACHT_S[min(self._poging, len(WACHT_S) - 1)]
        self._poging += 1
        _log.warning("%s; nieuwe poging over %d s", fout, wacht)
        self._later.start(wacht * 1000)

    def _opnieuw(self) -> None:
        if self.wens and not self.klaar(self.wens) and self._mislukt < MAX_MISLUKT:
            self._zoek_nu()

    # ── afspelen ────────────────────────────────────────────────────────
    def start(self, yt: str) -> bool:
        """De (gevonden) video laden in mpv, verder waar hij was. False als mpv hem niet aanneemt."""
        self.ctrl.gebruik_ytdlp(youtube.ytdlp_pad(), youtube.FORMAAT)
        pos = self.hervat.get(yt, 0.0)
        if not self._laad(yt, pos):
            self._gevonden.pop(yt, None)
            self._niet_gelukt("YouTube: mpv neemt de video niet aan")
            return False
        self._herladen = 0
        info = self._gevonden.get(yt)
        _log.info("speelt YouTube %s%s%s", yt, f": {info.titel}" if info else "",
                  f" (verder op {int(pos) // 60}:{int(pos) % 60:02d})" if pos > 1 else "")
        return True

    def _laad(self, yt: str, pos: float) -> bool:
        nu = self._klok()
        self._speelt, self._gestart, self._pos, self._pos_sinds, self._herlaad_pos = yt, nu, -1.0, nu, pos
        if not self.ctrl.play(kijk_url(yt), loop=True, start=pos):      # mpv herhaalt zelf, zonder onderbreking
            self._speelt = None
            return False
        self._kijk.start()
        return True

    def _los(self) -> None:
        self._speelt = None
        self._kijk.stop()

    def _tick(self) -> None:
        yt = self.speelt
        if yt is None:                          # er speelt intussen iets anders (film, spotlight) of niets
            self._los()
            return
        nu, pos, dur = self._klok(), self.ctrl.position(), self.ctrl.duur()
        rond = dur > 0 and self._pos > dur - 15 and pos < self._pos - 1     # mpv is zelf opnieuw begonnen
        if pos != self._pos:
            self._pos, self._pos_sinds = pos, nu
            if pos > 1 or rond:
                self.hervat[yt] = pos
            if pos - self._herlaad_pos > 30:
                self._herladen = self._mislukt = 0      # het loopt weer gewoon
        oud = nu - self._gestart                # zo oud is het adres van YouTube
        if self.ctrl.einde():
            if dur > 0 and pos >= dur - EINDE_S:
                _log.info("YouTube %s is afgelopen: opnieuw vanaf het begin", yt)
                self._herlaad(yt, 0.0, telt=False)
            else:
                _log.warning("YouTube %s stopte op %d:%02d: opnieuw ophalen en verder", yt, int(pos) // 60, int(pos) % 60)
                self._herlaad(yt, pos)
        elif self.ctrl.leeg() and nu - self._gestart > LADEN_S:
            reden = getattr(self.ctrl, "ytdl_fout", "")
            self._geef_op(yt, "YouTube: afspelen mislukt" + (f" ({reden})" if reden else ""))
        elif rond and oud > VERS_S:
            _log.info("YouTube %s: nieuwe ronde, eerst een vers adres ophalen", yt)
            self._herlaad(yt, 0.0, telt=False)
        elif oud > OUD_S:
            _log.info("YouTube %s: het adres verloopt bijna, een vers ophalen en verder op %d:%02d",
                      yt, int(pos) // 60, int(pos) % 60)
            self._herlaad(yt, pos, telt=False)
        elif nu - self._pos_sinds > STIL_S and oud > STIL_S:
            _log.warning("YouTube %s staat stil op %d:%02d: opnieuw laden", yt, int(pos) // 60, int(pos) % 60)
            self._herlaad(yt, pos)

    def _herlaad(self, yt: str, pos: float, *, telt: bool = True) -> None:
        if telt:
            self._herladen += 1
            if self._herladen > MAX_HERLADEN:
                self._geef_op(yt, "YouTube: blijft haperen (verbinding?)")
                return
        self.hervat[yt] = pos
        if not self._laad(yt, pos):
            self._geef_op(yt, "YouTube: opnieuw laden mislukt")

    def _geef_op(self, yt: str, fout: str) -> None:
        """Afspelen lukt nu niet: loslaten, later opnieuw zoeken, en het venster de films laten spelen."""
        self._los()
        self._gevonden.pop(yt, None)            # eerst opnieuw opzoeken voordat hij weer mag spelen
        self.ctrl.stop()
        self._niet_gelukt(fout)
        self.veranderd.emit()

    def _niet_gelukt(self, fout: str) -> None:
        """Afspelen is opgegeven: later opnieuw, behalve als het nu al een paar keer achter elkaar misging."""
        self._mislukt += 1
        if self._mislukt < MAX_MISLUKT:
            self._straks(fout)
            return
        self._later.stop()
        self.fout = (f"{fout}. Na {self._mislukt} keer proberen gestopt: "
                     "klik de video op het paneel opnieuw aan om het nog eens te proberen")
        _log.warning(self.fout)

    # ── status en afsluiten ─────────────────────────────────────────────
    def status(self) -> dict:
        """Voor het paneel: `kan` (deze speler kent YouTube), wat er gevraagd is en hoe het ermee staat."""
        yt = self.wens
        speelt = self.speelt
        info = self._gevonden.get(yt) if yt else None
        if not yt:
            toestand = ""
        elif speelt == yt:
            toestand = "speelt"
        elif self._zoekt == yt:
            toestand = "ophalen" if self._ophalen else "zoeken"
        elif self.klaar(yt):
            toestand = "klaar"
        elif self._mislukt >= MAX_MISLUKT:
            toestand = "opgegeven"              # probeert het niet meer vanzelf (zie _niet_gelukt)
        else:
            toestand = "fout" if self.fout else "zoeken"
        return {"kan": True, "wens": yt, "speelt": speelt, "titel": info.titel if info else "",
                "toestand": toestand, "fout": self.fout if yt else ""}

    def sluit(self) -> None:
        self._kijk.stop()
        self._later.stop()
        self._speelt = None
