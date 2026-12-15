"""Loads the active song (SONG env var, default fur_elise) and derives frame timing from it.

A song module (see songs/) defines one repetition of its melody in steps; the video is
exactly one repetition long, so it loops seamlessly. Steps outside 0..LOOP_STEPS-1 refer
to the previous/next repetition.
"""
import importlib
import math
import os

import fonts

FPS = 30
SLUG = os.environ.get("SONG", "fur_elise")
SONG = importlib.import_module(f"songs.{SLUG}")

MELODY = SONG.MELODY
LOOP_STEPS = SONG.LOOP_STEPS
FIRST_NOTE_FRAME = SONG.FIRST_NOTE_FRAME
HOP_REF = SONG.HOP_REF
BOUNCE_STEPS = SONG.BOUNCE_STEPS
NAMES = SONG.NAMES
PALETTE = SONG.PALETTE
FONT = fonts.pick(SONG.FONT)
# the offset thickens a regular-weight system font; the bundled one is already bold
FONT_OFFSET = getattr(SONG, "FONT_OFFSET", 0.0) if FONT == SONG.FONT else 0.0
audio_events = SONG.audio_events

_OFFSETS = [0.0]
for _s in range(LOOP_STEPS):
    _OFFSETS.append(_OFFSETS[-1] + SONG.step_frames(_s))
LOOP_FRAMES = int(_OFFSETS[-1])
assert LOOP_FRAMES == _OFFSETS[-1], "loop must last a whole number of frames"
TOTAL_FRAMES = LOOP_FRAMES


def frame_of(step):
    """Video frame (1-based) on which a note at the given step sounds.

    Rounded to whole frames so the ball touches the tread on a rendered frame.
    """
    loop, s = divmod(step, LOOP_STEPS)
    return FIRST_NOTE_FRAME + loop * LOOP_FRAMES + int(math.floor(_OFFSETS[s] + 0.5))


def seconds_of(step):
    return (frame_of(step) - 1) / FPS


def exact_seconds(step):
    """Unrounded note time, for the audio: off-grid tempos keep an even rhythm while the
    ball's contact is rounded to the nearest frame (at most half a frame, ~17 ms, apart).
    Fractional steps (ornaments) are interpolated within their step."""
    loop, s = divmod(step, LOOP_STEPS)
    whole = int(s)
    offset = _OFFSETS[whole] + (s - whole) * (_OFFSETS[whole + 1] - _OFFSETS[whole])
    return (FIRST_NOTE_FRAME + loop * LOOP_FRAMES + offset - 1) / FPS
