"""
CinePlayer — het ritme van de stand 'af en toe' van de tekstlaag (geen Qt).

Eén cyclus: de film speelt VERBORGEN_S seconden helemaal schoon, de tekst faadt in
FADE_S seconden in beeld, blijft ZICHTBAAR_S seconden staan en faadt in FADE_S seconden
weer weg. Daarna begint het opnieuw. `stand_op(t)` zegt wat er `t` seconden na het begin
van de cyclus op het scherm hoort: de fase, hoe zichtbaar de tekst is (0 = weg, 1 = helemaal
in beeld) en hoe lang die fase nog duurt.

De getallen zijn bewust constanten: 30 seconden uit, 30 seconden aan, zoals de eigenaar
het wilde (22 november 2026). Het faden volgt een zachte S-bocht (smoothstep), zodat het
begin en het eind niet schokken.
"""

from __future__ import annotations

from dataclasses import dataclass

VERBORGEN_S = 30.0      # film helemaal schoon
ZICHTBAAR_S = 30.0      # tekst helemaal in beeld
FADE_S = 1.5            # in- en uitfaden, elk

FASE_VERBORGEN, FASE_IN, FASE_ZICHTBAAR, FASE_UIT = "verborgen", "in", "zichtbaar", "uit"


@dataclass(frozen=True)
class Stand:
    fase: str           # verborgen | in | zichtbaar | uit
    dekking: float      # 0.0 (niets te zien) .. 1.0 (helemaal in beeld)
    rest: float         # seconden tot de volgende fase


def zacht(x: float) -> float:
    """Vloeiende overgang van 0 naar 1 (smoothstep): begint en eindigt zacht."""
    x = max(0.0, min(1.0, x))
    return x * x * (3.0 - 2.0 * x)


def cyclus_duur(verborgen: float = VERBORGEN_S, zichtbaar: float = ZICHTBAAR_S, fade: float = FADE_S) -> float:
    return verborgen + fade + zichtbaar + fade


def stand_op(t: float, verborgen: float = VERBORGEN_S, zichtbaar: float = ZICHTBAAR_S,
             fade: float = FADE_S) -> Stand:
    """Wat hoort er op het scherm `t` seconden na het begin van de cyclus (de cyclus herhaalt zich)."""
    fade = max(0.0, fade)
    duur = cyclus_duur(verborgen, zichtbaar, fade)
    t = (t % duur) if t > 0 else 0.0
    if t < verborgen:
        return Stand(FASE_VERBORGEN, 0.0, verborgen - t)
    t -= verborgen
    if t < fade:
        return Stand(FASE_IN, zacht(t / fade), fade - t)
    t -= fade
    if t < zichtbaar:
        return Stand(FASE_ZICHTBAAR, 1.0, zichtbaar - t)
    t -= zichtbaar
    return Stand(FASE_UIT, 1.0 - zacht(t / fade if fade > 0 else 1.0), max(0.0, fade - t))
