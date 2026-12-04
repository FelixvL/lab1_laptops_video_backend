import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")      # geen scherm nodig om te tekenen

import pytest
from PyQt6.QtGui import QColor, QImage
from PyQt6.QtWidgets import QApplication

from cineplayer.overlay import met_dekking, render, render_tekst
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


def test_eigen_tekst_staat_in_het_midden_en_laat_de_film_schoon(app) -> None:
    uit = render_tekst("Vanavond besloten feest", 640, 360)
    a = alfa(uit.image)
    assert max(a) == 255                              # de letters zijn er
    assert a[0] == 0 and a.count(0) > 0.6 * len(a)    # geen donkere laag
    rijen = [y for y in range(360) if max(a[y * 640:(y + 1) * 640]) == 255]
    midden = (min(rijen) + max(rijen)) / 2
    assert abs(midden - 180) < 20                      # verticaal in het midden
    kolommen = [x for x in range(640) if any(a[y * 640 + x] == 255 for y in rijen)]
    assert abs((min(kolommen) + max(kolommen)) / 2 - 320) < 20     # horizontaal in het midden
    assert uit.rects == {}                             # geen vakken: de uitlijning van het programma telt hier niet


def test_een_lange_eigen_tekst_wordt_kleiner_en_past(app) -> None:
    tekst = "\n".join(["Een hele lange regel die nooit op een regel past bij deze maat"] * 8)
    a = alfa(render_tekst(tekst, 640, 360).image)
    # niets buiten het tekstvlak (6 % links en rechts, 5 % boven en onder), op de schaduw na
    links = max(a[y * 640 + x] for y in range(360) for x in range(0, 30))
    boven = max(a[:12 * 640])
    assert links < 255 and boven < 255
