"""
CinePlayer — het kioskvenster.

Eén fullscreen venster zonder rand met twee bladen:
  0  rustscherm (zwart, één regel tekst)       — geen video gekozen / video niet gevonden
  1  video (mpv in een native child-venster)   — de videomap die doorspeelt (vanaf de gekozen
                                                 film, bij het opstarten een willekeurige) of een
                                                 speellijst, met optioneel de tekstlaag; of een
                                                 spotlight (één film uitgelicht, zie spotlight.py);
                                                 of een YouTube-video als achtergrond, in een lus
                                                 (youtube_speler.py), ook met de tekstlaag

Het venster past opdrachten van het paneel toe (`apply_command`), houdt de
videomap en de speellijsten bij en levert elke halve seconde een statusmomentopname
aan de poller.

Lokale bediening is er bewust bijna niet. Zodra de muis beweegt verschijnt
rechtsboven drie seconden een kruisje (mpv tekent in een native venster, daarom is
het kruisje een zwevend randloos venstertje; muisbeweging wordt gepeild via de
cursorpositie). Het kruisje sluit de speler niet helemaal af: het fullscreen
venster verdwijnt, het afspelen stopt en er blijft een klein instellingenvenster
over (settings_window.py) waarin je de videomap en de paneelgegevens kunt
wijzigen, speellijsten kunt importeren en de speler weer fullscreen kunt starten.
Ctrl+Q, of het instellingenvenster sluiten, sluit het programma echt af.
"""

from __future__ import annotations

import logging
import random
import re
import socket
from pathlib import Path

from PyQt6.QtCore import QPoint, QRect, QTimer, Qt, pyqtSignal
from PyQt6.QtGui import QAction, QColor, QCursor, QGuiApplication, QKeySequence, QPainter, QPen
from PyQt6.QtWidgets import QApplication, QLabel, QMainWindow, QSizePolicy, QStackedWidget, QVBoxLayout, QWidget

from . import __version__
from .afbeelding_laag import Afbeeldinglaag
from .config import Config, State, afbeeldingen_van, clean_player_id, parse_overlay, update_settings
from .controller import PlayerController
from .library import resolve_video, scan_videos
from .playlists import Playlist, basename_index, delete_playlist, import_playlist, load_playlists
from .remote import Poller
from .scherm import kies_scherm
from .spotlight import Film, vind_films
from .spotlight_laag import SpotlightLaag
from .tekstlaag import Tekstlaag
from .youtube_speler import YoutubeSpeler

_log = logging.getLogger("cineplayer.window")

PAGE_IDLE, PAGE_VIDEO = 0, 1
STATUS_MS = 500
SAVE_POS_MS = 15_000        # voortgang per film naar state.json (hoeft niet nauwkeurig)
MOUSE_POLL_MS = 100         # cursorpositie peilen
CLOSE_HIDE_MS = 3000        # kruisje verdwijnt na zoveel ms zonder muisbeweging
CLOSE_SIZE = 48
CLOSE_MARGIN = 16
LIST_PREFIX = "speellijst:"  # merkteken in _current_video_abs als er een speellijst speelt
MAP_PREFIX = "map:"          # merkteken als de videomap doorspeelt (gevolgd door de startfilm)
SPOT_PREFIX = "spotlight:"   # merkteken als er een spotlight speelt (gevolgd door de naam)
YT_PREFIX = "youtube:"       # merkteken als er een YouTube-video speelt (gevolgd door het nummer)


class CloseButton(QWidget):
    """Rond kruisje rechtsboven, als zelfstandig randloos tool-venster boven de video."""

    clicked = pyqtSignal()

    def __init__(self, owner: QWidget) -> None:
        super().__init__(None, Qt.WindowType.Tool | Qt.WindowType.FramelessWindowHint
                         | Qt.WindowType.WindowStaysOnTopHint)
        self._owner = owner
        self._hover = False
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating, True)
        self.setFixedSize(CLOSE_SIZE, CLOSE_SIZE)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setToolTip("Speler sluiten (instellingen blijven open)")
        self.setMouseTracking(True)
        self.hide()

    def place(self) -> None:
        geo = QRect(self._owner.mapToGlobal(QPoint(0, 0)), self._owner.size())
        self.move(geo.right() - CLOSE_SIZE - CLOSE_MARGIN + 1, geo.top() + CLOSE_MARGIN)

    def enterEvent(self, e) -> None:  # noqa: N802
        self._hover = True
        self.update()

    def leaveEvent(self, e) -> None:  # noqa: N802
        self._hover = False
        self.update()

    def mousePressEvent(self, e) -> None:  # noqa: N802
        if e.button() == Qt.MouseButton.LeftButton:
            self.clicked.emit()

    def paintEvent(self, _e) -> None:  # noqa: N802
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setPen(QPen(QColor(255, 255, 255, 120 if self._hover else 70), 1.5))
        p.setBrush(QColor(229, 83, 75, 230) if self._hover else QColor(0, 0, 0, 165))
        p.drawEllipse(self.rect().adjusted(2, 2, -2, -2))
        p.setPen(QPen(QColor(255, 255, 255), 2.5, cap=Qt.PenCapStyle.RoundCap))
        c = self.rect().center()
        r = CLOSE_SIZE // 5
        p.drawLine(c.x() - r, c.y() - r, c.x() + r, c.y() + r)
        p.drawLine(c.x() - r, c.y() + r, c.x() + r, c.y() - r)
        p.end()


