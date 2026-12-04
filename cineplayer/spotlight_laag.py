"""
CinePlayer — Spotlight afspelen: de regie over mpv en de beeldlaag.

`SpotlightLaag.start(film)` laadt de trailer en speelt daarna in een lus het draaiboek af
(spotlight.draaiboek). Vijfentwintig keer per seconde kijkt de laag waar het draaiboek is:

  - begint er een scène of een nieuw stuk trailer, dan springt mpv daarheen, met het tempo en het
    geluid van die scène (kaarten: vertraagd en stil; trailerstukken: gewoon, met geluid). Dat
    gebeurt terwijl het beeld zwart is, zodat je de sprong niet ziet;
  - is het beeld anders dan het vorige (er beweegt iets, of de aftelklok verspringt), dan tekent
    spotlight_beeld een nieuwe laag en gaat die via de PlayerController naar mpv. Staat alles stil,
    dan gebeurt er niets: dat spaart de laptop.

Het programma van lab-1.nl wordt elke minuut opgehaald (zelfde manier als de tekstlaag) voor de
speeltijden van deze film; een evenement heeft zijn data in film.json. Zolang de spotlight speelt
staat de gewone tekstlaag uit.
"""

from __future__ import annotations

import logging
import time
from datetime import datetime

from PyQt6.QtCore import QObject, QTimer
from PyQt6.QtGui import QColor, QImage

from .spotlight import Film, Scene, Stand, alle_voorstellingen, begin_van, draaiboek, plek, stand_op, totaal
from .spotlight_beeld import Tekenaar
from .tekstlaag import _FeedWorker

_log = logging.getLogger("cineplayer.spotlight")

TICK_MS = 40            # 25 beelden per seconde zolang er iets beweegt
TICK_MAX_MS = 120       # trage laptop: minder beelden per seconde, maar nooit minder dan dit
FEED_MS = 60_000
LAAD_GEDULD_S = 6.0     # zo lang wachten op de lengte van de trailer; daarna zonder


