"""Spotlight: de film lezen, de speeltijden uit het programma, het draaiboek en het tekenen."""
import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")      # geen scherm nodig om te tekenen

import json
from datetime import date, datetime
from pathlib import Path

import pytest
from PyQt6.QtGui import QColor, QImage
from PyQt6.QtWidgets import QApplication

from cineplayer.programma import lees_feed
from cineplayer.spotlight import (Scene, aftellen, begin_van, dag_datum, draaiboek, laad_film, plek, stand_op,
                                  totaal, vind_films, voorstellingen)

FEED = """Vrijdag  4 december 2026
14:00\t    Behemoth!                                Cinema 3
19:00\t    Fjord                                    Cinema 4
21:05\t    Behemoth!                                Cinema 1
Zaterdag  5 december 2026
12:05\t    Behemoth! (OV)                           Cinema 5
19:15\t    Behemoth!                                Cinema 2 (Boutique)
Zondag  6 december 2026
11:55\t    Behemoth!                                Cinema 4
"""


@pytest.fixture(scope="module")
def app():
    return QApplication.instance() or QApplication([])


def maak_film(tmp_path: Path, **extra) -> Path:
    m = tmp_path / "behemoth"
    m.mkdir(parents=True, exist_ok=True)
    d = {"titel": "Behemoth!", "regie": "Tony Gilroy", "cast": ["Pedro Pascal", "Olivia Wilde"],
         "kop": "Een muzikaal drama", "tekst": "Een cellist keert terug naar Los Angeles.",
         "feiten": ["Drama", "2 uur 18 minuten"], "citaten": [{"tekst": "Brilliant", "bron": "Variety"}],
         "url": "https://www.lab-1.nl/film/behemoth/",
         "trailer": {"bestand": "trailer.mp4", "stukken": [[25, 35], [70, 80]], "sfeer": [[40, 44], [50, 53]]}}
    d.update(extra)
    (m / "film.json").write_text(json.dumps(d), encoding="utf-8")
    (m / "trailer.mp4").write_bytes(b"x")
    return m


# ── de film ─────────────────────────────────────────────────────────────
def test_film_lezen(tmp_path: Path) -> None:
    f = laad_film(maak_film(tmp_path))
    assert f.naam == "behemoth" and f.titel == "Behemoth!" and f.cast == ["Pedro Pascal", "Olivia Wilde"]
    assert f.citaten == [("Brilliant", "Variety")] and f.stukken == [(25.0, 35.0), (70.0, 80.0)]
    assert f.trailer.name == "trailer.mp4" and f.poster is None and f.geluid


def test_bestanden_alleen_uit_de_eigen_map(tmp_path: Path) -> None:
    (tmp_path / "geheim.mp4").write_bytes(b"x")
    m = maak_film(tmp_path, trailer="../geheim.mp4")
    (m / "trailer.mp4").unlink()
    assert laad_film(m).trailer is None             # alleen de bestandsnaam telt, en die staat niet in de map
    assert vind_films(tmp_path) == []               # zonder trailer is er niets te spelen


def test_vind_films(tmp_path: Path) -> None:
    maak_film(tmp_path)
    (tmp_path / "leeg").mkdir()
    (tmp_path / "voorbeeld.mp4").write_bytes(b"x")
    assert [f.naam for f in vind_films(tmp_path)] == ["behemoth"]
    assert vind_films(tmp_path / "bestaatniet") == []


# ── speeltijden ─────────────────────────────────────────────────────────
def test_dagkop_en_voorstellingen() -> None:
    assert dag_datum("Vrijdag  4 december 2026") == date(2026, 12, 4)
    assert dag_datum("vandaag") is None
    vs = voorstellingen(lees_feed(FEED), "Behemoth!", date(2026, 12, 4))
    assert [v.wanneer.strftime("%d %H:%M") for v in vs] == ["04 14:00", "04 21:05", "05 12:05", "05 19:15", "06 11:55"]
    assert vs[3].zaal == "CINEMA 2"                 # (Boutique) eraf; "(OV)" achter de titel telt ook mee
    assert voorstellingen(lees_feed(FEED), "Een andere film", date(2026, 12, 4)) == []
    assert voorstellingen(None, "Behemoth!", date(2026, 12, 4)) == []


def test_stand_vanavond_met_aftellen() -> None:
    vs = voorstellingen(lees_feed(FEED), "Behemoth!", date(2026, 12, 4))
    st = stand_op(vs, datetime(2026, 12, 4, 20, 22, 50))
    assert (st.kop, st.tijd, st.zaal) == ("VANAVOND", "21:05", "CINEMA 1")
    assert st.aftel == "BEGINT OVER 42:10" and st.regel == "VANAVOND 21:05 · CINEMA 1"
    assert st.daarna == [("MORGEN", ["12:05", "19:15"]), ("ZO 6 DEC", ["11:55"])]
    # de agenda: alle komende dagen, de eerstvolgende voorstelling inbegrepen, met de zaal
    assert st.agenda == [("VANDAAG", [("21:05", "CINEMA 1")]),
                         ("MORGEN", [("12:05", "CINEMA 5"), ("19:15", "CINEMA 2")]),
                         ("ZONDAG 6 DEC", [("11:55", "CINEMA 4")])]
    st = stand_op(vs, datetime(2026, 12, 4, 10, 0, 0))
    assert st.kop == "VANDAAG" and st.aftel == "BEGINT OVER 4 UUR"
    assert st.daarna[0] == ("VANDAAG", ["21:05"])


