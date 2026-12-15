"""Convert a pianoletternotes.blogspot.com tab page into songs/data/<slug>.json.

  python3 tools/letter_tab.py PAGE.html SLUG --cols 640-768 --cols-per-step 2 \
      [--lead-min 70] [--drop-steps 6] [--pedal-steps 8]

Tab format: 'RH:'/'LH:' then lines like '5|d-g-a-A---|' where the digit is the octave,
lowercase is natural, uppercase is sharp, and columns are time. Blocks (RH lines then LH
lines) follow each other in time. Rhythm in these tabs is only approximate, so pick a
stretch whose column count fits whole bars. The lead (what the ball follows) is the top
RH note at each onset at or above --lead-min; every note rings until the next
--pedal-steps boundary (one harmony per half bar, sustain pedal).
"""
import argparse
import html
import json
import re
from pathlib import Path

PC = {"c": 0, "d": 2, "e": 4, "f": 5, "g": 7, "a": 9, "b": 11}
HERE = Path(__file__).resolve().parent.parent


def parse(page):
    raw = Path(page).read_text(encoding="utf-8", errors="ignore")
    text = re.sub(r"<br\s*/?>", "\n", raw)
    text = html.unescape(re.sub(r"<[^>]+>", "\n", text))
    # some pages have no 'RH:'/'LH:' labels: then blocks are separated by 2+ blank lines
    # and every line of a block sounds together (all treated as right hand)
    unlabeled = "RH:" not in [l.strip() for l in text.splitlines()]
    if unlabeled:
        text = html.unescape(re.sub(r"<br\s*/?>", "\n", re.sub(r"<(?!br)[^>]*>", "", raw)))
    blocks, cur, hand, last, blanks = [], [], ("RH" if unlabeled else None), None, 0
    for line in (l.strip() for l in text.splitlines()):
        if unlabeled and line == "":
            blanks += 1
            if blanks >= 2 and cur:
                blocks.append(cur)
                cur = []
            continue
        blanks = 0
        if line in ("RH:", "LH:"):
            hand = line[:2]
            continue
        m = re.match(r"^(\d)\|([-a-gA-G]+)\|?$", line)
        if not m or hand is None:
            continue
        if not unlabeled and hand == "RH" and last == "LH" and cur:
            blocks.append(cur)
            cur = []
        cur.append((hand, int(m.group(1)), m.group(2)))
        last = hand
    if cur:
        blocks.append(cur)
    notes, offset = [], 0
    for block in blocks:
        for hand, octave, s in block:
            for col, ch in enumerate(s):
                if ch != "-":
                    midi = 12 * (octave + 1) + PC[ch.lower()] + (1 if ch.isupper() else 0)
                    notes.append((offset + col, midi, hand))
        offset += max(len(s) for _, _, s in block)
    return sorted(notes)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("page")
    ap.add_argument("slug")
    ap.add_argument("--cols", required=True, help="start-end column range (end exclusive)")
    ap.add_argument("--cols-per-step", type=int, default=2)
    ap.add_argument("--steps-per-beat", type=int, default=4)
    ap.add_argument("--lead-min", type=int, default=0)
    ap.add_argument("--drop-steps", default="", help="comma list of steps to leave out of the lead")
    ap.add_argument("--pedal-steps", type=int, default=8)
    args = ap.parse_args()
    lo, hi = (int(x) for x in args.cols.split("-"))
    cps = args.cols_per_step
    loop_steps = (hi - lo) // cps
    drop = {int(s) for s in args.drop_steps.split(",") if s}
    out, tops = [], {}
    for col, midi, hand in parse(args.page):
        if not lo <= col < hi:
            continue
        step = round((col - lo) / cps)
        release = (step // args.pedal_steps + 1) * args.pedal_steps
        track = 1 if hand == "RH" else 2
        out.append([step, release - step, midi, track, 90])
        if track == 1 and midi >= args.lead_min and step not in drop:
            tops[step] = max(tops.get(step, 0), midi)
    data = {
        "source": Path(args.page).name, "cols": [lo, hi],
        "steps_per_beat": args.steps_per_beat, "loop_steps": loop_steps,
        "lead_tracks": [1], "notes": out, "lead": sorted([s, m] for s, m in tops.items()),
    }
    dest = HERE / "songs" / "data" / f"{args.slug}.json"
    dest.write_text(json.dumps(data))
    names = ["C", "C#", "D", "Eb", "E", "F", "F#", "G", "Ab", "A", "Bb", "B"]
    print(f"wrote {dest}: {len(out)} notes, {loop_steps} steps, lead {len(data['lead'])}")
    print("lead:", " ".join(f"{s}:{names[m % 12]}{m // 12 - 1}" for s, m in data["lead"]))


if __name__ == "__main__":
    main()
