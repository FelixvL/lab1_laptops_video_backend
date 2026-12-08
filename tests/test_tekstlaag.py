import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")      # geen scherm nodig om te tekenen

import time

import pytest
from PyQt6.QtGui import QImage
from PyQt6.QtWidgets import QApplication

from cineplayer import ritme
from cineplayer.programma import Dag, Film
from cineplayer.tekstlaag import Tekstlaag


@pytest.fixture(scope="module")
def app():
    return QApplication.instance() or QApplication([])


class FakeCtrl:
    """Doet alsof hij mpv is: onthoudt wat er als laatste als overlay is neergezet (None = weggehaald)."""

    def __init__(self) -> None:
        self.laag: QImage | None = None

    def set_overlay(self, image) -> None:
        self.laag = image


def max_alfa(img: QImage) -> int:
    ptr = img.constBits()
    ptr.setsize(img.sizeInBytes())
    return max(bytes(ptr)[3::4])


def maak(stand: dict):
    """Een tekstlaag met nepbesturing, een eigen klok en een programma dat al binnen is (geen netwerk)."""
    ctrl = FakeCtrl()
    t = Tekstlaag(ctrl, "http://x.invalid", None)
    t.dagen = [Dag("vandaag", [Film("23:00", "Testfilm", "Cinema 1")])]
    t.opgehaald = time.time()
    klok = {"nu": 1000.0}
    t._klok = lambda: klok["nu"]
    t.configure(stand)
    t.set_actief(True, 320, 180)
    return ctrl, t, klok


def na(klok: dict, t: Tekstlaag, seconden: float) -> None:
    klok["nu"] += seconden
    t._cyclus_tick()


def test_aan_zet_de_tekst_meteen_neer(app) -> None:
    ctrl, t, _ = maak({"aan": True})
    assert ctrl.laag is not None and max_alfa(ctrl.laag) == 255
    assert t.status()["zichtbaar"] and t.status()["fase"] == ""


def test_uit_laat_de_film_schoon(app) -> None:
    ctrl, t, _ = maak({"aan": False})
    assert ctrl.laag is None and not t.status()["zichtbaar"]


def test_af_en_toe_speelt_eerst_30_seconden_schoon(app) -> None:
    ctrl, t, klok = maak({"aan": True, "af_en_toe": True})
    assert ctrl.laag is None                                    # film schoon
    st = t.status()
    assert st["fase"] == ritme.FASE_VERBORGEN and st["klaar"] and not st["zichtbaar"]
    assert st["rects"] and st["preview_at"]                     # uitlijnen op het paneel kan dus ook nu
    na(klok, t, ritme.VERBORGEN_S - 1)
    assert ctrl.laag is None


def test_af_en_toe_faadt_in_blijft_staan_en_faadt_uit(app) -> None:
    ctrl, t, klok = maak({"aan": True, "af_en_toe": True})
    na(klok, t, ritme.VERBORGEN_S + ritme.FADE_S / 2)           # midden in het faden in
    assert 100 < max_alfa(ctrl.laag) < 160 and t.status()["fase"] == ritme.FASE_IN
    na(klok, t, ritme.FADE_S / 2 + 5)                           # helemaal in beeld
    assert max_alfa(ctrl.laag) == 255 and ctrl.laag is t._laag
    assert t.status()["fase"] == ritme.FASE_ZICHTBAAR and t.status()["zichtbaar"]
    na(klok, t, ritme.ZICHTBAAR_S - 5 + ritme.FADE_S / 2)       # midden in het faden uit
    assert 100 < max_alfa(ctrl.laag) < 160 and t.status()["fase"] == ritme.FASE_UIT
    na(klok, t, ritme.FADE_S / 2 + 5)                           # weer schoon
    assert ctrl.laag is None and t.status()["fase"] == ritme.FASE_VERBORGEN
    na(klok, t, ritme.VERBORGEN_S - 5 + ritme.FADE_S)           # en de volgende ronde begint
    assert ctrl.laag is not None


def test_een_nieuwe_film_begint_weer_met_het_schone_stuk(app) -> None:
    ctrl, t, klok = maak({"aan": True, "af_en_toe": True})
    na(klok, t, ritme.VERBORGEN_S + ritme.FADE_S + 5)
    assert max_alfa(ctrl.laag) == 255
    t.set_actief(False)                                         # film stopt of wisselt
    assert ctrl.laag is None
    t.set_actief(True, 320, 180)                                # nieuwe film
    assert ctrl.laag is None and t.status()["fase"] == ritme.FASE_VERBORGEN
    na(klok, t, ritme.VERBORGEN_S - 1)
    assert ctrl.laag is None


def test_van_aan_naar_af_en_toe_blijft_de_tekst_eerst_staan(app) -> None:
    ctrl, t, klok = maak({"aan": True})
    assert max_alfa(ctrl.laag) == 255
    t.configure({"aan": True, "af_en_toe": True})
    assert max_alfa(ctrl.laag) == 255                           # geen schok: de tekst staat er nog
    na(klok, t, ritme.ZICHTBAAR_S - 1)
    assert max_alfa(ctrl.laag) == 255
    na(klok, t, 2)                                              # nu begint het wegfaden
    assert max_alfa(ctrl.laag) < 255


def test_van_af_en_toe_terug_naar_aan_of_uit(app) -> None:
    ctrl, t, klok = maak({"aan": True, "af_en_toe": True})
    assert ctrl.laag is None
    t.configure({"aan": True})                                  # gewoon aan: meteen helemaal in beeld
    assert max_alfa(ctrl.laag) == 255 and t.status()["fase"] == ""
    t.configure({"aan": False})
    assert ctrl.laag is None


