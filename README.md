# Snowman on His First Beach Job: The Melting Ice Cream Seller

[![make.fun · u-gentle-badger-68-snowman-on-his-first-beach-job-the-68acad10](https://make.fun/badge/u-gentle-badger-68-snowman-on-his-first-beach-job-the-68acad10.svg)](https://make.fun/bounty/u-gentle-badger-68-snowman-on-his-first-beach-job-the-68acad10?utm_source=github&utm_medium=readme&utm_campaign=u-gentle-badger-68-snowman-on-his-first-beach-job-the-68acad10)
[![rank](https://make.fun/badge/u-gentle-badger-68-snowman-on-his-first-beach-job-the-68acad10/chuen4802-rgb/snowman-beach-job-308/rank.svg)](https://make.fun/bounty/u-gentle-badger-68-snowman-on-his-first-beach-job-the-68acad10/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-gentle-badger-68-snowman-on-his-first-beach-job-the-68acad10)
[![reward](https://make.fun/badge/u-gentle-badger-68-snowman-on-his-first-beach-job-the-68acad10/chuen4802-rgb/snowman-beach-job-308/reward.svg)](https://make.fun/bounty/u-gentle-badger-68-snowman-on-his-first-beach-job-the-68acad10?utm_source=github&utm_medium=readme&utm_campaign=u-gentle-badger-68-snowman-on-his-first-beach-job-the-68acad10)

Entry for the make.fun competition **"Snowman on His First Beach Job: The
Melting Ice Cream Seller"** ($2, winner takes all).

A snowman has somehow landed a summer job selling ice cream on the beach.
Paper soda-jerk hat, bow tie, mint apron, name badge — total professional.
Meanwhile he is standing in a puddle of himself, sweating through his
forehead, fanning himself with one twig arm and serving a triple-scoop cone
with the other, wearing the gritted grin of someone determined to pretend
he is absolutely not melting. The sun, for its part, is delighted.

## How it works

`main.py` is a pure-standard-library procedural illustration — no PIL, no
assets, no fonts, no text in the picture. It draws the whole scene
(sky, smug sun, sea, sand, striped ice-cream cart, and the snowman) with
hand-written shape primitives on a 2x supersampled canvas, box-downsamples
for clean anti-aliased edges, and encodes the PNG by hand with
`zlib` + `struct`. Output is deterministic: every run produces the exact
same bytes.

## Run

```sh
python3 main.py
```

Writes a 1024x1024 PNG to `/output/entry.png` (falls back to `./entry.png`
when `/output` is not writable, e.g. for a local preview).

## License

MIT — see `LICENSE`.
