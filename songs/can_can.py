"""Offenbach, Orpheus in the Underworld, 'Galop infernal' (Can-can), 16 bars in D, 12 s at 160 bpm.

The eight-bar phrase ending on A and its answer ending on D; the galop starts again from
there. Melody: flutetunes.com MIDI; oom-pah piano accompaniment added. Public domain.
"""
import json
from pathlib import Path

from songs._accomp import accompaniment
from songs._midi_song import SHARPS, build_data

CHORDS = [(0, "A7"), (2, "A7"), (3, "D"), (4, "G"), (6, "G"), (7, "A7"), (8, "A7"), (10, "D"), (12, "D"),
          (14, "D"), (16, "A7"), (18, "A7"), (19, "D"), (20, "G"), (22, "G"), (23, "A7"), (24, "A7"), (26, "D"),
          (28, "D"), (30, "A7"), (31, "D")]
DATA = json.loads((Path(__file__).parent / "data" / "can_can.json").read_text())
DATA["notes"] += accompaniment(CHORDS, 32, DATA["steps_per_beat"], "oompah", velocity=80)
globals().update(build_data(DATA, names=SHARPS))
