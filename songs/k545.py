"""Mozart, Piano Sonata in C major K. 545 ('facile'), I. Allegro, bars 1-8, 12 s at 160 bpm.

The theme and its scale runs; bar 8 rests on C and bar 1 starts on C again, as the
exposition repeat does. Mutopia #998 (CC BY-SA 3.0).
"""
from songs._midi_song import SHARPS, build

globals().update(build("k545", names=SHARPS))
