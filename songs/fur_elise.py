"""Für Elise (WoO 59) opening, pickup + bars 1-8.

The first ending of bar 8 leads straight back into the pickup, so the passage repeats
seamlessly every LOOP_STEPS steps. Steps are sixteenth notes; bars are 3/8 (6 steps),
bar 1 starts at step 2.
"""

LOOP_STEPS = 48             # pickup + 8 bars; bar 8 ends with the pickup of the repeat
FIRST_NOTE_FRAME = 10       # video opens mid-hop, just before the pickup E
HOP_REF = 7                 # frames per sixteenth a tempo; hop heights scale from it
BOUNCE_STEPS = (45, 46)     # during the long last A the ball bounces in place on the bass notes
FONT = "/System/Library/Fonts/Supplemental/Arial Rounded Bold.ttf"
NAMES = {0: "Do", 2: "Re", 3: "Re#", 4: "Mi", 8: "Sol#", 9: "La", 11: "Si"}
PALETTE = {                 # one colour per pitch class, so repeated notes match
    0: "#3B82F6",           # Do
    2: "#22C55E",           # Re
    3: "#F97316",           # Re#
    4: "#EF4444",           # Mi
    8: "#EC4899",           # Sol#
    9: "#8B5CF6",           # La
    11: "#F5B50B",          # Si
}

# (step, MIDI note) — the melody; the ball lands on one tread per note.
MELODY = [
    (0, 76), (1, 75),                                        # pickup: E5 D#5
    (2, 76), (3, 75), (4, 76), (5, 71), (6, 74), (7, 72),    # bar 1
    (8, 69), (11, 60), (12, 64), (13, 69),                   # bar 2
    (14, 71), (17, 64), (18, 68), (19, 71),                  # bar 3
    (20, 72), (23, 64), (24, 76), (25, 75),                  # bar 4
    (26, 76), (27, 75), (28, 76), (29, 71), (30, 74), (31, 72),  # bar 5
    (32, 69), (35, 60), (36, 64), (37, 69),                  # bar 6
    (38, 71), (41, 64), (42, 72), (43, 71),                  # bar 7
    (44, 69),                                                # bar 8 (then the pickup again)
]

# Accompaniment arpeggios (audio only).
LEFT_HAND = [
    (8, 45), (9, 52), (10, 57),
    (14, 40), (15, 52), (16, 56),
    (20, 45), (21, 52), (22, 57),
    (32, 45), (33, 52), (34, 57),
    (38, 40), (39, 52), (40, 56),
    (44, 45), (45, 52), (46, 57),
]


def step_frames(step):
    """Frames from this step to the next: the phrasing speeds the ball up and down."""
    s = step % LOOP_STEPS
    if s in (24, 25):
        return 8.0                              # breath at the end of bar 4
    if 38 <= s <= 43:
        return 7.5 + 0.5 * (s - 38)             # ritardando through bar 7
    if s >= 44:
        return (10.5, 10.5, 9.5, 9.0)[s - 44]   # the long A, then back to tempo for the repeat
    return float(HOP_REF)


def bar_start(step):
    return step - ((step - 2) % 6)


def audio_events(base):
    """(step, release step, extra release seconds, midi, velocity, voice) for one pass."""
    for i, (step, midi) in enumerate(MELODY):
        nxt = MELODY[i + 1][0] if i + 1 < len(MELODY) else MELODY[0][0] + LOOP_STEPS
        velocity = 0.85 if (step - 2) % 6 == 0 else 0.72
        yield base + step, base + nxt, 0.04, midi, velocity, "piano"
    for step, midi in LEFT_HAND:
        # sustain pedal: arpeggio notes ring until the next bar
        yield base + step, base + bar_start(step) + 6, 0.1, midi, 0.42, "piano"