def test_stand_morgen_en_niets() -> None:
    vs = voorstellingen(lees_feed(FEED), "Behemoth!", date(2026, 12, 4))
    st = stand_op(vs, datetime(2026, 12, 4, 22, 0, 0))
    assert st.kop == "MORGEN" and st.tijd == "12:05" and st.aftel == ""
    st = stand_op(vs, datetime(2026, 12, 5, 20, 0, 0))
    assert st.kop == "MORGEN" and st.regel == "MORGEN 11:55 · CINEMA 4"
    leeg = stand_op(vs, datetime(2026, 12, 7, 9, 0, 0))
    assert leeg.eerst is None and leeg.regel == ""


def test_aftellen() -> None:
    assert aftellen(59) == "0:59" and aftellen(2530) == "42:10"
    assert aftellen(3600) == "1 UUR" and aftellen(3600 + 5 * 60 + 59) == "1 UUR 5 MIN"
    assert aftellen(-5) == "0:00"


# ── draaiboek ───────────────────────────────────────────────────────────
def test_draaiboek(tmp_path: Path) -> None:
    f = laad_film(maak_film(tmp_path))
    scenes = draaiboek(f, 124.0)
    assert [s.soort for s in scenes] == ["opening", "titel", "trailer", "cast", "trailer", "agenda", "pers",
                                         "verhaal", "wanneer", "slot"]      # twee stukken trailer: de derde vervalt
    stukken = [s for s in scenes if s.soort == "trailer"]
    assert stukken[0].clips == [(25.0, 35.0)] and stukken[0].duur == 10.0 and stukken[0].geluid
    assert stukken[0].tempo == 1.0
    kaart = scenes[1]
    assert kaart.tempo == 0.5 and not kaart.geluid and kaart.clips == [(40.0, 44.0)]   # 8 s op half tempo = 4 s film
    assert abs(totaal(scenes) - sum(s.duur for s in scenes)) < 1e-9
    assert plek(scenes, 0.0) == (0, 0.0)
    assert plek(scenes, scenes[0].duur + 1.0) == (1, 1.0)
    assert plek(scenes, totaal(scenes) + 2.0) == (0, 2.0)          # daarna weer van voren
    assert begin_van(scenes, 2) == scenes[0].duur + scenes[1].duur


def test_draaiboek_zonder_opgegeven_stukken(tmp_path: Path) -> None:
    f = laad_film(maak_film(tmp_path, trailer="trailer.mp4", citaten=[], tekst=""))
    scenes = draaiboek(f, 120.0)
    assert [s.soort for s in scenes].count("trailer") == 3          # zelf drie stukken uit het midden gekozen
    assert "pers" not in [s.soort for s in scenes] and "verhaal" not in [s.soort for s in scenes]
    for s in scenes:
        for van, tot in s.clips:
            assert 0 <= van < tot <= 120.0


def test_clips_onder_een_kaart_beginnen_opnieuw() -> None:
    s = Scene("cast", 20.0, [(10.0, 12.0), (30.0, 33.0)], 0.5, False)
    assert s.clip_op(0.0) == (0, 0, 0.0)
    assert s.clip_op(3.9)[:2] == (0, 0)             # 2 s film duurt 4 s op het scherm
    assert s.clip_op(4.1)[:2] == (1, 1)
    assert s.clip_op(10.1)[:2] == (2, 0)            # op: weer de eerste, het volgnummer telt door


# ── tekenen ─────────────────────────────────────────────────────────────
def alfa(img: QImage, x: float, y: float) -> int:
    return QColor.fromRgba(img.pixel(int(img.width() * x), int(img.height() * y))).alpha()


def test_elke_scene_tekent(app, tmp_path: Path) -> None:
    from cineplayer.spotlight_beeld import Tekenaar
    f = laad_film(maak_film(tmp_path))
    scenes = draaiboek(f, 124.0)
    stand = stand_op(voorstellingen(lees_feed(FEED), f.titel, date(2026, 12, 4)), datetime(2026, 12, 4, 20, 22, 50))
    tk = Tekenaar(f, 640, 360)
    for s in scenes:
        img = tk.beeld(s, s.duur / 2, stand)
        assert (img.width(), img.height()) == (640, 360)
        assert img.format() == QImage.Format.Format_ARGB32_Premultiplied
        begin = tk.beeld(s, 0.0, stand)
        assert alfa(begin, 0.5, 0.5) == 255          # elke scène begint zwart (daaronder springt de trailer)
        if s.soort == "trailer":
            assert alfa(img, 0.5, 0.4) == 0          # de trailer blijft schoon ...
            assert alfa(img, 0.5, 0.97) > 150        # ... met alleen onderin de balk
        elif s.soort in ("opening", "slot"):
            assert alfa(img, 0.02, 0.5) == 255       # helemaal dicht
        else:
            assert 100 < alfa(img, 0.5, 0.05) < 255  # trailer gedimd achter de kaart


def test_stilstaand_beeld_wordt_niet_opnieuw_getekend(app, tmp_path: Path) -> None:
    from cineplayer.spotlight_beeld import Tekenaar
    f = laad_film(maak_film(tmp_path))
    scenes = draaiboek(f, 124.0)
    vs = voorstellingen(lees_feed(FEED), f.titel, date(2026, 12, 4))
    tk = Tekenaar(f, 320, 180)
    i = [s.soort for s in scenes].index("wanneer")
    s = scenes[i]
    a = stand_op(vs, datetime(2026, 12, 4, 20, 22, 50))
    b = stand_op(vs, datetime(2026, 12, 4, 20, 22, 51))
    assert tk.sleutel(i, s, 6.0, a) == tk.sleutel(i, s, 6.3, a)     # er beweegt niets: zelfde beeld
    assert tk.sleutel(i, s, 6.0, a) != tk.sleutel(i, s, 6.3, b)     # de aftelklok is versprongen
    assert tk.sleutel(i, s, 1.0, a) != tk.sleutel(i, s, 1.04, a)    # de scène komt nog in beeld
