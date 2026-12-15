"""Satie, Gymnopédie No. 1, bars 5-8: the melody's first phrase, 12 s at 60 bpm.

The G maj7 / D maj7 sway never changes, so the phrase loops naturally. Only notes from
A4 up are the melody; the chords' top notes are left to the left hand. Mutopia #37
(public domain).
"""
import json
from pathlib import Path

from songs._midi_song import SHARPS, build_data

DATA = json.loads((Path(__file__).parent / "data" / "gymnopedie.json").read_text())
DATA["lead"] = [[s, m] for s, m in DATA["lead"] if m >= 69]
globals().update(build_data(DATA, names=SHARPS, pedal_beats=1.0))
