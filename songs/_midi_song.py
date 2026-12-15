"""Shared builder for songs whose notes come from songs/data/<slug>.json (tools/midi_tool.py).

The segment is played at a constant tempo stretched to `loop_frames`. The ball follows the
JSON's lead line: a new tread when the pitch changes, an in-place bounce when a note
repeats, and in-place bounces on the beat while a lead note is held longer than a beat.
All notes of the segment (both hands) are played on the piano.
"""
import json
from pathlib import Path

FONT = "/System/Library/Fonts/SFNSRounded.ttf"   # has the sharp and flat signs
FONT_OFFSET = 0.012
SHARPS = {0: "Do", 1: "Do#", 2: "Re", 3: "Re#", 4: "Mi", 5: "Fa", 6: "Fa#",
          7: "Sol", 8: "Sol#", 9: "La", 10: "La#", 11: "Si"}
FLATS = {0: "Do", 1: "Re♭", 2: "Re", 3: "Mi♭", 4: "Mi", 5: "Fa", 6: "Sol♭",
         7: "Sol", 8: "La♭", 9: "La", 10: "Si♭", 11: "Si"}
PALETTE_12 = {
    0: "#3B82F6", 1: "#8B5CF6", 2: "#22C55E", 3: "#F97316", 4: "#EF4444", 5: "#F5B50B",
    6: "#14B8A6", 7: "#EC4899", 8: "#06B6D4", 9: "#A855F7", 10: "#84CC16", 11: "#FDE047",
}


def build(slug, **kwargs):
    """Load songs/data/<slug>.json and build the song (see build_data)."""
    return build_data(json.loads((Path(__file__).parent / "data" / f"{slug}.json").read_text()), **kwargs)


def build_data(data, loop_frames=360, names=SHARPS, rename=None, pedal_beats=0.0, first_note_frame=10,
               hop_steps=None, voice="piano", melody_from_beats=None):
    """data: {steps_per_beat, loop_steps, lead_tracks, notes: [[step, dur, midi, track, vel]],
    lead: [[step, midi]]}. hop_steps: the note length (in steps) that gets a normal 0.4 hop;
    defaults to an eighth note. Use 1 for unbroken streams of short notes.
    melody_from_beats: notes at least this long are a sung melody over an accompaniment
    and are played louder."""
    spb = data["steps_per_beat"]
    loop_steps = data["loop_steps"]
    frames_per_step = loop_frames / loop_steps
    lead = [tuple(n) for n in data["lead"]]
    lead_tracks = set(data["lead_tracks"])

    melody = [n for i, n in enumerate(lead) if lead[i - 1][1] != n[1]]
    bounces = {s for i, (s, m) in enumerate(lead) if lead[i - 1][1] == m}
    for i, (step, _) in enumerate(lead):
        nxt = lead[i + 1][0] if i + 1 < len(lead) else lead[0][0] + loop_steps
        if nxt - step > spb:                        # held longer than a beat
            beat = (step // spb + 1) * spb
            while beat <= nxt - spb / 2:
                bounces.add(beat % loop_steps)
                beat += spb

    used = sorted({m % 12 for _, m in lead})
    label = {**names, **(rename or {})}

    def step_frames(step):
        return frames_per_step

    def audio_events(base):
        for step, dur, midi, track, vel in data["notes"]:
            hold = max(dur, pedal_beats * spb)
            velocity = vel / 127 * (0.85 if track in lead_tracks else 0.7)
            if melody_from_beats and dur >= melody_from_beats * spb:
                velocity = min(1.0, velocity * 1.35)
            yield base + step, base + step + hold, 0.03, midi, velocity, voice

    return {
        "LOOP_STEPS": loop_steps,
        "FIRST_NOTE_FRAME": first_note_frame,
        "HOP_REF": frames_per_step * (hop_steps or spb / 2),
        "FONT": FONT,
        "FONT_OFFSET": FONT_OFFSET,
        "NAMES": {pc: label[pc] for pc in used},
        "PALETTE": {pc: PALETTE_12[pc] for pc in used},
        "MELODY": melody,
        "BOUNCE_STEPS": tuple(sorted(bounces)),
        "step_frames": step_frames,
        "audio_events": audio_events,
    }
