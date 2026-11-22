import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from cineplayer.main_window import KioskWindow


def test_springen_naar_een_vast_moment() -> None:
    naar = KioskWindow._seek_naar
    assert naar({"seek": {"n": 4, "delta": 0, "naar": 5100}}) == 5100.0
    assert naar({"seek": {"n": 4, "delta": 0, "naar": 0}}) == 0.0           # naar het begin is ook een sprong
    assert naar({"seek": {"n": 4, "delta": 30, "naar": None}}) is None       # gewone sprong van +30 s
    assert naar({"seek": {"n": 4, "delta": 30}}) is None                     # paneel van vóór deze functie
    assert naar({"seek": {"naar": "onzin"}}) is None
    assert naar({"seek": {"naar": -5}}) == 0.0
    assert naar({"seek": "kapot"}) is None
    assert naar({}) is None


def test_tellers_voor_springen_en_overslaan() -> None:
    assert KioskWindow._counter({"seek": {"n": 3, "delta": 30}}, "seek") == (3, 30.0)
    assert KioskWindow._counter({}, "skip") == (0, 0.0)
