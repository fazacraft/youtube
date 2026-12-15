# stairs_youtube_project

YouTube Shorts "piano stairs": to'p koinotdagi suzuvchi rangli zinalardan kuy notalari bo'yicha
sakraydi. Har video aniq 12 s, ko'rinmas loop, 1080x1920, 30 fps.

- Yangi video yaratish: [VIDEO_TEMPLATE.md](VIDEO_TEMPLATE.md) — qoidalar, buyruqlar, checklist.
- Hozirgi holat va navbat: `STATUS.md` (faqat kanal egasining kompyuterida, repo'da yo'q).
- Video tayyor bo'ldi deyish uchun `tools/check_loop.py <slug>` → OK bo'lishi shart.

## Git

Repo public: `github.com/fazacraft/youtube`. Mualliflik huquqi bor kuylar, uchinchi tomon
tab/MIDI fayllari, `STATUS.md`, `schedule.json`, `uploads.json` va `secrets/` lokal qoladi
(`.gitignore`). Yangi PD kuy qo'shilsa, manba va litsenziyasini README "Credits" ga yozing;
PD bo'lmasa, modulini va JSON'ini `.gitignore` ga qo'shing.

## Tokenni tejash

- Ildiz papkada `ls` qilmang: 180+ fayl bor (`*.wav`, `*.blend`, `*.blend1`, `*_stairs.mp4`,
  `frames_<slug>/`). Kerakli faylni nomi bo'yicha oching (`ls songs/`, `ls *_stairs.mp4`).
- `frames_*`, `*.blend`, `*.wav`, `songs/data/*.json`, `songs/tabs/*.html` fayllarini butunlay
  o'qimang; ular katta. Kerak bo'lsa `grep` / `head` yoki `midi_tool.py inspect` dan foydalaning.
- `build_scene.py` (515 qator) ni to'liq o'qimang: quyidagi xaritadan kerakli joyni toping.
- `secrets/` ni hech qachon o'qimang, chiqarmang, commit qilmang.

## Fayl xaritasi

| Fayl | Vazifasi |
|---|---|
| `run.sh` | to'liq quvur: assets → sahna → render → fon → audio → ffmpeg. Logo joyi/o'lchami/shaffofligi shu yerda (`LOGO_*`) |
| `notes.py` | `SONG=<slug>` → `songs/<slug>.py` ni yuklaydi; kadr/vaqt hisoblari (`frame_of`, `exact_seconds`) |
| `build_scene.py` | Blender sahnasi. Yuqoridagi konstantalar: zina o'lchamlari (`TREAD`, `RISE`, `WIDTH`…), `BALL_R`, kamera `FOLLOW_OFFSET`. Funksiyalar: `hop_height` (sakrash balandligi), `build_world` (koinot foni), `build_stairs`, `build_ball`, `ball_material` ("YOUR AD"), `build_camera`, `setup_render` |
| `make_audio.py` | ovoz sintezi: `piano_note`, `strings_note`, `flute_note`, `guitar_note`, `drum`, `hat`; `reverb`; `main` — normalizatsiya va limiter |
| `make_assets.py` | mushuk logotipi (`assets/cat_source.webp` → `cat_logo.png`), to'p yozuvi (`AD_TEXT`) |
| `render_backdrop.py` | koinot fonini bitta kadr qilib render qiladi (`bg/b_0001.png`) |
| `songs/<slug>.py` | bitta kuy: 2–10 qator, `songs/_midi_song.build()` ni chaqiradi |
| `songs/_midi_song.py` | JSON → MELODY, sakrashlar, nota nomlari (`SHARPS`/`FLATS`), ranglar (`PALETTE_12`) |
| `songs/_accomp.py` | faqat melodiyali manbalar uchun akkord akkompanimenti |
| `songs/midi/`, `songs/tabs/`, `songs/data/` | manba MIDI, harfli tablar, ajratilgan notalar (JSON) |
| `tools/midi_tool.py` | `inspect` (MIDI'ni takt bo'yicha) / `extract` (bo'lak → JSON) |
| `tools/letter_tab.py` | pianoletternotes tab → JSON |
| `tools/check_loop.py` | 12 s / 360 kadr / chok tekshiruvi |
| `tools/youtube_upload.py` | `auth`, `whoami`, `upload`, `status <id>`, `schedule` |
| `fonts.py` | macOS shrifti bo'lmasa, `assets/fonts/` dagi ochiq shriftni tanlaydi |
| `schedule.json` | (lokal, namunasi `schedule.example.json`) nashr navbati (sana → fayl → asl nomi) va vaqt slotlari |
| `uploads.json` | YouTube'ga yuklanganlar logi (video_id); `"test": true` yozuvlari hisobga olinmaydi |

## Mavjud videoni tahrirlash

| O'zgarish | Qayerda | Qayta ishga tushirish |
|---|---|---|
| Logo joyi/o'lchami/shaffofligi | `run.sh` `LOGO_*` | `SKIP_RENDER=1 SONG=<slug> sh run.sh` (~1 daq) |
| Ovoz (balandlik, cholg'u, pedal) | `songs/<slug>.py` (`voice`, `pedal_beats`, `melody_from_beats`) yoki `make_audio.py` | `SKIP_RENDER=1 ...` (agar MELODY o'zgarmasa) |
| Kuy bo'lagi, tempo, notalar | `tools/midi_tool.py extract ...` → `songs/data/<slug>.json` | to'liq render: `SONG=<slug> sh run.sh` (~10–15 daq) |
| Zina, to'p, kamera, fon ko'rinishi | `build_scene.py` (barcha videolarga ta'sir qiladi!) | to'liq render |
| To'pdagi yozuv | `make_assets.py` `AD_TEXT` | to'liq render |

Har tahrirdan keyin: `check_loop.py <slug>` → OK. Agar video allaqachon YouTube'ga yuklangan
bo'lsa (`uploads.json`), uni almashtirish API orqali bo'lmaydi: Studio'da o'chirib, qayta
yuklash kerak. Bu ishni foydalanuvchidan so'rab, keyin qiling.

## Ishga tushirish

```sh
SONG=<slug> sh run.sh
uv run --offline --python 3.12 --with numpy --with pillow python -I tools/check_loop.py <slug>
uv run --offline --python 3.12 --with google-api-python-client --with google-auth-oauthlib tools/youtube_upload.py schedule
```
