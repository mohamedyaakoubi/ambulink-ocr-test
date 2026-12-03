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
