"""Inspect a MIDI file bar by bar, or extract a loop segment into songs/data/<slug>.json.

  uv run --python 3.12 --with mido tools/midi_tool.py inspect FILE.mid [--bars 1-8]
  uv run --python 3.12 --with mido tools/midi_tool.py extract FILE.mid SLUG \
      --start-beat 0 --beats 16 --steps-per-beat 4 --lead-tracks 1 [--transpose 0]

The JSON holds every note of the segment (for the audio) in steps from the segment start,
plus the lead line the ball follows: the highest note at each onset of the lead tracks.
"""
import argparse
import json
from pathlib import Path

import mido

NAMES = ["C", "C#", "D", "Eb", "E", "F", "F#", "G", "Ab", "A", "Bb", "B"]
HERE = Path(__file__).resolve().parent.parent


def read_notes(path):
    mid = mido.MidiFile(path)
    q = mid.ticks_per_beat
    notes, meta = [], []
    for ti, track in enumerate(mid.tracks):
        t, on = 0, {}
        for msg in track:
            t += msg.time
            if msg.type in ("time_signature", "set_tempo", "key_signature"):
                meta.append((t / q, msg))
            if getattr(msg, "channel", None) == 9:     # General MIDI drums: not pitches
                continue
            if msg.type == "note_on" and msg.velocity > 0:
                on[msg.note] = (t, msg.velocity)
            elif msg.type in ("note_off", "note_on") and msg.note in on:
                start, vel = on.pop(msg.note)
                notes.append((start / q, (t - start) / q, msg.note, ti, vel))
    notes.sort()
    return notes, meta


def name(midi):
    return f"{NAMES[midi % 12]}{midi // 12 - 1}"


def inspect(args):
    notes, meta = read_notes(args.file)
    for beat, msg in meta:
        print(f"meta @{beat:g}: {msg}")
    bpb = next((m.numerator * 4 / m.denominator for _, m in meta if m.type == "time_signature"), 4)
    first, last = (int(x) for x in args.bars.split("-"))
    for bar in range(first, last + 1):
        lo, hi = (bar - 1) * bpb, bar * bpb
        for ti in sorted({n[3] for n in notes}):
            sel = [n for n in notes if lo <= n[0] < hi and n[3] == ti]
            if sel:
                print(f"bar {bar:3d} t{ti}: " + " ".join(f"{n[0] - lo:g}:{name(n[2])}/{n[1]:g}" for n in sel))


def extract(args):
    notes, _ = read_notes(args.file)
    spb = args.steps_per_beat
    lo, hi = args.start_beat, args.start_beat + args.beats
    seg = [n for n in notes if lo - 1e-6 <= n[0] < hi - 1e-6]
    # audio keeps exact (fractional) steps so ornaments sound where written
    out = [[round((start - lo) * spb, 4), round(dur * spb, 3), midi + args.transpose, track, vel]
           for start, dur, midi, track, vel in seg]
    lead_tracks = sorted(int(t) for t in args.lead_tracks.split(","))
    tops, worst = {}, 0.0
    for step, dur, midi, track, _ in out:
        if track in lead_tracks and dur >= args.lead_min_dur * spb:   # skip grace notes
            worst = max(worst, abs(step - round(step)))
            tops[int(round(step))] = max(tops.get(int(round(step)), 0), midi)
    data = {
        "source": Path(args.file).name,
        "start_beat": lo,
        "steps_per_beat": spb,
        "loop_steps": int(round(args.beats * spb)),
        "lead_tracks": lead_tracks,
        "notes": out,
        "lead": sorted([s, m] for s, m in tops.items()),
    }
    dest = HERE / "songs" / "data" / f"{args.slug}.json"
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(data))
    print(f"wrote {dest}: {len(out)} notes, lead {len(data['lead'])}, worst quantize {worst:.3f} step")
    print("lead:", " ".join(f"{s}:{name(m)}" for s, m in data["lead"]))


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("inspect")
    p.add_argument("file")
    p.add_argument("--bars", default="1-8")
    p = sub.add_parser("extract")
    p.add_argument("file")
    p.add_argument("slug")
    p.add_argument("--start-beat", type=float, required=True)
    p.add_argument("--beats", type=float, required=True)
    p.add_argument("--steps-per-beat", type=int, default=4)
    p.add_argument("--lead-tracks", default="1")
    p.add_argument("--transpose", type=int, default=0)
    p.add_argument("--lead-min-dur", type=float, default=0.15, help="beats; shorter lead notes are ornaments")
    args = ap.parse_args()
    inspect(args) if args.cmd == "inspect" else extract(args)


if __name__ == "__main__":
    main()
