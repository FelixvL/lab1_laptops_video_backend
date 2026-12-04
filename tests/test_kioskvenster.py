"""Het kioskvenster met een nep-mpv: doorspelen door de map, willekeurige start, Volgende en springen.

Alles wat het venster wegschrijft (state.json) gaat naar een tijdelijke map, niet naar het project.
"""
import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")      # geen echt scherm nodig

import sys
import types
from pathlib import Path

import pytest
from PyQt6.QtWidgets import QApplication

FILMS = ["a1.mp4", "a2.mp4", "Map B/b1.mp4", "Map B/b2.mp4", "Map C/c1.mp4"]    # zoals scan_videos ze sorteert


class FakeMPV:
    """Doet alsof hij libmpv is: onthoudt opdrachten en houdt een speellijst bij zoals mpv."""

    def __init__(self, **opts):
        self.props, self.cmds, self.lijst = {}, [], []
        self.pause, self.time_pos, self.duration, self.playlist_pos = False, 0.0, 0.0, None

    def __setitem__(self, k, v):
        self.props[k] = v

    def play(self, path):
        self.cmds.append(("play", path))

    def command(self, *a):
        self.cmds.append(a)
        if a[0] == "loadfile":
            if a[2] == "replace":
                self.lijst, self.playlist_pos = [a[1]], 0
            else:
                self.lijst.append(a[1])

    def terminate(self):
        pass


@pytest.fixture
def venster(tmp_path: Path, monkeypatch):
    monkeypatch.setitem(sys.modules, "mpv", types.SimpleNamespace(MPV=FakeMPV))
    app = QApplication.instance() or QApplication([])
    from cineplayer import main_window
    from cineplayer.config import Config, State
    statefile = tmp_path / "state.json"
    laad, bewaar = State.load.__func__, State.save
    monkeypatch.setattr(State, "load", classmethod(lambda cls, path=statefile: laad(cls, path)))
    monkeypatch.setattr(State, "save", lambda self, path=statefile: bewaar(self, path))
    monkeypatch.setattr(main_window, "load_playlists", lambda: [])
    vids = tmp_path / "videos"
    for rel in FILMS:
        (vids / rel).parent.mkdir(parents=True, exist_ok=True)
        (vids / rel).write_bytes(b"x")
    cfg = Config()
    cfg.videos_dir, cfg.player_id, cfg.programma_url = vids, "test", "http://x.invalid"
    win = main_window.KioskWindow(cfg, kiosk=False)
    yield win
    win.quit_app()
    app.processEvents()


def geladen(win) -> list[str]:
    """De films in mpv's speellijst, als relatief pad, in de volgorde waarin mpv ze kreeg."""
    root = Path(win.cfg.videos_dir).resolve()
    return [Path(p).resolve().relative_to(root).as_posix() for p in win.ctrl.mpv.lijst]


def film_klaar(win, rotatie_index: int) -> None:
    """mpv gaat naar de volgende film in zijn lijst (zoals aan het eind van een film)."""
    mpv = win.ctrl.mpv
    mpv.playlist_pos, mpv.duration, mpv.time_pos = rotatie_index, 300.0, 1.0
    win.ctrl._tick()


def test_opstarten_begint_bij_een_willekeurige_film_en_loopt_door_de_map(venster, monkeypatch) -> None:
    gekozen = {}
    monkeypatch.setattr("random.choice", lambda seq: gekozen.setdefault("uit", list(seq)) and "Map B/b2.mp4")
    venster._after_show()
    assert gekozen["uit"] == FILMS                                  # gekozen uit alle films van de map
    assert venster.status_snapshot()["video"] == "Map B/b2.mp4"
    # daarna: de rest van map B, dan map C, dan weer van voren
    assert geladen(venster) == ["Map B/b2.mp4", "Map C/c1.mp4", "a1.mp4", "a2.mp4", "Map B/b1.mp4"]
    assert venster.ctrl.mpv.props["loop-playlist"] == "inf" and venster.ctrl.mpv.props["loop-file"] == "no"


def test_na_de_laatste_film_van_een_map_volgt_de_volgende_map(venster, monkeypatch) -> None:
    monkeypatch.setattr("random.choice", lambda seq: "Map B/b2.mp4")
    venster._after_show()
    venster.state.positions["Map B/b2.mp4"] = 290.0
    film_klaar(venster, 1)
    assert venster.status_snapshot()["video"] == "Map C/c1.mp4"
    assert "Map B/b2.mp4" not in venster.state.positions          # die film is af: volgende keer van voren
    film_klaar(venster, 2)
    assert venster.status_snapshot()["video"] == "a1.mp4"          # na de laatste map weer van voren


def test_het_paneel_draait_het_doorspelen_niet_terug(venster) -> None:
    venster._after_show()
    venster.apply_command({"seq": 5, "video": "a1.mp4"})
    assert geladen(venster)[0] == "a1.mp4"
    film_klaar(venster, 1)
    assert venster.status_snapshot()["video"] == "a2.mp4"
    aantal = sum(1 for c in venster.ctrl.mpv.cmds if c[0] == "loadfile" and c[2] == "replace")
    venster.apply_command({"seq": 5, "video": "a1.mp4"})          # dezelfde opdracht bij de volgende poll
    assert sum(1 for c in venster.ctrl.mpv.cmds if c[0] == "loadfile" and c[2] == "replace") == aantal
    assert venster.status_snapshot()["video"] == "a2.mp4"


