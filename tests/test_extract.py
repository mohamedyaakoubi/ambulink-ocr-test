from ambulink_ocr.engines.base import Line, OcrPage
from ambulink_ocr.extract import extract


def L(text, x0, y0, x1, y1, conf=0.95, alt=""):
    return Line(text, conf, (x0, y0, x1, y1), alt)


def test_table_rows_french():
    page = OcrPage([
        L("Raison sociale", 100, 300, 300, 330), L("Ets Ambulances El Ons SUARL", 400, 300, 800, 330),
        L("Adresse du siège", 100, 360, 320, 390), L("130, Rue Abou El Kacem Chebbi", 400, 360, 820, 390),
        L("2100 Gafsa", 400, 400, 560, 430),
        L("Téléphone", 100, 460, 260, 490), L("+216 98 416 584", 400, 460, 640, 490),
        L("Matricule fiscal", 100, 520, 320, 550), L("6042361/S B C/000", 400, 520, 680, 550),
    ], "test", "fr")
    f = extract(page)
    assert f["company_name"].value == "Ets Ambulances El Ons SUARL"
    assert f["address"].value == "130, Rue Abou El Kacem Chebbi, 2100 Gafsa"
    assert f["matricule_fiscal"].value == "6042361/S/B/C/000"
    assert not any(x.needs_review for x in f.values())


def test_label_and_value_on_one_line_with_dotted_leader():
    page = OcrPage([
        L("Nom de l'entreprise ........ Centre Ambulances Ennour SA", 100, 300, 900, 330),
        L("Siège social ...... 19, Rue Habib Bourguiba, 3000 Sfax", 100, 360, 900, 390),
        L("Forme juridique ...... SA", 100, 420, 900, 450),
        L("M.F. : 0200142F/A/M/002", 100, 480, 900, 510),
    ], "test", "fr")
    f = extract(page)
    assert f["company_name"].value == "Centre Ambulances Ennour SA"
    assert f["address"].value == "19, Rue Habib Bourguiba, 3000 Sfax"
    assert f["matricule_fiscal"].value == "0200142/F/A/M/002"


def test_arabic_cards_label_above_value_and_alt_reading_for_matricule():
    # Right-to-left page: labels sit above their values, the matricule is read best by the Latin model.
    page = OcrPage([
        L("اسم المؤسسة", 600, 100, 760, 130), L("مركز البركة للنجدة الطبية ش.ذ.م.م", 300, 140, 760, 180),
        L("الرقم الجباني", 620, 300, 760, 325),  # OCR error in the label: ئ read as ن
        L("3680996170", 450, 330, 760, 360, alt="3680996/V/A/M/000"),
        L("العنوان", 680, 400, 760, 425), L("طريق تونس كلم 10.5", 500, 430, 760, 460),
        L("بنزرت 7000", 600, 465, 760, 495), L("الهاتف", 690, 520, 760, 545),
    ], "test", "ar")
    f = extract(page)
    assert f["company_name"].value == "مركز البركة للنجدة الطبية ش.ذ.م.م"
    assert f["matricule_fiscal"].value == "3680996/V/A/M/000"
    assert f["matricule_fiscal"].source == "label+alt"
    assert f["address"].value == "طريق تونس كلم 10.5، بنزرت 7000"


def test_fallbacks_without_labels_are_flagged_for_review():
    page = OcrPage([
        L("Société Transport Sanitaire Thyna SARL", 100, 100, 700, 150),
        L("random text 7365371/F/A/M/000 more", 100, 300, 700, 330),
    ], "test", "fr")
    f = extract(page)
    assert f["company_name"].value == "Société Transport Sanitaire Thyna SARL"
    assert f["company_name"].needs_review and f["company_name"].source == "fallback"
    assert f["matricule_fiscal"].value == "7365371/F/A/M/000" and f["matricule_fiscal"].source == "pattern"
    assert f["address"].value is None and f["address"].needs_review


def test_low_confidence_is_flagged():
    page = OcrPage([L("Raison sociale", 100, 300, 300, 330), L("Ets Ambu1ances", 400, 300, 800, 330, conf=0.4)],
                   "test", "fr")
    assert extract(page)["company_name"].needs_review


