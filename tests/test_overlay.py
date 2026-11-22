import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")      # geen scherm nodig om te tekenen

import pytest
from PyQt6.QtGui import QColor, QImage
from PyQt6.QtWidgets import QApplication

from cineplayer.overlay import met_dekking, render
from cineplayer.programma import Dag, Film, stel_lijst_samen


@pytest.fixture(scope="module")
def app():
    return QApplication.instance() or QApplication([])


def alfa(img: QImage) -> bytes:
    """Het alfakanaal van een ARGB32-beeld, één byte per pixel."""
    ptr = img.constBits()
    ptr.setsize(img.sizeInBytes())
    return bytes(ptr)[3::4]


def test_zonder_lijst_is_de_laag_helemaal_doorzichtig(app) -> None:
    assert max(alfa(render(None, 64, 36).image)) == 0


def test_de_film_blijft_schoon_buiten_de_letters(app) -> None:
    lijst = stel_lijst_samen([Dag("vandaag", [Film("10:00", "Testfilm", "Cinema 1")])], nu="09:30")
    img = render(lijst, 640, 360).image
    a = alfa(img)
    assert a[0] == 0                                  # linksboven: niets getekend, dus geen donkere laag
    assert max(a) == 255                              # de letters zelf zijn er wel
    assert a.count(0) > 0.6 * len(a)                  # het grootste deel van het beeld blijft onaangeroerd


def test_een_donkere_laag_kan_nog_wel_als_je_erom_vraagt(app) -> None:
    assert min(alfa(render(None, 8, 8, dim=0.5).image)) == 128


def test_met_dekking_maakt_de_laag_doorzichtiger(app) -> None:
    wit = QImage(16, 16, QImage.Format.Format_ARGB32_Premultiplied)
    wit.fill(QColor(255, 255, 255, 255))
    assert met_dekking(wit, 1.0) is wit               # helemaal in beeld: ongewijzigd, geen kopie
    helft = alfa(met_dekking(wit, 0.5))
    assert 126 <= min(helft) <= max(helft) <= 129
    assert max(alfa(met_dekking(wit, 0.0))) == 0
    assert max(alfa(wit)) == 255                      # het origineel blijft zoals het was
