from ambulink_ocr.text_norm import cer, clean, compare_key, is_arabic, levenshtein


def test_clean_removes_direction_marks_and_converts_digits():
    assert clean("‎K/A/M/000‏") == "K/A/M/000"
    assert clean("نهج ١٥   صفاقس") == "نهج 15 صفاقس"
    assert clean("شـــركة") == "شركة"


def test_compare_key_ignores_punctuation_case_and_arabic_variants():
    assert compare_key("15, Rue Habib Bourguiba, 3000 Sfax") == compare_key("15 rue habib bourguiba 3000 SFAX")
    assert compare_key("شركة الأمل للإسعاف") == compare_key("شركه الامل للاسعاف")
    assert compare_key("15 نهج الحبيب بورقيبة، صفاقس") == compare_key("15 نهج الحبيب بورقيبة صفاقس")


def test_compare_key_keeps_french_accents():
    assert compare_key("Médicale") != compare_key("Medicale")


def test_cer():
    assert levenshtein("kitten", "sitting") == 3
    assert cer("Sfax", "Sfax") == 0.0
    assert cer("Sfx", "Sfax") == 0.25
    assert cer("anything", "") == 1.0


def test_is_arabic():
    assert is_arabic("شركة النور")
    assert not is_arabic("Société Ennour")