def test_damaged_long_label_beats_exact_short_label():
    # OCR dropped a letter: "التسمية الجتماعية". The short label "التسمية" matches exactly, but the
    # rest of the label must not be taken as the company name.
    page = OcrPage([L("التسمية الجتماعية", 1006, 288, 1134, 310), L("مجمع قرقنة للإسعاف ش.خ.ا", 713, 286, 935, 320)],
                   "test", "ar")
    assert extract(page)["company_name"].value == "مجمع قرقنة للإسعاف ش.خ.ا"


def test_value_level_with_a_side_band_label_belongs_to_the_card_label_above_it():
    # Modern design: the address label in the side band is level with the matricule card's value.
    page = OcrPage([
        L("المعرف الجبائي", 657, 324, 758, 350), L("العنوان", 1132, 355, 1187, 385),
        L("3680996/V/A/M/000", 531, 358, 755, 385),
        L("طريق تونس كلم 10.5", 970, 391, 1181, 433), L("بنزرت 7000", 1037, 431, 1147, 458),
    ], "test", "ar")
    f = extract(page)
    assert f["matricule_fiscal"].value == "3680996/V/A/M/000"
    assert f["address"].value == "طريق تونس كلم 10.5، بنزرت 7000"


def test_word_boxes_of_one_label_are_joined():
    # PaddleOCR returned the Arabic label "الشكل القانوني" as two boxes, right to left.
    from ambulink_ocr.extract import merge_words
    merged = merge_words([L("القانوني", 1307, 443, 1408, 484), L("الشكل", 1402, 442, 1480, 481),
                          L("ش.ذ.م.م", 900, 445, 1000, 480)], rtl=True)
    texts = sorted(m.text for m in merged)
    assert "الشكل القانوني" in texts and "ش.ذ.م.م" in texts and len(merged) == 2


def test_damaged_legal_forms_get_their_official_spelling():
    from ambulink_ocr.extract import normalise_legal_form as n
    assert n("مركز البركة للنجدة الطبية ش ،ذمم") == "مركز البركة للنجدة الطبية ش.ذ.م.م"
    assert n("مجمع قرقنة للإسعاف شخ.ا") == "مجمع قرقنة للإسعاف ش.خ.ا"
    assert n("مؤسسة النور للمساعدة الطبية ش ش، وذمم") == "مؤسسة النور للمساعدة الطبية ش.ش.و.ذ.م.م"
    assert n("Ets Ambulances El Ons SUARL") == "Ets Ambulances El Ons SUARL"
    assert n("مجمع قرقنة لإسعاف شخ") == "مجمع قرقنة لإسعاف شخ"   # letters do not match a form: unchanged


def test_legal_form_list_comes_from_the_law_not_from_the_generator():
    from ambulink_ocr.extract import LEGAL_FORM_SPELLING, normalise_legal_form as n
    # In Arabic, SNC and SP share initials (شم), and so do SCS and SCA (شمب): ambiguous, never rewritten.
    assert "شم" not in LEGAL_FORM_SPELLING and "شمب" not in LEGAL_FORM_SPELLING
    assert n("شركة النور ش م") == "شركة النور ش م"
    # French forms the generator never prints are in the list.
    assert n("Société Ennour S.N.C") == "Société Ennour SNC"
    assert n("شركة النور للمساعدة") == "شركة النور للمساعدة"  # ordinary words are never rewritten


def test_address_continues_past_a_card_label_on_the_far_side():
    # Modern design, right to left: a card label to the LEFT of the address's second line is not its owner.
    page = OcrPage([
        L("العنوان", 1132, 355, 1187, 385), L("طريق تونس كلم 10.5", 970, 391, 1181, 433),
        L("بنزرت 7000", 1037, 431, 1147, 458), L("عدد العاملين", 315, 439, 387, 461),
    ], "test", "ar")
    assert extract(page)["address"].value == "طريق تونس كلم 10.5، بنزرت 7000"


