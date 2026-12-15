"""Mozart, Rondo alla Turca (Piano Sonata K. 331, III), the A section, as an 8 s loop.

Pickup 'B A G# A' through the cadence on E; the section's own repeat leads back into
the pickup. 120 bpm; at this tempo the section is 8 s, and stretching it to 12 s would
drag. Grace notes sound but the ball skips them. Notes: Mutopia #108 (public domain).
"""
from songs._midi_song import SHARPS, build

globals().update(build("turca", loop_frames=240, names=SHARPS))
