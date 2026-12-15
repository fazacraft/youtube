"""Brahms, Hungarian Dance No. 5, the 16-bar main theme in F# minor, 12 s at 160 bpm.

The phrase in F# minor and its answer through A major, back to F# minor; the dance repeats
the strain. Melody: flutetunes.com MIDI; oom-pah piano accompaniment added. Public domain.
"""
import json
from pathlib import Path

from songs._accomp import accompaniment
from songs._midi_song import SHARPS, build_data

CHORDS = [(0, "F#m"), (4, "C#7"), (6, "F#m"), (8, "Bm"), (10, "F#m"), (12, "C#7"), (14, "F#m"),
          (16, "F#m"), (18, "A"), (20, "E7"), (22, "A"), (24, "D"), (25, "A"), (26, "Bm"), (27, "F#m"),
          (28, "C#7"), (30, "F#m")]
DATA = json.loads((Path(__file__).parent / "data" / "hungarian5.json").read_text())
DATA["notes"] += accompaniment(CHORDS, 32, DATA["steps_per_beat"], "oompah", velocity=80)
globals().update(build_data(DATA, names=SHARPS, rename={5: "Mi#"}))
