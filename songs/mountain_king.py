"""Grieg, Peer Gynt, 'In the Hall of the Mountain King', the 4-bar theme in B minor, 12 s at 80 bpm.

The theme repeats again and again in the piece, so the loop is natural. The melody is
doubled an octave lower over a pizzicato B / F# pedal. Melody: flutetunes.com MIDI.
Public domain.
"""
import json
from pathlib import Path

from songs._accomp import accompaniment
from songs._midi_song import SHARPS, build_data

DATA = json.loads((Path(__file__).parent / "data" / "mountain_king.json").read_text())
DATA["notes"] += [[s, d, m - 12, 2, int(v * 0.8)] for s, d, m, t, v in DATA["notes"]]   # octave below
DATA["notes"] += accompaniment([(0, "Bm")], 16, DATA["steps_per_beat"], "pizz", velocity=85)
globals().update(build_data(DATA, names=SHARPS, rename={5: "Mi#"}))
