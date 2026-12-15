"""Vivaldi, Spring (La Primavera, RV 269), I. Allegro, bars 1-6, 12 s at 120 bpm.

The ritornello and its soft echo, which the score itself plays back to back; the echo
ends on F# and the theme starts again on E. Full strings, Mutopia #301 (CC BY-SA 3.0).
"""
from songs._midi_song import SHARPS, build

globals().update(build("spring", names=SHARPS, voice="strings"))
