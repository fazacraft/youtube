"""Chopin, Waltz in D-flat major Op. 64 No. 1 ('Minute Waltz'), bars 5-20, 12 s at 240 bpm.

The theme's two 8-bar periods; bar 20's A-flat 7 resolves to D-flat at the top of the
loop. Mutopia #483 (public domain).
"""
from songs._midi_song import FLATS, build

globals().update(build("minute_waltz", names=FLATS, pedal_beats=1.0))
