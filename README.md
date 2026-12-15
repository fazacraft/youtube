# Piano stairs

Generates vertical 12-second videos in which a ball bounces down floating, coloured stairs in
space, one stair per melody note. The last frame flows into the first, so the video loops
without a visible restart. Scene, render, sound and final video are all made by scripts: there
is nothing to click in Blender.

## Requirements

- [Blender](https://www.blender.org/download/) 5.3 (the version this was made and tested with)
- [uv](https://docs.astral.sh/uv/), which downloads Python 3.12 and the packages itself
- [ffmpeg](https://ffmpeg.org/)

All three must be on `PATH`. On macOS: `brew install --cask blender && brew install uv ffmpeg`.
Tested on macOS (Apple silicon) only. On Linux the scripts should work, but Blender's EEVEE
needs a GPU; on Windows run them in a POSIX shell such as Git Bash.

## Make a video

```sh
git clone https://github.com/fazacraft/youtube.git
cd youtube
SONG=fur_elise sh run.sh
```

The result is `fur_elise_stairs.mp4` (1080x1920, 30 fps). A video takes roughly 10 minutes on
an M4 Mac and needs about 0.5 GB for its frames. Check the length and the loop with:

```sh
uv run --python 3.12 --with numpy --with pillow python -I tools/check_loop.py fur_elise
```

`turca` fails that check on purpose: its passage is 8 seconds long.

Available songs: `arabesque1`, `bach_prelude`, `can_can`, `canon`, `entertainer`, `fantaisie`,
`fur_elise`, `gymnopedie`, `hungarian5`, `k545`, `minuet`, `minute_waltz`, `moonlight`,
`mountain_king`, `nocturne92`, `ode_to_joy`, `spring`, `turca`, `vivaldi_winter`.

## Make it yours

- **Background logo:** replace `assets/cat_source.webp` (a picture on a black background);
  position, size and opacity are the `LOGO_*` values in `run.sh`.
- **Text on the ball:** `AD_TEXT` in `make_assets.py`.
- **A new song:** follow [VIDEO_TEMPLATE.md](VIDEO_TEMPLATE.md) (in Uzbek), which has the rules,
  commands and checklist. In short: extract a 12-second passage from a MIDI file with
  `tools/midi_tool.py`, then add a three-line module in `songs/`.
- **With Claude Code:** [CLAUDE.md](CLAUDE.md) is loaded automatically and holds the file map
  and the rules.

## Upload to YouTube (optional)

`tools/youtube_upload.py` uses your own Google Cloud project. Enable the YouTube Data API v3,
create an OAuth client of type "Desktop app", save it as `secrets/client_secret.json`, then copy
`schedule.example.json` to `schedule.json`, edit it and run:

```sh
uv run --python 3.12 --with google-api-python-client --with google-auth-oauthlib tools/youtube_upload.py auth
uv run --python 3.12 --with google-api-python-client --with google-auth-oauthlib tools/youtube_upload.py schedule
```

Scheduled videos become public on their date. Never commit `secrets/`.

## Credits

The compositions are in the public domain. Note data comes from:

- [Mutopia Project](https://www.mutopiaproject.org), public domain: Bach Prelude in C (#5),
  Gymnopédie No. 1 (#37), Minuet in G (#75), Rondo alla Turca (#108), The Entertainer (#263),
  Minute Waltz (#483), Fantaisie-Impromptu (#1693), Arabesque No. 1 (#1777)
- Mutopia Project, Creative Commons, shortened to the looped passage: Moonlight Sonata (#276,
  [CC BY-SA 2.5](https://creativecommons.org/licenses/by-sa/2.5/)); Spring (#301), Sonata K. 545
  (#998) and Nocturne Op. 9 No. 2 (#1590),
  [CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0/). The files for these four in
  `songs/data/` and `songs/midi/` stay under the same licences.
- Melodies of Can-Can, Canon in D, Hungarian Dance No. 5, In the Hall of the Mountain King, Ode
  to Joy and Winter: MIDI files from [flutetunes.com](https://www.flutetunes.com)

Label font: M PLUS Rounded 1c Bold, [SIL Open Font License](assets/fonts/OFL.txt). On macOS the
system's own rounded fonts are used instead.
