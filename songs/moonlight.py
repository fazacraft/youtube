"""Beethoven, Moonlight Sonata (Op. 27 No. 2), I. Adagio sostenuto, bars 5-8, as a 12 s loop.

The melody's first phrase ('G# ... G# G#') over the triplets: C#m - G#7/B# - C#m F#m - E/B B7.
The B7 would resolve to E in the score; here it moves to C#m (V - vi), which sounds like
the music going on rather than starting over. Bars 1-4 (the bare opening) were tried first,
but hearing the famous opening restart gave the loop away. 80 bpm, sustain about a beat
('senza sordino'). Steps are twelfths of a beat (triplets and the dotted-rhythm sixteenth).
Notes: Mutopia #276 (CC BY-SA 2.5).
"""
from songs._midi_song import SHARPS, build

globals().update(build("moonlight", names=SHARPS, rename={0: "Si#"}, pedal_beats=1.0,
                       hop_steps=4, melody_from_beats=0.5))