class VideoWidget(QWidget):
    """Native venster waar mpv in tekent."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setAttribute(Qt.WidgetAttribute.WA_NativeWindow, True)
        self.setAttribute(Qt.WidgetAttribute.WA_DontCreateNativeAncestors, False)
        self.setStyleSheet("background:#000;")
        self.setAutoFillBackground(True)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)


class KioskWindow(QMainWindow):
    def __init__(self, cfg: Config, *, kiosk: bool = True) -> None:
        super().__init__()
        self.cfg = cfg
        self.kiosk = kiosk
        self.state = State.load()
        self.videos: list[str] = []
        self.playlists: list[Playlist] = load_playlists()
        self.playlist_info: list[dict] = []     # per speellijst {name, count, missing}, voor paneel en venster
        self.spot_films: list[Film] = vind_films()      # de spotlights op deze laptop (map spotlight/)
        self._spot_fout = ""                    # gevraagde spotlight staat niet op deze laptop
        self._list_files: list[Path] = []       # de films die mpv nu achter elkaar speelt (speellijst of de map)
        self._list_index = -1
        self._map_rel: list[str] = []           # als de map doorspeelt: dezelfde films als relatief pad (anders leeg)
        self._scherm_gelogd = ""
        self._online = False
        self._last_error = ""
        self._current_video_abs = ""            # pad van de film die speelt, of LIST_PREFIX + naam
        self._pos = 0.0
        self._dur = 0.0
        self._paused = False
        self._ready = False             # na _after_show: dan mag rescan() zelf de video (her)starten
        self._settings_open = False     # speler gesloten met het kruisje: instellingenvenster open
        self._quitting = False
        self.settings_win = None
        self._hostname = socket.gethostname()

        self.setWindowTitle("LAB-1 Lobby")
        self.setStyleSheet("QMainWindow, QWidget { background:#000; color:#9aa0a8; }")
        if kiosk:
            self.setWindowFlags(Qt.WindowType.FramelessWindowHint | Qt.WindowType.WindowStaysOnTopHint)
        else:
            self.resize(1280, 720)

        self._build_ui()

        # Sluitkruisje: zichtbaar zolang de muis beweegt, daarna weg (en de aanwijzer ook).
        self.close_btn = CloseButton(self)
        self.close_btn.clicked.connect(self.open_settings)
        self._cursor_hidden = False
        self._last_mouse = QCursor.pos()
        self._close_timer = QTimer(self)
        self._close_timer.setSingleShot(True)
        self._close_timer.setInterval(CLOSE_HIDE_MS)
        self._close_timer.timeout.connect(self._hide_close)
        self._mouse_timer = QTimer(self)
        self._mouse_timer.setInterval(MOUSE_POLL_MS)
        self._mouse_timer.timeout.connect(self._poll_mouse)

        self.ctrl = PlayerController(self)
        self.ctrl.position_changed.connect(self._on_position)
        self.ctrl.error.connect(self._on_player_error)
        # Tekstlaag: het filmprogramma over de video (aan/uit vanaf het paneel)
        self.tekstlaag = Tekstlaag(self.ctrl, cfg.programma_url, cfg.overlay_uitlijning, self)
        # Afbeelding over de video (vanaf het paneel): een eigen laag onder de tekst, los van de stand van de tekst.
        # Hij haalt het bestand zelf op bij het paneel, met het adres en de sleutel van dit moment.
        self.afbeelding = Afbeeldinglaag(self.ctrl, lambda: (self.cfg.server_url, self.cfg.api_key), self)
        self.tekstlaag.afbeelding = self.afbeelding
        self.afbeelding.veranderd.connect(self.tekstlaag.afbeelding_veranderd)
        # Spotlight: één film uitgelicht met trailer, poster, cast en speeltijden (vanaf het paneel)
        self.spotlight = SpotlightLaag(self.ctrl, cfg.programma_url, self)
        # YouTube als achtergrond (vanaf het paneel): zoekt de video op, speelt hem in een lus en bewaakt dat
        self.youtube = YoutubeSpeler(self.ctrl, self)
        self.youtube.veranderd.connect(self._on_youtube)

        quit_action = QAction("Afsluiten", self)
        quit_action.setShortcut(QKeySequence("Ctrl+Q"))
        quit_action.setShortcutContext(Qt.ShortcutContext.ApplicationShortcut)
        quit_action.triggered.connect(self.quit_app)
        self.addAction(quit_action)

        self.poller: Poller | None = None
        self._start_poller()

        self._status_timer = QTimer(self)
        self._status_timer.setInterval(STATUS_MS)
        self._status_timer.timeout.connect(self._push_status)
        self._rescan_timer = QTimer(self)
        self._rescan_timer.setInterval(int(cfg.rescan_seconds * 1000))
        self._rescan_timer.timeout.connect(self.rescan)
        self._save_timer = QTimer(self)
        self._save_timer.setInterval(SAVE_POS_MS)
        self._save_timer.timeout.connect(self._save_positions)

    # ── opbouw ──────────────────────────────────────────────────────────
    def _build_ui(self) -> None:
        self.stack = QStackedWidget()
        self.setCentralWidget(self.stack)

        idle = QWidget()
        lay = QVBoxLayout(idle)
        lay.setContentsMargins(40, 40, 40, 40)
        self.lbl_idle = QLabel("")
        self.lbl_idle.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lbl_idle.setWordWrap(True)
        self.lbl_idle.setStyleSheet("color:#6b7280; font-size:18px; font-family:'Segoe UI', sans-serif;")
        lay.addWidget(self.lbl_idle)
        self.stack.addWidget(idle)

        self.video = VideoWidget()
        self.stack.addWidget(self.video)
        self.stack.setCurrentIndex(PAGE_IDLE)

    def _start_poller(self) -> None:
        """(Opnieuw) verbinden met het paneel volgens de huidige instellingen."""
        if self.poller is not None:
            self.poller.stop()
            self.poller.deleteLater()
            self.poller = None
        self._online = False
        cfg = self.cfg
        if not cfg.remote_enabled:
            _log.warning("Geen server_url/api_key in settings.json: speler draait zonder paneel")
            return
        self.poller = Poller(cfg.server_url, cfg.api_key, cfg.poll_seconds, cfg.request_timeout, self)
        self.poller.command_received.connect(self.apply_command)
        self.poller.online_changed.connect(self._on_online)
        self.poller.failed.connect(self._on_remote_failed)
        if self._ready:
            self._push_status()
            self.poller.start()

    # ── levensloop ──────────────────────────────────────────────────────
    def start(self) -> None:
        self._show_player()
        QTimer.singleShot(0, self._after_show)

    def _show_player(self) -> None:
        """De speler tonen op het gekozen scherm (instelling 'scherm', zie scherm.py)."""
        doel, uitleg = kies_scherm(self.cfg.scherm)
        if doel is not None:
            if self.windowState() & Qt.WindowState.WindowFullScreen:
                self.setWindowState(Qt.WindowState.WindowNoState)   # anders blijft hij op het oude scherm
            if hasattr(self, "setScreen"):
                self.setScreen(doel)
            geo = doel.geometry()
            if self.kiosk:
                self.setGeometry(geo)
            else:
                self.move(geo.topLeft() + QPoint(60, 60))
            if uitleg != self._scherm_gelogd:
                _log.info("scherm: %s", uitleg)
                self._scherm_gelogd = uitleg
        if self.kiosk:
            self.showFullScreen()
        else:
            self.show()

    def _after_show(self) -> None:
        self.ctrl.attach(int(self.video.winId()))
        self._last_mouse = QCursor.pos()
        self._mouse_timer.start()
        self._hide_close()
        self.rescan()
        self._refresh_playlists()
        self.tekstlaag.configure(self.state.overlay)
        self.afbeelding.configure(afbeeldingen_van(self.state.overlay))
        # Bij het opstarten een willekeurige film (wens van de eigenaar); daarna loopt de map door.
        # De eerste poll van het paneel verandert dit alleen als daar intussen iets anders is gekozen.
        self._ready = True
        self._apply_state(restart=True, willekeurig=True)
        self._status_timer.start()
        self._rescan_timer.start()
        self._save_timer.start()
        if self.poller is not None:
            self._push_status()
            self.poller.start()

    def closeEvent(self, event) -> None:  # noqa: N802
        """Alt+F4 op het spelervenster doet hetzelfde als het kruisje; echt afsluiten gaat via quit_app()."""
        if self._quitting:
            super().closeEvent(event)
            return
        event.ignore()
        self.open_settings()

    def quit_app(self) -> None:
        """Het programma echt afsluiten (Ctrl+Q, of het instellingenvenster sluiten)."""
        if self._quitting:
            return
        self._quitting = True
        self._status_timer.stop()
        self._rescan_timer.stop()
        self._save_timer.stop()
        self._close_timer.stop()
        self._mouse_timer.stop()
        self._set_cursor_hidden(False)
        self.close_btn.hide()
        self._save_positions()
        if self.poller is not None:
            self.poller.stop()
        self.spotlight.sluit()
        self.youtube.sluit()
        self.afbeelding.sluit()
        self.tekstlaag.stop()
        self.ctrl.terminate()
        self.state.save()
        self.close_btn.close()
        self.close_btn.deleteLater()
        if self.settings_win is not None:
            self.settings_win.close()
        _log.info("afgesloten")
        self.close()
        QApplication.instance().quit()

    # ── instellingenvenster (na het kruisje) ────────────────────────────
    def open_settings(self) -> None:
        """Speler sluiten: afspelen stoppen, fullscreen venster weg, klein instellingenvenster tonen."""
        if self._settings_open or self._quitting:
            return
        from .settings_window import SettingsWindow
        self._settings_open = True
        self._save_positions()
        self.tekstlaag.set_actief(False)
        self.afbeelding.set_actief(False)
        self.spotlight.stop()
        self.ctrl.stop()
        self._current_video_abs = ""
        self._close_timer.stop()
        self._mouse_timer.stop()
        self.close_btn.hide()
        self._set_cursor_hidden(False)
        if self.settings_win is None:
            self.settings_win = SettingsWindow(self)
        self.settings_win.refresh()
        # het instellingenvenster op hetzelfde scherm als de speler, in het midden
        g = self.screen().availableGeometry()
        self.settings_win.move(g.center() - self.settings_win.rect().center())
        self.settings_win.show()
        self.settings_win.raise_()
        self.settings_win.activateWindow()
        self.hide()
        _log.info("speler gesloten, instellingenvenster open")

    def resume_player(self) -> None:
        """Vanuit het instellingenvenster: de speler weer (fullscreen) starten waar hij was."""
        if not self._settings_open or self._quitting:
            return
        self._settings_open = False
        self._show_player()
        self.raise_()
        self.activateWindow()
        if self.settings_win is not None:
            self.settings_win.hide()
        self._last_mouse = QCursor.pos()
        self._mouse_timer.start()
        self._hide_close()
        self._ready = False              # rescan() mag nu niet zelf starten; dat doen we hieronder één keer
        self.videos = []                 # dwing een verse blik op de videomap af
        self.rescan()
        self._refresh_playlists()
        self._ready = True
        _log.info("speler weer gestart")
        # verder met wat gekozen was; is er niets gekozen, dan een willekeurige film
        self._apply_state(restart=True, willekeurig=not (self.state.video or self.state.playlist))

    def set_scherm(self, voorkeur: str) -> None:
        """Op welk scherm de speler komt (instellingenvenster): '' = automatisch, of '1', '2', …"""
        self.cfg.scherm = (voorkeur or "").strip()
        update_settings(self.cfg.settings_path, scherm=self.cfg.scherm)
        _log.info("scherm gewijzigd: %s", self.cfg.scherm or "automatisch")

    def set_videos_dir(self, path: str | Path) -> None:
        """Andere videomap kiezen (instellingenvenster): bewaren in settings.json en opnieuw inlezen."""
        path = Path(path)
        self.cfg.videos_dir = path
        update_settings(self.cfg.settings_path, videos_dir=str(path))
        _log.info("videomap gewijzigd: %s", path)
        self.videos = []
        self.rescan()
        self._refresh_playlists()

    def set_panel(self, name: str, server_url: str, api_key: str) -> None:
        """Naam op het paneel, adres van api.php en API-sleutel wijzigen en opnieuw verbinden."""
        self.cfg.player_id = clean_player_id(name.strip() or self._hostname)
        self.cfg.server_url = server_url.strip()
        self.cfg.api_key = api_key.strip()
        update_settings(self.cfg.settings_path, player_id=self.cfg.player_id,
                        server_url=self.cfg.server_url, api_key=self.cfg.api_key)
        # Voor het paneel is dit (mogelijk) een nieuwe laptop: de eerste opdracht niet als klik behandelen
        self.state.seq = self.state.seek_n = self.state.skip_n = -1
        _log.info("paneel gewijzigd: naam %s, adres %s", self.cfg.player_id, self.cfg.server_url or "(geen)")
        self._start_poller()

    def import_playlists(self, files: list[tuple[str, str | None]]) -> list[str]:
        """Speellijstbestanden importeren: [(pad, naam of None)]. Geeft per bestand een regel terug."""
        out: list[str] = []
        index = basename_index(self.cfg.videos_dir)
        for src, name in files:
            try:
                pl = import_playlist(Path(src), name=name)
            except (OSError, ValueError) as e:
                out.append(f"{Path(src).name}: mislukt ({e})")
                _log.warning("import %s mislukt: %s", src, e)
                continue
            s = pl.summary(self.cfg.videos_dir, index)
            out.append(f"{pl.name}: {s['count']} films" + (f", {s['missing']} niet gevonden" if s["missing"] else ""))
        self._refresh_playlists()
        return out

    def remove_playlist(self, name: str) -> None:
        if delete_playlist(name):
            _log.info("speellijst verwijderd: %s", name)
        self.state.playlist_pos.pop(name, None)
        self._refresh_playlists()

    def _refresh_playlists(self) -> None:
        """Speellijsten opnieuw van schijf lezen en per lijst tellen hoeveel films vindbaar zijn."""
        self.playlists = load_playlists()
        index = basename_index(self.cfg.videos_dir) if self.playlists else {}
        self.playlist_info = [pl.summary(self.cfg.videos_dir, index) for pl in self.playlists]

    def _playlist(self, name: str | None) -> Playlist | None:
        return next((pl for pl in self.playlists if pl.name == name), None)

    def resizeEvent(self, event) -> None:  # noqa: N802
        super().resizeEvent(event)
        if self.stack.currentIndex() == PAGE_VIDEO:
            QTimer.singleShot(0, self._tekstlaag_maat)

    def _tekstlaag_maat(self) -> None:
        """Tekstlaag even groot als het videovenster, in fysieke pixels (mpv tekent in schermpixels)."""
        dpr = self.video.devicePixelRatioF()
        actief = self.stack.currentIndex() == PAGE_VIDEO and bool(self._current_video_abs)
        w, h = round(self.video.width() * dpr), round(self.video.height() * dpr)
        spot = self._current_video_abs.startswith(SPOT_PREFIX)
        self.tekstlaag.set_actief(actief and not spot, w, h)       # de spotlight tekent zijn eigen laag
        self.afbeelding.set_actief(actief and not spot, w, h)
        if spot:
            self.spotlight.set_maat(w, h)

    # ── sluitkruisje / muis ─────────────────────────────────────────────
    def _poll_mouse(self) -> None:
        pos = QCursor.pos()
        if pos == self._last_mouse:
            return
        self._last_mouse = pos
        self._show_close()

    def _show_close(self) -> None:
        self._set_cursor_hidden(False)
        self.close_btn.place()
        if not self.close_btn.isVisible():
            self.close_btn.show()
        self.close_btn.raise_()
        self._close_timer.start()

    def _hide_close(self) -> None:
        self.close_btn.hide()
        if self.kiosk and not self._settings_open:
            self._set_cursor_hidden(True)

    def _set_cursor_hidden(self, hidden: bool) -> None:
        if hidden == self._cursor_hidden:
            return
        self._cursor_hidden = hidden
        if hidden:
            QGuiApplication.setOverrideCursor(Qt.CursorShape.BlankCursor)
        else:
            while QGuiApplication.overrideCursor() is not None:
                QGuiApplication.restoreOverrideCursor()

    # ── videomap ────────────────────────────────────────────────────────
    def rescan(self) -> None:
        self.spot_films = vind_films()
        videos = scan_videos(self.cfg.videos_dir)
        if videos != self.videos:
            self.videos = videos
            _log.info("videomap: %d video's", len(videos))
            if self.playlists:
                self._refresh_playlists()
            if self._ready and not self._current_video_abs:
                if self.state.video or self.state.playlist:
                    self._apply_state(restart=True)     # de gekozen video is er nu misschien wel
                elif videos:
                    self._apply_state(restart=True, willekeurig=True)   # er was nog niets te spelen, nu wel

    # ── opdrachten ──────────────────────────────────────────────────────
    @staticmethod
    def _counter(cmd: dict, key: str) -> tuple[int, float]:
        """Teller-opdracht {n, delta} uit de opdracht lezen (seek, skip)."""
        d = cmd.get(key) if isinstance(cmd.get(key), dict) else {}
        try:
            return int(d.get("n", 0)), float(d.get("delta", 0))
        except (TypeError, ValueError):
            return 0, 0.0

    @staticmethod
    def _seek_naar(cmd: dict) -> float | None:
        """Vast moment (seconden vanaf het begin van de film) uit een spring-opdracht, of None bij een gewone sprong."""
        d = cmd.get("seek")
        if not isinstance(d, dict):
            return None
        try:
            v = d.get("naar")
            return None if v is None else max(0.0, float(v))
        except (TypeError, ValueError):
            return None

    def apply_command(self, cmd: dict) -> None:
        """Opdracht van het paneel toepassen. `seq` verandert bij elke klik op het paneel;
        dezelfde video opnieuw kiezen start hem dan opnieuw. Bij de eerste poll na een
        herstart (seq nog onbekend) wordt alleen toegepast wat echt anders is."""
        try:
            seq = int(cmd.get("seq", 0))
        except (TypeError, ValueError):
            seq = 0
        video = cmd.get("video")
        video = str(video) if isinstance(video, str) and video else None
        playlist = cmd.get("playlist")
        playlist = str(playlist) if isinstance(playlist, str) and playlist else None
        if playlist:
            video = None
        spot = cmd.get("spotlight")
        spot = str(spot) if isinstance(spot, str) and spot else None
        yt = cmd.get("youtube")             # alleen het nummer van de video; al het andere telt als 'geen'
        yt = yt if isinstance(yt, str) and re.fullmatch(r"[A-Za-z0-9_-]{11}", yt) else None
        try:
            rescan = int(cmd.get("rescan", 0))
        except (TypeError, ValueError):
            rescan = 0

        first_contact = self.state.seq < 0
        changed_seq = (not first_contact) and seq != self.state.seq
        bijzaak = False                     # een klik die niet over de video zelf ging (geen herstart)
        if rescan != self.state.rescan:
            self.state.rescan = rescan
            bijzaak = True
            self.videos = []
            self.rescan()
            self._refresh_playlists()

        # Springen (+30 s e.d., of naar een vast moment): elke klik op het paneel verhoogt seek.n; na een herstart niet herhalen
        seek_n, seek_delta = self._counter(cmd, "seek")
        seek_naar = self._seek_naar(cmd)
        if self.state.seek_n < 0:
            self.state.seek_n = seek_n
        elif seek_n != self.state.seek_n:
            self.state.seek_n = seek_n
            bijzaak = True
            if self.spotlight.actief:
                pass                        # in een spotlight bepaalt het draaiboek waar de trailer is
            elif seek_naar is not None:
                if self.ctrl.seek_naar(seek_naar):
                    _log.info("spring naar %d:%02d", int(seek_naar) // 60, int(seek_naar) % 60)
            elif seek_delta and self.ctrl.seek(seek_delta):
                _log.info("spring %+.0f s", seek_delta)

        # Vorige/volgende binnen een speellijst: zelfde principe met skip.n
        skip_n, skip_delta = self._counter(cmd, "skip")
        if self.state.skip_n < 0:
            self.state.skip_n = skip_n
        elif skip_n != self.state.skip_n:
            self.state.skip_n = skip_n
            bijzaak = True
            if skip_delta and self.spotlight.actief:
                if self.spotlight.stap(int(skip_delta)):
                    _log.info("spotlight: %s scène", "volgende" if skip_delta > 0 else "vorige")
            elif skip_delta and self.ctrl.step(int(skip_delta)):
                _log.info("speellijst: %s film", "volgende" if skip_delta > 0 else "vorige")

        overlay = parse_overlay(cmd.get("overlay"), self.tekstlaag.basis_uitlijning)
        if overlay != self.state.overlay:
            self.state.overlay = overlay
            bijzaak = True
            self.tekstlaag.configure(overlay)
            self.afbeelding.configure(overlay["afbeeldingen"])

        differs = (video != self.state.video or playlist != self.state.playlist
                   or spot != self.state.spotlight or yt != self.state.youtube)
        self.state.video, self.state.playlist, self.state.seq = video, playlist, seq
        self.state.spotlight, self.state.youtube = spot, yt
        # Een nieuwe seq betekent een klik op het paneel: dezelfde video opnieuw laden (hervat waar
        # hij was), behalve als die klik over de tekstlaag, springen of de videomap ging.
        if differs or (changed_seq and not bijzaak):
            _log.info("opdracht #%d: %s", seq, f"spotlight {spot}" if spot else f"YouTube {yt}" if yt else
                      f"speellijst {playlist}" if playlist else f"video {video}")
            if yt and changed_seq:
                self.youtube.nog_eens()     # een klik op het paneel: niet wachten op de volgende poging
            self._apply_state(restart=True)
        self.state.save()

    def _apply_state(self, *, restart: bool, willekeurig: bool = False) -> None:
        """Afspelen wat de toestand zegt. `willekeurig` (bij het opstarten): begin bij een willekeurige
        film uit de map, of uit de speellijst als die gekozen is."""
        if self._settings_open:
            return                          # speler staat stil; bij opnieuw starten wordt dit toegepast
        st = self.state
        self._last_error = ""
        self._spot_fout = ""
        self.tekstlaag.set_actief(False)
        self.afbeelding.set_actief(False)   # gaat pas een tel later echt weg: speelt er meteen weer iets, dan blijft hij staan
        self.spotlight.stop()               # tempo en geluid weer gewoon, wat er hierna ook speelt
        if not st.youtube:
            self.youtube.wil(None)
        if st.spotlight and self._speel_spotlight(st.spotlight):
            return
        if st.youtube:
            if self._speel_youtube(st.youtube):
                return
            # YouTube kan (nog) niet: de films spelen. Is er nooit een film gekozen, dan een willekeurige.
            willekeurig = willekeurig or not (st.video or st.playlist)
        if st.playlist:
            self._apply_playlist(restart, willekeurig)
            return
        self._list_files, self._list_index, self._map_rel = [], -1, []
        if willekeurig and self.videos:
            self._speel_map(random.choice(self.videos), start=0.0)
            return
        if not st.video:
            self.ctrl.stop()
            self._current_video_abs = ""
            self._show_idle("Nog geen video gekozen.")
            return
        if resolve_video(self.cfg.videos_dir, st.video) is None:
            self._fail(f"Video niet gevonden: {st.video}", f"Video niet gevonden in de videomap:\n{st.video}")
            return
        self._speel_map(st.video, start=self.state.positions.get(st.video, 0.0))

    def _speel_spotlight(self, naam: str) -> bool:
        """De spotlight met deze naam starten. Staat hij niet op deze laptop (of laadt de trailer niet),
        dan False: de speler gaat dan gewoon door met de film of speellijst en meldt het op het paneel."""
        self.spot_films = vind_films()
        film = next((f for f in self.spot_films if f.naam == naam), None)
        if film is None:
            self._spot_fout = f"Spotlight niet gevonden op deze laptop: {naam}"
            _log.warning(self._spot_fout)
            return False
        self._save_positions()
        self._list_files, self._list_index, self._map_rel = [], -1, []
        if not self.spotlight.start(film):
            self._spot_fout = f"Spotlight {naam}: trailer afspelen mislukt"
            return False
        self._current_video_abs = SPOT_PREFIX + naam
        self.stack.setCurrentIndex(PAGE_VIDEO)
        self._tekstlaag_maat()
        return True

    def _speel_youtube(self, yt: str) -> bool:
        """De YouTube-video met dit nummer afspelen, in een lus (dat bewaakt youtube_speler.py). Hij wordt eerst
        opgezocht, in een eigen draad; tot dat gelukt is speelt door wat er speelde. True = hier is het
        geregeld; False = er speelt niets bruikbaars, de films moeten het overnemen."""
        self.youtube.wil(yt)
        nu = self._current_video_abs
        loopt = self.stack.currentIndex() == PAGE_VIDEO and self.ctrl.loaded
        if self.youtube.speelt == yt and nu == YT_PREFIX + yt:
            self._tekstlaag_maat()                  # speelt al: niet opnieuw laden (dat geeft seconden zwart)
            return True
        if not self.youtube.klaar(yt):
            films = nu.startswith((MAP_PREFIX, LIST_PREFIX))
            ander = nu.startswith(YT_PREFIX) and self.youtube.speelt is not None    # een andere YouTube-video
            if loopt and (films or ander):
                self._tekstlaag_maat()              # laten spelen tot de nieuwe gevonden is (zie _on_youtube)
                return True
            return False
        self._save_positions()
        self._list_files, self._list_index, self._map_rel = [], -1, []
        if not self.youtube.start(yt):
            return False
        self._current_video_abs = YT_PREFIX + yt
        self.stack.setCurrentIndex(PAGE_VIDEO)
        self._tekstlaag_maat()
        return True

    def _on_youtube(self) -> None:
        """De YouTube-speler meldt: de gevraagde video is gevonden (mag gaan spelen), of afspelen lukt niet
        meer (dan weer de films, tot een nieuwe poging slaagt)."""
        if self._quitting or self._settings_open or not self._ready or self.spotlight.actief:
            return                                  # komt vanzelf goed bij de volgende _apply_state
        if not self.state.youtube:
            return
        self._apply_state(restart=True)

    def _speel_map(self, rel: str, *, start: float) -> None:
        """De hele videomap achter elkaar spelen, beginnend bij `rel`: na een film de volgende in dezelfde
        map, is die map op dan de eerste van de volgende map, en na de laatste weer van voren. Dat doet
        mpv zelf (zijn eigen speellijst, zie play_list). `state.video` blijft de film die het paneel
        koos; welke film nu echt speelt staat in `_map_rel[_list_index]`."""
        root = self.cfg.videos_dir
        paren = [(v, resolve_video(root, v)) for v in self.videos]
        paren = [(v, p) for v, p in paren if p is not None]
        namen = [v for v, _ in paren]
        if rel not in namen:                        # bv. net op de laptop gezet en nog niet ingelezen
            p = resolve_video(root, rel)
            if p is None:
                self._fail(f"Video niet gevonden: {rel}", f"Video niet gevonden in de videomap:\n{rel}")
                return
            paren, namen = [(rel, p)], [rel]
        index = namen.index(rel)
        files = [p for _, p in paren]
        self._save_positions()                      # positie van de vorige film bewaren
        if not self.ctrl.play_list([str(f) for f in files], index, start):
            self._fail(f"Afspelen mislukt: {rel}", f"Afspelen mislukt:\n{rel}", log=False)
            return
        if start > 1:
            _log.info("hervat %s op %d:%02d", rel, int(start) // 60, int(start) % 60)
        _log.info("speelt %s (film %d van %d in de map; daarna de volgende)", rel, index + 1, len(files))
        self._current_video_abs = MAP_PREFIX + rel
        self._list_files, self._list_index, self._map_rel = files, index, namen
        self.stack.setCurrentIndex(PAGE_VIDEO)
        self._tekstlaag_maat()

    def _apply_playlist(self, restart: bool, willekeurig: bool = False) -> None:
        name = self.state.playlist
        pl = self._playlist(name)
        if pl is None:
            self._fail(f"Speellijst niet gevonden: {name}", f"Speellijst niet gevonden op deze laptop:\n{name}")
            return
        files = pl.files(self.cfg.videos_dir)
        if not files:
            self._fail(f"Speellijst {name}: geen films gevonden", f"Geen films gevonden voor speellijst:\n{name}")
            return
        key = LIST_PREFIX + name
        self._map_rel = []
        if restart or key != self._current_video_abs:
            self._save_positions()
            waar = self.state.playlist_pos.get(name, {})
            if willekeurig:                         # bij het opstarten: een willekeurige film uit de lijst
                index, start = random.randrange(len(files)), 0.0
            else:
                index = int(waar.get("index", 0)) % len(files)
                start = float(waar.get("pos", 0.0))
            if self.ctrl.play_list([str(f) for f in files], index, start):
                _log.info("speellijst %s: %d films, begin bij %d (%s)", name, len(files), index + 1, files[index].name)
                self._current_video_abs = key
                self._list_files, self._list_index = files, index
            else:
                self._fail(f"Speellijst {name}: afspelen mislukt", f"Afspelen mislukt:\n{name}", log=False)
                return
        self.stack.setCurrentIndex(PAGE_VIDEO)
        self._tekstlaag_maat()

    def _fail(self, error: str, screen_text: str, *, log: bool = True) -> None:
        self.ctrl.stop()
        self._current_video_abs = ""
        self._list_files, self._list_index, self._map_rel = [], -1, []
        self._last_error = error
        self._show_idle(screen_text)
        if log:
            _log.warning(error)

    def _show_idle(self, text: str) -> None:
        self.lbl_idle.setText(text)
        self.stack.setCurrentIndex(PAGE_IDLE)

    # ── status richting paneel ──────────────────────────────────────────
    def _on_position(self, pos: float, dur: float, paused: bool) -> None:
        self._pos, self._dur, self._paused = pos, dur, paused
        if not self._current_video_abs or dur <= 0 or not self._list_files:
            return
        i = self.ctrl.list_index()
        if i < 0 or i >= len(self._list_files):
            return
        vorige = self._list_index
        if i != vorige and 0 <= vorige < len(self._list_files):
            if self._map_rel:
                self.state.positions.pop(self._map_rel[vorige], None)     # die film is af: volgende keer van voren
                _log.info("volgende film: %s", self._map_rel[i])
            else:
                _log.info("speellijst %s: film %d (%s)", self.state.playlist, i + 1, self._list_files[i].name)
        self._list_index = i
        if self.state.playlist:
            self.state.playlist_pos[self.state.playlist] = {"index": i, "pos": round(pos, 1)}
        elif self._map_rel:
            self.state.positions[self._map_rel[i]] = round(pos, 1)

    def _save_positions(self) -> None:
        """Voortgang per film en per speellijst naar state.json; wat niet meer bestaat valt eruit."""
        if self.videos:
            for k in list(self.state.positions):
                if k not in self.videos:
                    del self.state.positions[k]
        namen = {pl.name for pl in self.playlists}
        for k in list(self.state.playlist_pos):
            if k not in namen:
                del self.state.playlist_pos[k]
        self.state.save()

    def _on_player_error(self, msg: str) -> None:
        self._last_error = msg

    def _on_online(self, online: bool) -> None:
        self._online = online
        if self.settings_win is not None and self._settings_open:
            self.settings_win.refresh_status()

    def _on_remote_failed(self, msg: str) -> None:
        if self.stack.currentIndex() == PAGE_IDLE and not self._last_error and not self.state.playlist:
            self.lbl_idle.setText(f"Nog geen video gekozen.\nPaneel niet bereikbaar: {msg}")

    def _video_label(self) -> str | None:
        """Naam van de film die nu speelt, zoals het paneel hem toont."""
        if self._map_rel and 0 <= self._list_index < len(self._map_rel):
            return self._map_rel[self._list_index]
        if not self.state.playlist:
            return self.state.video
        if 0 <= self._list_index < len(self._list_files):
            f = self._list_files[self._list_index]
            try:
                return f.resolve().relative_to(Path(self.cfg.videos_dir).resolve()).as_posix()
            except (ValueError, OSError):
                return f.name
        return None

    def status_snapshot(self) -> dict:
        playing = self.stack.currentIndex() == PAGE_VIDEO and bool(self._current_video_abs)
        spot = playing and self._current_video_abs.startswith(SPOT_PREFIX)
        yt = playing and self._current_video_abs.startswith(YT_PREFIX)
        in_list = playing and bool(self.state.playlist) and not spot and not yt
        error = self._last_error or self._spot_fout or (self.youtube.fout if self.state.youtube else "")
        if self._settings_open and not error:
            error = "speler staat stil: instellingenvenster open op de laptop"
        spot_status = self.spotlight.status()
        spot_status["films"] = [{"naam": f.naam, "titel": f.titel} for f in self.spot_films]
        return {
            "id": self.cfg.player_id,
            "video": self._video_label() if playing and not spot and not yt else None,
            "spotlight": spot_status,
            "youtube": self.youtube.status(),
            "playlist": self.state.playlist if in_list else None,
            "playlist_index": self._list_index + 1 if in_list else 0,
            "playlist_count": len(self._list_files) if in_list else 0,
            "playlists": list(self.playlist_info),
            "overlay": self.tekstlaag.status(),
            # bij een spotlight: hoever de ronde is (de trailer zelf springt heen en weer)
            "position": spot_status["positie"] if spot else round(self._pos, 1) if playing else 0,
            "duration": spot_status["duur"] if spot else round(self._dur, 1) if playing else 0,
            "paused": self._paused if playing else False,
            "videos": list(self.videos),
            "videos_dir": str(self.cfg.videos_dir),
            "hostname": self._hostname,
            "version": __version__,
            "seq_applied": self.state.seq,
            "settings_open": self._settings_open,
            "error": error,
        }

    def _push_status(self) -> None:
        if self.poller is not None:
            self.poller.update_status(self.status_snapshot())