def test_een_gekozen_film_begint_daar_en_loopt_door(venster) -> None:
    venster._after_show()
    venster.apply_command({"seq": 7, "video": "Map C/c1.mp4"})
    assert geladen(venster) == ["Map C/c1.mp4", "a1.mp4", "a2.mp4", "Map B/b1.mp4", "Map B/b2.mp4"]
    venster.apply_command({"seq": 8, "video": "Map C/c1.mp4", "seek": {"n": 1, "delta": 0, "naar": 600}})
    assert ("seek", 600.0, "absolute+exact") in venster.ctrl.mpv.cmds


def test_instellingenvenster_toont_de_schermkeuze(venster, tmp_path: Path) -> None:
    venster.cfg.settings_path = tmp_path / "settings.json"
    venster._after_show()
    venster.open_settings()
    cmb = venster.settings_win.cmb_scherm
    assert cmb.count() == 1 + len(QApplication.screens()) and cmb.currentIndex() == 0     # automatisch
    venster.settings_win._kies_scherm(1)
    assert venster.cfg.scherm == "1"
    venster.cfg.scherm = "7"                                        # ingesteld, maar niet aangesloten
    venster.settings_win.refresh_schermen()
    assert "niet aangesloten" in cmb.currentText()


def test_scherm_instelling_wordt_bewaard(venster, tmp_path: Path) -> None:
    venster.cfg.settings_path = tmp_path / "settings.json"
    venster.set_scherm(" 2 ")
    assert venster.cfg.scherm == "2"
    assert '"scherm": "2"' in venster.cfg.settings_path.read_text(encoding="utf-8")
    venster.set_scherm("")
    assert venster.cfg.scherm == ""


# ── spotlight ───────────────────────────────────────────────────────────
def maak_spotlight(tmp_path: Path, monkeypatch, venster) -> Path:
    """Een spotlight 'proef' in een tijdelijke map (geen poster nodig, wel een trailerbestand)."""
    import json
    from cineplayer import main_window, spotlight
    root = tmp_path / "spotlight"
    (root / "proef").mkdir(parents=True)
    (root / "proef" / "film.json").write_text(json.dumps({
        "titel": "Proeffilm", "regie": "Een Regisseur", "cast": ["Speler Een", "Speler Twee"],
        "trailer": {"bestand": "trailer.mp4", "stukken": [[10, 20], [40, 50]]}}), encoding="utf-8")
    (root / "proef" / "trailer.mp4").write_bytes(b"x")
    monkeypatch.setattr(main_window, "vind_films", lambda: spotlight.vind_films(root))
    venster.spotlight.url = ""                     # geen netwerk in de test
    return root / "proef" / "trailer.mp4"


def test_spotlight_speelt_de_trailer_en_stopt_weer(venster, tmp_path: Path, monkeypatch) -> None:
    trailer = maak_spotlight(tmp_path, monkeypatch, venster)
    venster._after_show()
    st = venster.status_snapshot()
    assert st["spotlight"]["films"] == [{"naam": "proef", "titel": "Proeffilm"}]    # het paneel weet wat er op de laptop staat
    assert st["spotlight"]["actief"] is None
    venster.apply_command({"seq": 3, "video": "a1.mp4", "spotlight": "proef"})
    mpv = venster.ctrl.mpv
    assert ("play", str(trailer)) in mpv.cmds
    st = venster.status_snapshot()
    assert st["spotlight"]["actief"] == "proef" and st["spotlight"]["titel"] == "Proeffilm"
    assert st["spotlight"]["films"] == [{"naam": "proef", "titel": "Proeffilm"}]
    assert st["video"] is None and st["error"] == ""
    assert not venster.tekstlaag._actief            # de gewone tekstlaag staat uit zolang de spotlight speelt
    # de trailer is geladen: het draaiboek begint, eerst het logo (trailer vertraagd en zonder geluid)
    mpv.duration = 120.0
    venster.spotlight._tick()
    assert venster.status_snapshot()["spotlight"]["scene"] == "opening"
    assert mpv.props["speed"] == 0.5 and mpv.props["volume"] == 0
    assert venster.ctrl._overlay is not None        # er ligt een beeldlaag over de trailer
    # Volgende op het paneel: de volgende scène
    venster.apply_command({"seq": 4, "video": "a1.mp4", "spotlight": "proef", "skip": {"n": 1, "delta": 1}})
    venster.spotlight._tick()
    assert venster.status_snapshot()["spotlight"]["scene"] == "titel"
    # een film kiezen op het paneel stopt de spotlight: tempo en geluid weer gewoon, de map speelt door
    venster.apply_command({"seq": 5, "video": "a2.mp4", "spotlight": None, "skip": {"n": 1, "delta": 1}})
    st = venster.status_snapshot()
    assert st["spotlight"]["actief"] is None and st["video"] == "a2.mp4"
    assert mpv.props["speed"] == 1.0 and mpv.props["volume"] == 100
    assert geladen(venster)[0] == "a2.mp4"


def test_spotlight_die_niet_op_de_laptop_staat_laat_de_film_doorspelen(venster, tmp_path: Path, monkeypatch) -> None:
    maak_spotlight(tmp_path, monkeypatch, venster)
    venster._after_show()
    venster.apply_command({"seq": 3, "video": "a1.mp4", "spotlight": "bestaatniet"})
    st = venster.status_snapshot()
    assert st["spotlight"]["actief"] is None and st["video"] == "a1.mp4"
    assert "bestaatniet" in st["error"]


def test_spotlight_gaat_verder_na_een_herstart(venster, tmp_path: Path, monkeypatch) -> None:
    trailer = maak_spotlight(tmp_path, monkeypatch, venster)
    venster.state.spotlight = "proef"               # zo stond het in state.json
    venster._after_show()
    assert ("play", str(trailer)) in venster.ctrl.mpv.cmds
    assert venster.status_snapshot()["spotlight"]["actief"] == "proef"
