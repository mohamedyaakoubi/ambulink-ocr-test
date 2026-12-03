# 0004: Paper and camera damage: Augraphy with mild settings plus own geometry

**Status:** Accepted, 2026-12-03

## Context
The topic is about phone photos. A first own damage step (rotation, blur, noise, perspective, light)
was written from general knowledge, without research. A search for an established way to make document
images look real came after it.

## Decision
Augraphy 8.2.6 (https://github.com/sparkfish/augraphy; paper: ICDAR 2023, arXiv 2208.14558), a library
built to imitate printing, scanning and photocopying damage, does the ink and paper part: ink bleed,
faded ink lines, paper tint and texture, specks, drum lines, a fold, a cast shadow. Our own OpenCV step
keeps the geometry: tilt and lower resolution for scans; desk, perspective, uneven light, blur and a
phone resolution for photos. Every image has a fixed seed.

## Rejected: Augraphy's default pipeline
Tried first. The result was unreadable by a person (kept outside the repo; it was a full page of black
specks and dark bars). A sheet no person can read measures noise, not reading. Rule kept: every damaged
sheet must stay readable by a person; samples are looked at before a measured run.

## Consequences
- Augraphy pulls `opencv-python`, which clashes with the `opencv-contrib-python` PaddleOCR needs:
  only one OpenCV package may stay installed (see `requirements.txt`).
- Synthetic damage is not real damage. Real photos are a separate check (0001).
