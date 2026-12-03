from eval.error_split import classify


def lines(*texts):
    return [{"text": t, "alt": ""} for t in texts]


def test_value_read_whole_but_not_taken_is_an_extractor_error():
    assert classify("company_name", "Ets El Baraka SARL", False, lines("Raison sociale", "Ets El Baraka SARL")) == "extractor"


def test_address_split_over_two_lines_counts_as_read():
    got = lines("166 نهج أبو القاسم الشابي", "تونس 1000")
    assert classify("address", "166 نهج أبو القاسم الشابي، تونس 1000", False, got) == "extractor"


def test_words_read_in_another_order_is_an_assembly_error():
    got = lines("تونس 1000", "الهاتف", "166 نهج أبو القاسم الشابي")
    assert classify("address", "166 نهج أبو القاسم الشابي، تونس 1000", False, got) == "assembly"


def test_misread_word_is_a_reader_error():
    got = lines("74 نهج علي بلهوان", "قصة 2100")
    assert classify("address", "74 نهج علي بلهوان، قفصة 2100", False, got) == "reader"


def test_matricule_present_in_the_lines_is_an_extractor_error():
    assert classify("matricule_fiscal", "0686589/V/P/M/000", False, lines("0686589/V P M/000")) == "extractor"
    assert classify("matricule_fiscal", "0686589/V/P/M/000", False, lines("0686580/V P M/000")) == "reader"


def test_right_fields_stay_right():
    assert classify("address", "x", True, []) == "right"
