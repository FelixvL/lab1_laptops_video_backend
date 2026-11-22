import pytest

from cineplayer.ritme import (FADE_S, FASE_IN, FASE_UIT, FASE_VERBORGEN, FASE_ZICHTBAAR, VERBORGEN_S, ZICHTBAAR_S,
                              cyclus_duur, stand_op, zacht)


def test_de_cyclus_is_30_s_schoon_fade_30_s_tekst_fade() -> None:
    assert (VERBORGEN_S, ZICHTBAAR_S) == (30.0, 30.0)
    assert cyclus_duur() == VERBORGEN_S + FADE_S + ZICHTBAAR_S + FADE_S


def test_eerst_30_seconden_helemaal_schoon() -> None:
    for t in (0, 1, 15, VERBORGEN_S - 0.01):
        st = stand_op(t)
        assert (st.fase, st.dekking) == (FASE_VERBORGEN, 0.0)
    assert stand_op(0).rest == VERBORGEN_S
    assert stand_op(VERBORGEN_S - 10).rest == pytest.approx(10)


def test_fade_in_stijgt_zacht_van_0_naar_1() -> None:
    start = stand_op(VERBORGEN_S)
    assert start.fase == FASE_IN and start.dekking == 0.0
    helft = stand_op(VERBORGEN_S + FADE_S / 2)
    assert helft.fase == FASE_IN and helft.dekking == pytest.approx(0.5)
    waarden = [stand_op(VERBORGEN_S + FADE_S * i / 20).dekking for i in range(21)]
    assert waarden == sorted(waarden)                       # alleen maar omhoog
    assert waarden[1] < 0.01 and waarden[-2] > 0.99          # zacht begin en zacht eind (geen schok)


def test_daarna_30_seconden_helemaal_in_beeld() -> None:
    begin = VERBORGEN_S + FADE_S
    for t in (begin, begin + 10, begin + ZICHTBAAR_S - 0.01):
        st = stand_op(t)
        assert (st.fase, st.dekking) == (FASE_ZICHTBAAR, 1.0)


def test_fade_uit_daalt_van_1_naar_0() -> None:
    begin = VERBORGEN_S + FADE_S + ZICHTBAAR_S
    assert stand_op(begin).fase == FASE_UIT and stand_op(begin).dekking == 1.0
    assert stand_op(begin + FADE_S / 2).dekking == pytest.approx(0.5)
    waarden = [stand_op(begin + FADE_S * i / 20).dekking for i in range(21)]
    assert waarden == sorted(waarden, reverse=True)


def test_het_begint_na_de_cyclus_weer_van_voren() -> None:
    duur = cyclus_duur()
    for t in (0, 12.3, VERBORGEN_S + 0.7, VERBORGEN_S + FADE_S + 5, duur - 0.5):
        for ronde in (1, 5):
            later, eerst = stand_op(t + ronde * duur), stand_op(t)
            assert later.fase == eerst.fase
            assert later.dekking == pytest.approx(eerst.dekking)
            assert later.rest == pytest.approx(eerst.rest)


def test_zacht_blijft_tussen_0_en_1() -> None:
    assert (zacht(-1), zacht(0), zacht(1), zacht(2)) == (0, 0, 1, 1)
    assert zacht(0.5) == pytest.approx(0.5)


def test_zonder_fade_is_het_een_harde_wissel() -> None:
    assert stand_op(29.9, fade=0).dekking == 0.0
    assert stand_op(30.1, fade=0).dekking == 1.0
    assert stand_op(60.1, fade=0).dekking == 0.0