class SpotlightLaag(QObject):
    def __init__(self, ctrl, programma_url: str, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self.ctrl = ctrl
        self.url = programma_url
        self.film: Film | None = None
        self.scenes: list[Scene] = []
        self.dagen: list | None = None
        self._tekenaar: Tekenaar | None = None
        self._w = self._h = 0
        self._klok = time.monotonic         # in tests te vervangen
        self._nu = datetime.now             # idem
        self._t0 = 0.0                      # begin van de lus
        self._gestart = 0.0                 # wanneer de trailer geladen werd
        self._scene_i = -1
        self._clip_nr = -1
        self._sleutel: tuple | None = None
        self._volume = -1.0
        self._worker: _FeedWorker | None = None
        self._timer = QTimer(self)
        self._timer.setInterval(TICK_MS)
        self._timer.timeout.connect(self._tick)
        self._feed_timer = QTimer(self)
        self._feed_timer.setInterval(FEED_MS)
        self._feed_timer.timeout.connect(self._haal_op)

    # ── aansturing ──────────────────────────────────────────────────────
    @property
    def actief(self) -> bool:
        return self.film is not None

    def start(self, film: Film) -> bool:
        """De spotlight van deze film beginnen. False als de trailer niet te laden is."""
        self.stop()
        if film.trailer is None or not self.ctrl.play(str(film.trailer), loop=True):
            return False
        self.film = film
        self.scenes = []
        self._tekenaar = None
        self._scene_i = self._clip_nr = -1
        self._sleutel = None
        self._volume = -1.0
        self._gestart = self._klok()
        self.ctrl.set_volume(0)                 # geen geluid tot het draaiboek begint
        self._zwart()
        self._haal_op()
        self._feed_timer.start()
        self._timer.setInterval(TICK_MS)
        self._timer.start()
        _log.info("spotlight: %s", film.titel)
        return True

    def stop(self) -> None:
        """Terug naar gewoon afspelen: laag weg, tempo en geluid weer normaal."""
        if self.film is None:
            return
        self._timer.stop()
        self._feed_timer.stop()
        self.film = None
        self.scenes = []
        self._tekenaar = None
        self.ctrl.set_overlay(None)
        self.ctrl.set_speed(1.0)
        self.ctrl.set_volume(100)
        _log.info("spotlight gestopt")

    def sluit(self) -> None:
        self.stop()
        if self._worker is not None and self._worker.isRunning():
            self._worker.wait(2000)

    def set_maat(self, w: int, h: int) -> None:
        """De maat van het videovenster in pixels (verandert die, dan wordt alles opnieuw getekend)."""
        if w and (int(w), int(h)) != (self._w, self._h):
            self._w, self._h = int(w), int(h)
            self._tekenaar = None
            self._sleutel = None
            if self.actief and not self.scenes:
                self._zwart()

    def stap(self, delta: int) -> bool:
        """Volgende of vorige scène (de knoppen Volgende en Vorige op het paneel)."""
        if not self.scenes:
            return False
        i, _ = plek(self.scenes, self._klok() - self._t0)
        self._t0 = self._klok() - begin_van(self.scenes, i + int(delta))
        self._scene_i = -1
        return True

    # ── programma ───────────────────────────────────────────────────────
    def _haal_op(self) -> None:
        if not self.url or (self._worker is not None and self._worker.isRunning()):
            return
        self._worker = _FeedWorker(self.url, self)
        self._worker.klaar.connect(self._op_feed)
        self._worker.start()

    def _op_feed(self, dagen: list) -> None:
        if dagen or self.dagen is None:
            self.dagen = list(dagen)

    def stand(self) -> Stand:
        if self.film is None:
            return Stand()
        nu = self._nu()
        return stand_op(alle_voorstellingen(self.film, self.dagen, nu.date()), nu)

    # ── de lus ──────────────────────────────────────────────────────────
    def _zwart(self) -> None:
        if self._w > 0:
            img = QImage(self._w, self._h, QImage.Format.Format_ARGB32_Premultiplied)
            img.fill(QColor(0, 0, 0))
            self.ctrl.set_overlay(img)

    def _begin(self) -> bool:
        """Het draaiboek maken zodra de lengte van de trailer bekend is, en alle plaatjes klaarzetten."""
        duur = self.ctrl.duur()
        if duur <= 0 and self._klok() - self._gestart < LAAD_GEDULD_S:
            return False
        if self._w <= 0 or self.film is None:
            return False
        self.scenes = draaiboek(self.film, duur)
        self._tekenaar = Tekenaar(self.film, self._w, self._h)
        t = time.perf_counter()
        self._tekenaar.warm(self.scenes, self.stand())
        _log.info("spotlight: %d scènes, %.0f s per ronde, trailer %.0f s, voorbereid in %.1f s",
                  len(self.scenes), totaal(self.scenes), duur, time.perf_counter() - t)
        self._t0 = self._klok()
        self._scene_i = self._clip_nr = -1
        return True

    def _tick(self) -> None:
        if self.film is None:
            return
        if not self.scenes and not self._begin():
            return
        if self._tekenaar is None:                      # andere beeldmaat: plaatjes opnieuw maken
            if self._w <= 0:
                return
            self._tekenaar = Tekenaar(self.film, self._w, self._h)
            self._tekenaar.warm(self.scenes, self.stand())
        i, t = plek(self.scenes, self._klok() - self._t0)
        scene = self.scenes[i]
        if i != self._scene_i:
            self._scene_i, self._clip_nr = i, -1
            self.ctrl.set_speed(scene.tempo)
        nr, clip, _ = scene.clip_op(t)
        if nr != self._clip_nr and clip >= 0:           # een nieuw stuk trailer onder deze scène
            self._clip_nr = nr
            self.ctrl.seek_naar(scene.clips[clip][0])
        # geluid: zacht erin na het zwart, zacht eruit ervoor (alleen bij de trailerstukken)
        volume = 0.0
        if scene.geluid:
            volume = 100.0 * max(0.0, min(1.0, (t - 0.15) / 0.5, (scene.duur - t - 0.05) / 0.35))
        if abs(volume - self._volume) >= 3 or (volume in (0.0, 100.0) and volume != self._volume):
            self._volume = volume
            self.ctrl.set_volume(volume)
        stand = self.stand()
        sleutel = self._tekenaar.sleutel(i, scene, t, stand)
        if sleutel == self._sleutel:
            return
        self._sleutel = sleutel
        t_teken = time.perf_counter()
        self.ctrl.set_overlay(self._tekenaar.beeld(scene, t, stand))
        ms = (time.perf_counter() - t_teken) * 1000
        # een trage laptop krijgt minder beelden per seconde in plaats van een haperende film
        doel = TICK_MS if ms < TICK_MS * 0.6 else min(TICK_MAX_MS, int(ms * 1.7))
        if abs(doel - self._timer.interval()) >= 10:
            self._timer.setInterval(doel)

    # ── status richting paneel ──────────────────────────────────────────
    def status(self) -> dict:
        if self.film is None:
            return {"actief": None, "titel": "", "scene": "", "positie": 0, "duur": 0}
        i, t = plek(self.scenes, self._klok() - self._t0) if self.scenes else (-1, 0.0)
        return {"actief": self.film.naam, "titel": self.film.titel,
                "scene": self.scenes[i].soort if i >= 0 else "laden",
                "positie": round(begin_van(self.scenes, i) + t, 1) if i >= 0 else 0,
                "duur": round(totaal(self.scenes), 1) if self.scenes else 0,
                "voorstelling": self.stand().regel}
