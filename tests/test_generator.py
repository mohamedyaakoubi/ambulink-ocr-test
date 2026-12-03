import random
import re

import numpy as np

from ambulink_ocr.matricule import canonical_or_none
from generator.degrade import CONDITIONS, degrade, encode_jpeg
from generator.fake_data import make_record
from generator.layouts import LAYOUTS, render_html


def test_records_are_consistent():
    rng = random.Random(7)
    for lang in ("fr", "ar") * 50:
        rec = make_record(rng, lang)
        # The matricule as printed must parse back to the canonical answer.
        assert canonical_or_none(rec.matricule_shown) == rec.matricule
        assert rec.address_line1 in rec.address and rec.address_line2 in rec.address
        assert rec.truth()["company_name"] == rec.name


def test_every_layout_shows_the_three_answers():
    rng = random.Random(3)
    for lang in ("fr", "ar"):
        for layout in LAYOUTS:
            rec = make_record(rng, lang)
            html, meta = render_html(rec, rng, layout=layout)
            text = re.sub(r"<[^>]+>", "", html)  # what a reader sees, without the markup
            assert meta["layout"] == layout
            assert rec.name in text
            assert rec.address_line1 in text
            assert rec.matricule_shown in text
            assert ('dir="rtl"' in html) == (lang == "ar")


def test_degradation_is_reproducible():
    img = np.full((300, 200, 3), 255, np.uint8)
    for cond in CONDITIONS:
        a = encode_jpeg(degrade(img, cond, np.random.default_rng(1)), cond)
        b = encode_jpeg(degrade(img, cond, np.random.default_rng(1)), cond)
        assert a == b


def test_arabic_number_groups_are_isolated_left_to_right():
    rng = random.Random(5)
    rec = make_record(rng, "ar")
    html, _ = render_html(rec, rng, layout="table")
    amount = rec.capital.split(" دينار")[0]          # e.g. "10 000"
    assert f'<bdi dir="ltr">{amount}</bdi>' in html


def test_decor_flags_are_consistent_and_never_hide_the_answers():
    rng = random.Random(9)
    for lang in ("fr", "ar") * 20:
        rec = make_record(rng, lang)
        html, meta = render_html(rec, rng)
        d = meta["decor"]
        assert not d["stamp_overlaps_text"] or d["stamp"]
        assert rec.name in re.sub(r"<[^>]+>", "", html)