def test_hertekenen_wacht_tot_de_fade_voorbij_is(app) -> None:
    ctrl, t, klok = maak({"aan": True, "af_en_toe": True})
    na(klok, t, ritme.VERBORGEN_S + ritme.FADE_S / 2)           # midden in een fade
    vorige = t._laag
    t.refresh(uitstellen=True)                                  # bv. de minuut verspringt of het programma komt binnen
    assert t._uitgesteld and t._laag is vorige                  # niets getekend: dat zou het faden laten stotteren
    na(klok, t, ritme.FADE_S + 1)                               # fade klaar
    assert not t._uitgesteld and t._laag is not vorige          # nu wel opnieuw getekend
    assert max_alfa(ctrl.laag) == 255


def test_af_en_toe_met_eigen_seconden(app) -> None:
    ctrl, t, klok = maak({"aan": True, "af_en_toe": True, "ritme": {"tekst": 10, "schoon": 50}})
    na(klok, t, 49)
    assert ctrl.laag is None                                    # 50 s alleen de film
    na(klok, t, 1 + ritme.FADE_S + 1)
    assert max_alfa(ctrl.laag) == 255                           # dan de tekst
    na(klok, t, 9 + ritme.FADE_S / 2)                           # 10 s tekst voorbij: midden in het wegfaden
    assert 0 < max_alfa(ctrl.laag) < 255
    na(klok, t, ritme.FADE_S / 2 + 1)
    assert ctrl.laag is None and t.status()["fase"] == ritme.FASE_VERBORGEN
    assert t.status()["ritme"] == {"tekst": 10, "schoon": 50}  # het paneel ziet de instelling terug


def test_andere_seconden_terwijl_de_tekst_staat_geeft_geen_schok(app) -> None:
    ctrl, t, klok = maak({"aan": True, "af_en_toe": True})
    na(klok, t, ritme.VERBORGEN_S + ritme.FADE_S + 5)
    assert max_alfa(ctrl.laag) == 255
    t.configure({"aan": True, "af_en_toe": True, "ritme": {"tekst": 60, "schoon": 10}})
    assert max_alfa(ctrl.laag) == 255                           # blijft staan
    na(klok, t, 59)
    assert max_alfa(ctrl.laag) == 255                           # nu 60 s tekst
    na(klok, t, 2 + ritme.FADE_S)
    assert ctrl.laag is None                                    # en daarna weg


def test_eigen_tekst_in_plaats_van_het_programma(app) -> None:
    ctrl, t, _ = maak({"aan": True})
    met_programma = ctrl.laag.copy()
    t.configure({"aan": True, "eigen_tekst": "Vanavond besloten feest"})
    assert ctrl.laag is not None and max_alfa(ctrl.laag) == 255
    assert ctrl.laag != met_programma                 # iets anders dan het programma
    st = t.status()
    assert st["eigen_tekst"] == "Vanavond besloten feest" and st["klaar"] and set(st["rects"]) == {"eigen"}
    t.configure({"aan": True, "eigen_tekst": ""})      # leeg: weer het programma
    assert ctrl.laag == met_programma


def test_eigen_tekst_ook_zonder_programma(app) -> None:
    ctrl = FakeCtrl()
    t = Tekstlaag(ctrl, "http://x.invalid", None)
    t.haal_op = lambda: None                           # geen netwerk
    t.configure({"aan": True, "eigen_tekst": "Hallo"})
    t.set_actief(True, 320, 180)
    assert t.dagen is None and ctrl.laag is not None and max_alfa(ctrl.laag) == 255


def test_eigen_tekst_volgt_de_stand(app) -> None:
    ctrl, t, _ = maak({"aan": False, "eigen_tekst": "Hallo"})
    assert ctrl.laag is None                           # uit is uit, ook met een eigen tekst
    ctrl, t, klok = maak({"aan": True, "af_en_toe": True, "eigen_tekst": "Hallo"})
    assert ctrl.laag is None                           # af en toe: eerst het schone stuk
    na(klok, t, ritme.VERBORGEN_S + ritme.FADE_S + 1)
    assert ctrl.laag is not None and max_alfa(ctrl.laag) == 255


def test_opmaak_van_de_eigen_tekst(app) -> None:
    ctrl, t, _ = maak({"aan": True, "eigen_tekst": "Vanavond\nbesloten feest"})
    kaal = ctrl.laag.copy()
    st = t.status()
    assert st["eigen_schaal"] == 100 and st["eigen_opmaak"]["kleur"] == "#ffffff"       # de speler meldt de opmaak terug
    t.configure({"aan": True, "eigen_tekst": "Vanavond\nbesloten feest",
                 "eigen_opmaak": {"s": 60, "y": 50, "kleur": "#f0b454", "regels": [{"s": 150}]}})
    assert ctrl.laag != kaal                           # andere opmaak: opnieuw getekend
    st = t.status()
    assert st["eigen_opmaak"] == {"s": 60, "x": 0, "y": 50, "lijn": "midden", "kleur": "#f0b454", "letter": "dik",
                                  "regels": [{"s": 150, "kleur": None, "letter": None}]}
    t.configure({"aan": True, "eigen_tekst": "Vanavond\nbesloten feest", "eigen_opmaak": {"s": 400}})
    assert t.status()["eigen_schaal"] < 100            # past zo groot niet: kleiner getekend, en dat staat in de status
    t.configure({"aan": True, "eigen_tekst": ""})
    assert "eigen_schaal" not in t.status()            # bij het programma is er niets te melden
