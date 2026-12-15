"""Bach, Prelude in C major (Well-Tempered Clavier I, BWV 846), bars 1-3, as a 12 s loop.

C - Dm7/C - G7/B, and the G7 resolves to C at the top of the loop. 60 bpm.
Notes: Mutopia #5 (public domain).
"""
from songs._midi_song import SHARPS, build

globals().update(build("bach_prelude", names=SHARPS, pedal_beats=0.25, hop_steps=1))
