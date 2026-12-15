"""Scott Joplin, The Entertainer (1902), the A strain's first 8 bars, as a 12 s loop.

From 'E C E C E C' to the half cadence; the 'D D#' pickup at the end leads back into the
strain. 80 bpm. Notes: Mutopia #263 (public domain).
"""
from songs._midi_song import SHARPS, build

globals().update(build("entertainer", names=SHARPS))
