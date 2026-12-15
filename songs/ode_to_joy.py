"""Beethoven, Symphony No. 9, 'Ode to Joy', the 8-bar theme in D, 12 s loop at 160 bpm (half = 80).

The theme closes on D and starts again, as it does in the finale. Melody: flutetunes.com
MIDI; chords added (D / A7) as broken-chord piano. Public domain.
"""
import json
from pathlib import Path

from songs._accomp import accompaniment
from songs._midi_song import SHARPS, build_data

CHORDS = [(0, "D"), (4, "A7"), (8, "D"), (12, "D"), (14, "A"), (16, "D"), (20, "A7"), (24, "D"), (28, "A7"), (30, "D")]
DATA = json.loads((Path(__file__).parent / "data" / "ode_to_joy.json").read_text())
DATA["notes"] += accompaniment(CHORDS, 32, DATA["steps_per_beat"], "arpeggio", velocity=70)
globals().update(build_data(DATA, names=SHARPS))