def test_address_stops_at_a_phone_line_and_icons_are_dropped():
    # Modern design: contact block with icons and no labels.
    page = OcrPage([
        L("العنوان", 1472, 462, 1543, 501), L("Q", 1510, 516, 1533, 541, conf=0.55),
        L("طريق تونس كلم 10.5", 1268, 519, 1495, 553), L("بنزرت 7000", 1350, 564, 1494, 596),
        L("+216 71 961 838", 1274, 629, 1492, 657),
    ], "test", "ar")
    assert extract(page)["address"].value == "طريق تونس كلم 10.5، بنزرت 7000"


def test_big_wrapped_name_under_a_small_label():
    # Modern design: small label, big name that wraps; a section heading follows further down.
    page = OcrPage([
        L("Raison sociale", 300, 100, 420, 112, conf=0.9),
        L("Société Assistance Médicale El Wafa", 300, 140, 760, 175),
        L("SUARL", 300, 180, 380, 215),
        L("INFORMATIONS CLÉS", 300, 260, 480, 275),
    ], "test", "fr")
    assert extract(page)["company_name"].value == "Société Assistance Médicale El Wafa SUARL"


def test_row_label_with_its_own_value_does_not_claim_the_next_row():
    # Boxes as PaddleOCR-VL-1.8 gave them on fr_000_clean (E13): table cells as wide as their column, so
    # "Forme juridique" reaches over the value column of the address row just below it.
    page = OcrPage([
        L("Raison sociale", 160, 360, 723, 426), L("Ets Ambulances El Ons SUARL", 863, 360, 1426, 426),
        L("Forme juridique", 160, 428, 723, 494), L("SA SARL SUARL", 863, 428, 1426, 494),
        L("2. COORDONNÉES", 106, 520, 361, 553),
        L("Adresse", 124, 538, 406, 623), L("130, Rue Abou El Kacem Chebbi 2100 Gafsa", 546, 538, 1394, 623),
        L("Tél.", 124, 625, 406, 710), L("+216 98 416 584", 476, 625, 758, 710),
    ], "paddle-vl-1.8", "fr")
    assert extract(page)["address"].value == "130, Rue Abou El Kacem Chebbi 2100 Gafsa"


def test_icon_symbols_before_a_value_are_dropped():
    # PaddleOCR-VL writes the contact icons of the sheets as symbols (E13).
    page = OcrPage([
        L("العنوان", 900, 300, 1000, 330), L("⦿ 74 نهج علي بلهوان، قفصة 2100", 300, 300, 850, 330),
        L("Adresse", 100, 400, 250, 430), L("☎ 99, Rue de Palestine, 2100 Gafsa", 300, 400, 800, 430),
    ], "paddle-vl-1.8", "ar")
    assert extract(page)["address"].value == "74 نهج علي بلهوان، قفصة 2100"
    page.lang = "fr"
    page.lines = page.lines[2:]
    assert extract(page)["address"].value == "99, Rue de Palestine, 2100 Gafsa"


def test_name_ending_with_its_legal_form_does_not_take_the_next_line():
    # Modern design (E13): a section title of the same size sits under the name, here misread by the model.
    page = OcrPage([
        L("الاسم الاجتماعي", 900, 300, 1100, 330),
        L("مؤسسة الشفاء للمساعدة الطبية ش.خ.ا", 300, 340, 1100, 372),
        L("معطيات أساسية", 700, 380, 1100, 412),
    ], "paddle-vl-1.8", "ar")
    assert extract(page)["company_name"].value == "مؤسسة الشفاء للمساعدة الطبية ش.خ.ا"


def test_word_boxes_join_in_reading_order_when_one_word_sits_higher():
    # PaddleOCR on samples/fiche_ar.png: the left word of the label is 5 px higher than the right one,
    # so it came first in top-to-bottom order and the two words were never joined.
    from ambulink_ocr.extract import merge_words
    ar = merge_words([L("المؤسسة", 1317, 377, 1432, 418), L("اسم", 1429, 382, 1480, 414)], rtl=True)
    assert [l.text for l in ar] == ["اسم المؤسسة"]
    fr = merge_words([L("sociale", 205, 300, 300, 330), L("Raison", 100, 305, 200, 330)], rtl=False)
    assert [l.text for l in fr] == ["Raison sociale"]
