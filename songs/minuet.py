"""Petzold (formerly Bach), Minuet in G major (BWV Anh. 114), bars 1-8, as a 12 s loop.

The phrase ends on the half cadence (A over D) and the minuet starts again on D.
120 bpm. Notes: Mutopia #75 (public domain).
"""
from songs._midi_song import SHARPS, build

globals().update(build("minuet", names=SHARPS, pedal_beats=0.25))
