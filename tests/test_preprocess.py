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


def test_desk_around_an_unflattened_photo_is_not_inverted():
    photo = np.full((1000, 800, 3), 50, np.uint8)       # dark desk
    photo[100:900, 150:650] = 255                        # the sheet
    photo[100:900, 150:300] = (60, 40, 30)               # its dark side band touches the desk
    _, share = preprocess.lighten_dark_backgrounds(photo, page_found=False)
    assert share == 0.0                                  # nothing inside the sheet that is not desk-connected
    out, share = preprocess.lighten_dark_backgrounds(photo[100:900, 150:650].copy(), page_found=True)
    assert share > 0.2                                    # once the page is found, the band is inverted


def test_band_of_a_clean_render_is_still_inverted_without_a_found_page():
    # A clean render or scan: the image is the page, no page is "found", and there is no desk.
    page = np.full((1123, 794, 3), 255, np.uint8)
    page[:, :250] = (60, 40, 30)
    _, share = preprocess.lighten_dark_backgrounds(page, page_found=False)
    assert share > 0.25


def test_a_page_seen_at_an_angle_is_still_flattened():
    # fr_021_photo: a real A4 page whose shape the camera angle squeezed to 1.242.
    out, flattened = preprocess.flatten_page(load_image("data/images/dev/fr_021_photo.jpg"))
    assert flattened
