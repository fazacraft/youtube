"""Pachelbel, Canon in D, bars 7-8: the eighth-note tune over the two-bar ground, 12 s at 40 bpm.

The ground bass repeats every two bars for the whole piece, so the loop is natural. All
four parts (three violins and bass, flutetunes.com MIDI) on strings. Public domain.
"""
from songs._midi_song import SHARPS, build

globals().update(build("canon", names=SHARPS, voice="strings"))
