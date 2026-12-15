# Piano stairs — video qolipi

Har bir yangi video shu qolip bo'yicha yaratiladi. Qoidadan chetga chiqish faqat
foydalanuvchi aniq aytganda bo'ladi (masalan, Mission Impossible — 4 s).

## 1. Qat'iy qoidalar

1. **Uzunligi aniq 12 s**: 360 kadr, 30 fps, 1080x1920.
2. **Ko'rinmas loop**: oxirgi kadr birinchisiga silliq o'tadi, audio chertmasdan ulanadi.
   YouTube qayta boshlaganini tomoshabin sezmasligi kerak.
3. **Mashhur asarning yalang'och boshini aylantirmang**: tanish ochilish qayta boshlansa,
   loop sezilib qoladi (Moonlight 1–4-taktlar shunday bo'lgan, 5–8 bilan almashtirildi).
   Musiqa davom etayotgandek eshitiladigan bo'lakni tanlang.
4. **Bo'lak oxiri boshiga garmonik olib kelishi kerak**: masalan V → I, D → A, B7 → C#m.
   To'liq kadans bilan tugab, "tamom" degan bo'lak bo'lmasin.
5. **Kuy tanib olinishi kerak**: to'p kuzatadigan lead aynan tinglovchi xirgoyi qiladigan
   ohang bo'lsin. Shubhali bo'lsa, foydalanuvchiga ko'rsatib, so'rang.
6. Mualliflik huquqi: public domain (klassika) birinchi o'rinda. Zamonaviy saundtreklarga
   Content ID da'vo qilishi mumkin; modul docstring'ida `Not public domain.` deb belgilang.

## 2. Vizual qolip (har videoda bir xil, alohida o'zgartirilmaydi)

| Element | Qiymat | Qayerda |
|---|---|---|
| Sahna | koinot foni (yulduzlar + tumanlik), suzib yuruvchi alohida zinalar, bitta markaziy ustun | `build_scene.py` |
| Zina | har nota uchun bitta pog'ona; rangi nota nomiga qarab (`PALETTE_12`), ustida solfej yozuvi (Do, Re#, Si♭…) | `songs/_midi_song.py` |
| To'p | pog'onadan pog'onaga sakraydi; nota takrorlansa yoki uzoq cho'zilsa, joyida sakraydi; ustida "YOUR AD" yozuvi | `build_scene.py`, `assets/ad_label.png` |
| Logo | mushuk (chapan), chap-yuqorida: kengligi 425, x=55, y=225, shaffofligi 50 % | `run.sh` |
| Kamera | to'pga ergashadi (`FOLLOW_OFFSET`), silliqlangan, davriy | `build_scene.py` |
| Ovoz | numpy sintez: piano / strings / flute / guitar / drum, reverb, ~−16 dBFS | `make_audio.py` |

Nota nomlari: diyezli tonalliklarda `SHARPS`, bemolli tonalliklarda `FLATS`. Kerak bo'lsa
`rename={5: "Mi#"}` bilan nomni almashtiring.

## 3. Ish tartibi

### 3.1. Manba topish (yuqoridan pastga, ustuvorlik bo'yicha)

1. Mutopia (PD, CC) — klassika uchun eng toza MIDI.
2. flutetunes.com — faqat melodiya; akkordlar `songs/_accomp.py` bilan qo'shiladi.
3. bitmidi / freemidi / vgmusic / midiworld — saundtreklar va o'yin musiqalari uchun.
4. pianoletternotes.blogspot.com — harfli tab (MIDI topilmasa).

Fayllarni `songs/midi/<slug>.mid` yoki `songs/tabs/<slug>.html` ga saqlang.
`slug` — kichik harflar va `_` (masalan, `river_flows`).

### 3.2. 12 soniyalik bo'lakni tanlash

Loop har doim 360 kadr bo'ladi, shuning uchun tempo bo'lakdagi zarblar soniga bog'liq:

```
tempo (bpm) = zarblar * 5        # 12 s = zarblar * 60 / bpm
16 zarb -> 80 bpm   24 -> 120   32 -> 160   48 -> 240
```

Butun taktlar sig'adigan va asl tempoga eng yaqin bo'lgan zarblar sonini tanlang:
4/4 da 4 yoki 8 takt, 3/4 da 8 yoki 12 takt. Tempo asl tempodan ±20 % dan ko'p farq qilmasin.

```sh
uv run --offline --python 3.12 --with mido tools/midi_tool.py inspect songs/midi/<slug>.mid --bars 1-16
```

### 3.3. Notalarni ajratib olish → `songs/data/<slug>.json`

MIDI uchun:

```sh
uv run --offline --python 3.12 --with mido tools/midi_tool.py extract songs/midi/<slug>.mid <slug> \
    --start-beat <B> --beats <N> --steps-per-beat 4 --lead-tracks <t> [--transpose 0]
```

- `--steps-per-beat`: oddiy holatda 4 (o'n oltitalik), triollar bo'lsa 12 yoki 6.
- `--lead-tracks`: melodiya qaysi trekda ekanini `inspect` chiqishidan aniqlang.
- Chiqqan `lead:` qatorini o'qib, kuy tanib olinishini tekshiring.

Tab uchun:

```sh
python3 -I tools/letter_tab.py songs/tabs/<slug>.html <slug> --cols <a>-<b> \
    --cols-per-step 2 --steps-per-beat 4 [--lead-min 70] [--drop-steps ..] [--pedal-steps 8]
```

### 3.4. Qo'shiq moduli → `songs/<slug>.py`

Docstring'da quyidagilar bo'lsin: muallif, asar, qaysi taktlar, tonallik, bpm, loop nega
silliq ulanishi, manba va litsenziya.

**A. Oddiy (MIDI yoki tab):**

```python
"""Composer, Piece: bars 5-8 in C# minor at 80 bpm; the B7 moves on to C#m, so the loop
sounds like the music going on. Notes: Mutopia #276 (CC BY-SA 2.5)."""
from songs._midi_song import SHARPS, FLATS, build

globals().update(build("<slug>", names=SHARPS, pedal_beats=0.5))
```

**B. Faqat melodiya + akkordlar (flutetunes):**

```python
import json
from pathlib import Path

from songs._accomp import accompaniment
from songs._midi_song import SHARPS, build_data

CHORDS = [(0, "Am"), (4, "E7"), ...]          # (boshlanish zarbi, akkord)
DATA = json.loads((Path(__file__).parent / "data" / "<slug>.json").read_text())
DATA["notes"] += accompaniment(CHORDS, <beats>, DATA["steps_per_beat"], "oompah", velocity=80)
globals().update(build_data(DATA, names=SHARPS))
```

Naqshlar: `oompah` (raqs, marsh), `arpeggio` (lirik), `pizz` (yengil). Kuchli zarbdagi
melodiya notasi akkordga kirmasa, `_accomp.check()` uni ko'rsatadi.

**`build()` sozlamalari:**

| Parametr | Qachon ishlatiladi |
|---|---|
| `pedal_beats=0.5..1.0` | sekin, pedalli asarlar (nokturn, Gymnopédie) |
| `hop_steps=1` | uzluksiz tez notalar oqimi (Minute Waltz) — sakrash past bo'ladi |
| `melody_from_beats=0.5` | melodiya akkompaniment ichida yo'qolib qolsa, uzun notalarni balandroq chaladi |
| `voice="strings"` / `"flute"` / `"guitar"` | asar pianino uchun yozilmagan bo'lsa (Vivaldi, Stairway) |
| `loop_frames=360` | **o'zgartirilmaydi** (faqat foydalanuvchi ruxsat bersa) |

### 3.5. Render

```sh
SONG=<slug> sh run.sh                 # ~10–15 daqiqa; natija: <slug>_stairs.mp4
SKIP_RENDER=1 SONG=<slug> sh run.sh   # faqat audio yoki logo o'zgarganda, kadrlarni qayta render qilmaydi
```

Render paytida Blender GUI'ni Rendered rejimida ochmang (render qulab tushadi). Kerak
bo'lsa, Solid rejimda oching.

### 3.6. Tekshiruv (majburiy)

```sh
uv run --offline --python 3.12 --with numpy --with pillow python -I tools/check_loop.py <slug>
```

`OK` chiqishi shart: 360 kadr, 12.00 s, video choki qo'shni kadrlar orasidagi eng katta
farqdan katta emas, audio choki p99 dan katta emas.

Keyin quloq bilan tekshiring: videoni brauzerdagi `<video loop>` sahifasida 3–4 marta
aylantirib ko'ring (3 marta ulangan mp4 emas — bu foydalanuvchini chalg'itgan). Uchta
savolga javob bering: chok sezilyaptimi? Kuy taniladimi? To'p notaga mos sakrayaptimi?

### 3.7. Navbatga qo'yish → `schedule.json`

```json
{"date": "2027-01-05", "file": "<slug>_stairs.mp4", "name": "<Asl nomi>"}
```

- Sarlavha avtomatik: `piano stairs - <Asl nomi>` (asl nom, inglizcha mashhur shakli).
- Tavsif va teglar bo'sh, kategoriya 22, til en, bolalar uchun emas, "includes paid
  promotion" yoqilgan — bularning hammasi `defaults` da, alohida yozilmaydi.
- Kuniga 1 ta video. Vaqt `slots` dan olinadi (haftalik A/B sinov: 12:15 → 15:15 → 18:15 →
  21:15 → 09:15), so'ng eng yaxshi vaqt doimiy qilinadi.

```sh
uv run --offline --python 3.12 --with google-api-python-client --with google-auth-oauthlib \
    tools/youtube_upload.py schedule
```

Kanalga kuniga ~10 ta yuklash mumkin (`uploadLimitExceeded`); qolganlari ertasi kuni
yuklanadi. `secrets/` ichidagi fayllarni hech qachon ko'rsatmang, commit qilmang.

## 4. Yakuniy checklist

- [ ] Kuy taniladi, lead — xirgoyi qilinadigan ohang
- [ ] Bo'lak asarning yalang'och boshi emas, oxiri boshiga garmonik olib keladi
- [ ] `check_loop.py` → OK (12.00 s, 360 kadr, chok silliq)
- [ ] Loop sahifada quloq bilan tekshirildi
- [ ] Docstring: manba, litsenziya, taktlar, bpm
- [ ] `schedule.json` ga sana va asl nomi bilan qo'shildi
- [ ] PD bo'lmagan kuy `.gitignore` ga qo'shildi, PD bo'lsa README "Credits" yangilandi
- [ ] `STATUS.md` yangilandi (tayyorlar ro'yxati, backlog'dan olib tashlandi)

## 5. Ma'lum muammolar va yechimlar

| Muammo | Yechim |
|---|---|
| Uzun pauzada to'p juda baland sakraydi | `BOUNCE_STEPS`: uzun notada joyida zarb bo'yicha sakraydi (avtomatik) |
| Loop chegarasida birinchi notadan oldin ortiqcha sakrash | `build_tread_list` sakrashlarni loop chegarasi orqali taqsimlaydi (tuzatilgan) |
| MIDI'da baraban kanali notaga aylanadi | `midi_tool.py` 9-kanalni o'tkazib yuboradi |
| Melodiya bas ichida yo'qoladi | `--lead-tracks` ni to'g'rilang yoki tab'da `--lead-min` |
| Mashhur ochilish loop'ni oshkor qiladi | keyingi frazani oling (Moonlight 5–8) |
| Tarmoq yo'q, `uv` yiqiladi | `run.sh` `UV_OFFLINE=1` bilan ishlaydi; qo'lda ham `--offline` |
