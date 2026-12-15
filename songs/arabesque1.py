"""Debussy, Première Arabesque, bars 6-9, 12 s at 80 bpm.

The theme over the flowing triplets; bars 8-9 repeat bars 6-7 in the score, so the loop
is the piece's own repetition. Mutopia #1777 (public domain).
"""
from songs._midi_song import SHARPS, build

globals().update(build("arabesque1", names=SHARPS, pedal_beats=1.0, hop_steps=6))
