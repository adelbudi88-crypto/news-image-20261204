# The World in One Day — Friday 4 December 2026

[![make.fun · news-image-20261204](https://make.fun/badge/news-image-20261204.svg)](https://make.fun/bounty/news-image-20261204?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261204)
[![rank](https://make.fun/badge/news-image-20261204/adelbudi88-crypto/news-image-20261204/rank.svg)](https://make.fun/bounty/news-image-20261204/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261204)
[![reward](https://make.fun/badge/news-image-20261204/adelbudi88-crypto/news-image-20261204/reward.svg)](https://make.fun/bounty/news-image-20261204?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261204)

A make.fun news-image entry: one 1024×1024 newspaper front page summing up
the world's news of Friday 4 December 2026, drawn procedurally with
Python + Pillow (bundled DejaVu fonts, no network, no downloaded photos).

## The day in 30 stories

1. **Kim heads home as China state visit ends** — leaves Tianjin by private
   train early Friday; a first state visit to China in 40+ years.
2. **Huang grilled for 3 hours in Senate over China chips** — senators call
   the Nvidia chief a liar; he admits he "should have been more careful".
3. **Gaza storm floods 20,000+ tents** — storm since 2 Dec floods 67 shelter
   sites; about 4,902 families hit.
4. **F1 finale: free practice opens in Abu Dhabi** — FP1/FP2 at Yas Marina.
5. **Chess: Sindarov leads Gukesh 5–3** — Game 9 in Geneva at 15:00 CET.
6. **Brent crude falls to about $93 a barrel** — down 2.2% to $93.18.
7. **UN seeks $2.8bn to fight hunger in the Horn** — Guterres appeals.
8. **Strongest El Niño on record to peak in Dec–Jan** — UN.
9. **Nepal flood toll climbs to 5,366 dead** — August floods.
10. **DOJ summons Nvidia over chip smuggling** — summons served.
11. **Trump backs US military aid for Syria**.
12. **Robot solves Rubik's Cube in 0.0810s** — new world record.
13. **Bad Bunny tops Spotify 2026 with ~20bn streams**.

Plus 17 more in the ALSO list (14–30), a 6-number stat bar, a world map
with pins 1–13, a 6-slot time strip, and a DATE CHECK of stories that are
not 4 December (Buffett and Caine died 1 Dec, Kyiv mall strike 3 Dec,
Çorum quake 3 Dec, UAE left the Sudan Quad 2 Dec, and more).

## How it is built

- `draw.py` renders `entry.png` (1024×1024, ≤1 MiB) from vector shapes and
  text only. A text registry refuses to build if any text leaves the canvas
  or two strings from different groups overlap; a self-check refuses to
  build if the story/region/source counts disagree with the data.
- `main.py` is the entry program: it draws the same page at run time with
  `draw.render()` when Pillow is available, and otherwise copies the
  pre-rendered `entry.png` bundled here. Either path writes byte-identical
  output across runs.
- `fonts/` holds the DejaVu fonts the renderer uses (DejaVu license).

## Verify

```sh
python3 draw.py && sha256sum entry.png
mkdir -p out && MAKEFUN_OUTPUT_DIR=out python3 main.py
```
