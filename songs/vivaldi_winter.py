"""Vivaldi, Winter (L'inverno, RV 297), I. Allegro non molto, bars 44-47, as a 12 s loop at 80 bpm.

The solo line climbs through Eb, F7 and G7 arpeggios (bars 44-46), then the tutti
tremolo on Eb and D (bar 47); D leads straight back into the Eb arpeggio, so the loop is
seamless. Steps are 32nd notes (2.8125 frames); a 4/4 bar is 32 steps. A repeated note
bounces in place on its tread; during the tremolo the ball shivers on the tread.
Notes from the flutetunes.com MIDI of the movement (public domain work).
"""

LOOP_STEPS = 128            # 4 bars
FIRST_NOTE_FRAME = 10       # video opens mid-shiver, just before the first G
HOP_REF = 11.25             # frames per eighth note; hop heights scale from it
FONT = "/System/Library/Fonts/SFNSRounded.ttf"   # has the flat sign
FONT_OFFSET = 0.012         # thicken the regular weight towards bold
NAMES = {0: "Do", 1: "Re♭", 2: "Re", 3: "Mi♭", 5: "Fa", 7: "Sol", 9: "La", 10: "Si♭", 11: "Si"}
PALETTE = {
    0: "#3B82F6",           # Do
    1: "#EC4899",           # Re♭
    2: "#22C55E",           # Re
    3: "#F97316",           # Mi♭
    5: "#F5B50B",           # Fa
    7: "#EF4444",           # Sol
    9: "#A855F7",           # La
    10: "#6366F1",          # Si♭
    11: "#06B6D4",          # Si
}

# arpeggio figure per bar: x, y y, z z, w w, v | v (8th), a, b, c (8ths)
FIGURE_STEPS = (0, 2, 4, 6, 8, 10, 12, 14, 16, 20, 24, 28)
ARPEGGIOS = (
    (79, 87, 82, 79, 75, 79, 82, 85),   # bar 44: G5 Eb6 Bb5 G5 Eb5 | G5 Bb5 Db6
    (84, 89, 84, 81, 77, 81, 84, 87),   # bar 45: C6 F6 C6 A5 F5 | A5 C6 Eb6
    (86, 91, 86, 83, 79, 83, 86, 89),   # bar 46: D6 G6 D6 B5 G5 | B5 D6 F6
)
TREMOLO = ((96, 87), (112, 86))         # bar 47: Eb6 then D6, 16 x 32nd notes each


def _figure(bar, notes):
    x, y, z, w, v, a, b, c = notes
    pitches = (x, y, y, z, z, w, w, v, v, a, b, c)
    return [(32 * bar + s, p) for s, p in zip(FIGURE_STEPS, pitches)]


# every note of the solo line, (step, MIDI)
NOTES = (
    _figure(0, ARPEGGIOS[0]) + _figure(1, ARPEGGIOS[1]) + _figure(2, ARPEGGIOS[2])
    + [(start + i, midi) for start, midi in TREMOLO for i in range(16)]
)
SHIVER = tuple(start + i for start, _ in TREMOLO for i in range(2, 16, 2))  # ball bounces on 16ths

# a new tread whenever the pitch changes (NOTES[-1] wraps round to the previous pass)
MELODY = [n for i, n in enumerate(NOTES) if NOTES[i - 1][1] != n[1]]
BOUNCE_STEPS = tuple(sorted(
    set(s for i, (s, p) in enumerate(NOTES) if NOTES[i - 1][1] == p and s not in range(96, 128))
    | set(SHIVER)
))

# accompaniment: (from step, bass, chord) — repeated eighth notes in the strings
HARMONY = (
    (0, 39, (55, 58, 63)),      # Eb
    (32, 41, (57, 60, 63)),     # F7
    (64, 43, (59, 62, 65)),     # G7
    (96, 48, (55, 60, 63)),     # Cm
    (112, 43, (59, 62, 65)),    # G7
)


def step_frames(step):
    return 2.8125           # 80 bpm: a quarter note is 22.5 frames


def audio_events(base):
    """(step, release step, extra release seconds, midi, velocity, voice) for one pass."""
    for i, (step, midi) in enumerate(NOTES):
        nxt = NOTES[i + 1][0] if i + 1 < len(NOTES) else NOTES[0][0] + LOOP_STEPS
        tremolo = step >= 96
        velocity = 0.7 if tremolo else (0.85 if step % 8 == 0 else 0.75)
        yield base + step, base + nxt, 0.0 if tremolo else 0.02, midi, velocity, "strings"
    for h, (start, bass, chord) in enumerate(HARMONY):
        end = HARMONY[h + 1][0] if h + 1 < len(HARMONY) else LOOP_STEPS
        for eighth in range(start, end, 4):
            accent = 0.32 if eighth % 8 == 0 else 0.24
            yield base + eighth, base + eighth + 3, 0.0, bass, accent + 0.08, "strings"
            yield base + eighth, base + eighth + 3, 0.0, bass, accent, "piano"
            for midi in chord:
                yield base + eighth, base + eighth + 3, 0.0, midi, accent * 0.7, "strings"
