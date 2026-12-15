"""Chord accompaniment for songs whose source has only the melody (e.g. flutetunes MIDIs).

chords: [(start_beat, "D"), (2, "A7"), ...] with symbols root[#|b][m][7]. The pattern
turns each chord into notes; check() lists strong-beat melody notes that are not chord
tones, to catch wrong harmony before rendering.
"""
import re

ROOTS = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}


def parse(symbol):
    m = re.fullmatch(r"([A-G])([#b]?)(m?)(7?)", symbol)
    root = ROOTS[m.group(1)] + {"#": 1, "b": -1, "": 0}[m.group(2)]
    third = 3 if m.group(3) else 4
    tones = [0, third, 7] + ([10] if m.group(4) else [])
    return root % 12, [(root + t) % 12 for t in tones]


def _near(pc, low):
    """Lowest MIDI note of pitch class pc at or above `low`."""
    return low + (pc - low) % 12


def _windows(chords, loop_beats):
    for i, (start, symbol) in enumerate(chords):
        end = chords[i + 1][0] if i + 1 < len(chords) else loop_beats
        yield start, end, parse(symbol)


def accompaniment(chords, loop_beats, spb, pattern="oompah", velocity=80, bass_low=38, chord_low=54):
    """Notes [[step, dur, midi, track=2, vel]] for the chords over the loop."""
    out = []
    for start, end, (root, tones) in _windows(chords, loop_beats):
        bass = _near(root, bass_low)
        voicing = sorted(_near(pc, chord_low) for pc in tones)
        beat = start
        while beat < end - 1e-9:
            s = round(beat * spb)
            if pattern == "oompah":         # bass on the beat, chord on the off-beat
                out.append([s, spb * 0.45, bass, 2, velocity])
                for n in voicing:
                    out.append([s + spb // 2, spb * 0.4, n, 2, int(velocity * 0.7)])
                beat += 1
            elif pattern == "arpeggio":     # bass then broken chord in eighths, pedalled
                for k, n in enumerate([bass] + voicing):
                    out.append([s + k * spb // 2, (end - beat) * spb - k * spb // 2, n, 2,
                                velocity if k == 0 else int(velocity * 0.7)])
                beat += 2
            elif pattern == "pizz":         # short low root and fifth on alternate beats
                fifth = _near((root + 7) % 12, bass_low)
                out.append([s, spb * 0.3, bass if round(beat) % 2 == 0 else fifth, 2, velocity])
                beat += 1
    return out


def check(chords, loop_beats, lead, spb):
    """Strong-beat lead notes that are not chord tones: [(beat, note pc, chord)]."""
    bad = []
    for start, end, (root, tones) in _windows(chords, loop_beats):
        for step, midi in lead:
            beat = step / spb
            if start <= beat < end and abs(beat - round(beat)) < 1e-9 and midi % 12 not in tones:
                bad.append((beat, midi % 12, tones))
    return bad
