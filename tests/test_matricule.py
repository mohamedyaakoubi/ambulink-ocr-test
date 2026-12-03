import pytest

from ambulink_ocr.matricule import Matricule, canonical_or_none, parse

TRUTH = "1234567/K/A/M/000"


@pytest.mark.parametrize("text", [
    "1234567/K/A/M/000",
    "Matricule fiscal : 1234567/K/A/M/000",
    "MF: 1234567 K A M 000",
    "1234567K/A/M/000",
    "1234567KAM000",
    "1234567 / K / A / M / 000",
    "١٢٣٤٥٦٧/K/A/M/٠٠٠",                     # Arabic-Indic digits
    "المعرف الجبائي: K/A/M/000/1234567",     # how an Arabic line displays it (bidi)
    "000/M/A/K/1234567",                      # full right-to-left reversal
    "1234567/K/A/M/0O0",                      # O read in place of one 0
    "KA M/000/1234567",                       # OCRia output: one separator lost
])
def test_parse_finds_the_matricule(text):
    assert canonical_or_none(text) == TRUTH


@pytest.mark.parametrize("text", [
    "4///1/1/000/1234567|",       # real Tesseract output with the Arabic model alone: letters lost
    "Tél : 74 123 456",
    "RNE : 1234567B",
    "1234567/I/A/M/000",          # key letter I is never used
    "1234567/K/X/M/000",          # X is not a VAT code
    "1234567/K/A/M/OOO",          # no real digit left in the branch: refused on purpose
    "",
])
def test_parse_refuses_what_is_not_a_full_matricule(text):
    assert parse(text) is None


def test_format_check():
    assert Matricule("1234567", "K", "A", "M", "000").format_ok
    assert not Matricule("123456", "K", "A", "M", "000").format_ok
    assert not Matricule("1234567", "O", "A", "M", "000").format_ok


def test_matricule_among_other_numbers():
    text = "Tél 74 220 330  MF 0456789/H/P/M/001  RNE 1712345X  CP 3000"
    assert canonical_or_none(text) == "0456789/H/P/M/001"
