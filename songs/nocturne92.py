"""Chopin, Nocturne in E-flat major Op. 9 No. 2, bars 1-2 with the pickup, 12 s (eighth = 120).

The theme's opening statement; the piece restates the theme over and over with new
ornaments, so returning to it is natural. Mutopia #1590 (CC BY-SA 3.0).
"""
from songs._midi_song import FLATS, build

globals().update(build("nocturne92", names=FLATS, pedal_beats=1.0, melody_from_beats=0.5))
