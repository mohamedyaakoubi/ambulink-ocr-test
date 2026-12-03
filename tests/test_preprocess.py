import numpy as np

from ambulink_ocr import preprocess
from ambulink_ocr.pipeline import load_image


def test_flatten_keeps_the_side_band_of_a_modern_photo():
    # fr_005_photo: modern design photographed on a dark desk. Flattening once kept only the white column.
    img = load_image("data/images/dev/fr_005_photo.jpg")
    out, flattened = preprocess.flatten_page(img)
    if flattened:
        h, w = out.shape[:2]
        assert 1.25 <= h / w <= 1.6, "a flattened page must have the shape of the whole A4 sheet"


def test_dark_band_is_inverted_and_light_page_is_not():
    page = np.full((1123, 794, 3), 255, np.uint8)
    out, share = preprocess.lighten_dark_backgrounds(page)
    assert share == 0.0 and (out == page).all()
    page[:, :250] = (60, 40, 30)          # a dark side band
    out, share = preprocess.lighten_dark_backgrounds(page)
    assert 0.25 < share < 0.4 and out[500, 100].mean() > 150
