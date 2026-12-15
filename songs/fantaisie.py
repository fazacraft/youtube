"""Chopin, Fantaisie-Impromptu Op. 66, bars 5-12, 12 s at 160 bpm.

The famous sixteenth-note theme over the left-hand triplets; the 8-bar period ends on
the dominant and the theme starts again. Mutopia #1693 (public domain).
"""
from songs._midi_song import SHARPS, build

globals().update(build("fantaisie", names=SHARPS, rename={0: "Si#"}, pedal_beats=0.5))
