from types import SimpleNamespace as B

from ambulink_ocr.engines.base import OcrPage
from ambulink_ocr.engines.paddle_vl import blocks_to_lines
from ambulink_ocr.extract import extract


def test_arabic_table_cells_become_label_and_value_on_one_row():
    # The shape PaddleOCR-VL returned on the Arabic showcase sheet (experiment E07).
    blocks = [
        B(label="table", bbox=[89, 296, 1498, 499], content=(
            '<table><tr><td colspan="2">.1. هوية المؤسسة</td></tr>'
            '<tr><td>شركة قرقنة للخدمات الصحية ش.ش.و.ذ.م.م</td><td>اسم المؤسسة</td></tr></table>')),
        B(label="table", bbox=[89, 533, 1498, 876], content=(
            '<table><tr><td>166 نهج أبو القاسم الشابي<br>تونس 1000</td><td>العنوان</td></tr>'
            '<tr><td>0686589/V P M/000</td><td>المطابقة الجبائية</td></tr></table>')),
    ]
    page = OcrPage(blocks_to_lines(blocks), "paddle-vl", "ar")
    f = extract(page)
    assert f["company_name"].value == "شركة قرقنة للخدمات الصحية ش.ش.و.ذ.م.م"
    assert f["address"].value == "166 نهج أبو القاسم الشابي، تونس 1000"
    assert f["matricule_fiscal"].value == "0686589/V/P/M/000"


def test_engine_names_pin_their_model_version(monkeypatch):
    # PaddleOCR 3.8 made v1.8 its default: "paddle-vl" must keep meaning 1.6, the model of E07 and E09.
    from ambulink_ocr.engines import get_engine
    from ambulink_ocr.engines.paddle_vl import server_url

    assert get_engine("paddle-vl").version == "v1.6"
    assert get_engine("paddle-vl-1.8").version == "v1.8"
    monkeypatch.setenv("AMBULINK_VL_SERVER", "http://127.0.0.1:9999/v1")
    assert server_url() == "http://127.0.0.1:9999/v1"


def test_text_written_as_a_formula_is_unwrapped():
    blocks = [B(label="text", bbox=[100, 100, 900, 140], content=r"$$ \text{مؤسسة النور للمساعدة الطبية ش.ش.و.ذ.م.م} $$")]
    assert "\\" in blocks[0].content  # a real backslash, not a tab
    assert blocks_to_lines(blocks)[0].text == "مؤسسة النور للمساعدة الطبية ش.ش.و.ذ.م.م"


def test_routed_engine_sends_each_language_to_its_engine(monkeypatch):
    from ambulink_ocr.engines import get_engine
    from ambulink_ocr.engines.base import OcrPage as Page

    eng = get_engine("routed")
    for lang, sub in eng.engines.items():
        monkeypatch.setattr(sub, "read", lambda image, lg, _n=sub.name: Page([], _n, lg))
    assert eng.read(None, "fr").engine == "paddle"
    assert eng.read(None, "ar").engine == "paddle-vl-1.8"
