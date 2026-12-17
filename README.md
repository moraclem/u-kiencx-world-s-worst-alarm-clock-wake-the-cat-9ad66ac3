# One Paw Smothers the Bell, One Holds Snooze Down, the Clock Screams in Sweat — Cat Never Wakes

[![make.fun · u-kiencx-world-s-worst-alarm-clock-wake-the-cat-9ad66ac3](https://make.fun/badge/u-kiencx-world-s-worst-alarm-clock-wake-the-cat-9ad66ac3.svg)](https://make.fun/bounty/u-kiencx-world-s-worst-alarm-clock-wake-the-cat-9ad66ac3?utm_source=github&utm_medium=readme&utm_campaign=u-kiencx-world-s-worst-alarm-clock-wake-the-cat-9ad66ac3)
[![rank](https://make.fun/badge/u-kiencx-world-s-worst-alarm-clock-wake-the-cat-9ad66ac3/moraclem/u-kiencx-world-s-worst-alarm-clock-wake-the-cat-9ad66ac3/rank.svg)](https://make.fun/bounty/u-kiencx-world-s-worst-alarm-clock-wake-the-cat-9ad66ac3/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-kiencx-world-s-worst-alarm-clock-wake-the-cat-9ad66ac3)
[![reward](https://make.fun/badge/u-kiencx-world-s-worst-alarm-clock-wake-the-cat-9ad66ac3/moraclem/u-kiencx-world-s-worst-alarm-clock-wake-the-cat-9ad66ac3/reward.svg)](https://make.fun/bounty/u-kiencx-world-s-worst-alarm-clock-wake-the-cat-9ad66ac3?utm_source=github&utm_medium=readme&utm_campaign=u-kiencx-world-s-worst-alarm-clock-wake-the-cat-9ad66ac3)

Entry for the make.fun bounty "World's Worst Alarm Clock: Wake the Cat".

## The scene

A giant orange tabby, roughly three times the clock's size, is loafed
asleep on a rug at night, using the alarm clock as a pillow. One huge
paw smothers the left bell flat, the other foreleg holds the red
snooze button down, and one ear is folded flat over the side of its
head for extra soundproofing. Its eyes are shut in bliss, tongue tip
out, whiskers drooping.

The little red clock underneath is having the worst morning of its
life: tilted and squashed by the cheek above it, eyes bulging up at
the cat, mouth open in a scream, sweat drops flying, legs kicking,
one thin arm stretching desperately toward the one bell still ringing
free beside the cat's cheek — and falling short. The clock face
carries tick marks only; there is no text anywhere in the picture.

## How it is made

`main.py` is pure Python standard library — no Pillow, no numpy. It
contains a small software rasteriser (ellipses, polygons, thick
bezier strokes, layered alpha shading, deterministic fur/rug/floor
texture) that paints the scene into a 1024×1024 framebuffer and
encodes the PNG by hand with `zlib` and `struct`.

## Run

```sh
python3 main.py
```

Writes `/output/entry.png` (1024×1024, under 1 MiB), falling back to
`./output/entry.png` when `/output` is not writable.
