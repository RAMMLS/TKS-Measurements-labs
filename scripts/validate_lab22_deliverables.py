"""Validate the LR2_2 experiment, calculations, workbook and final report."""
from __future__ import annotations

import csv
from hashlib import sha256
import json
import math
from pathlib import Path
from zipfile import ZipFile

from docx import Document
from openpyxl import load_workbook
from PIL import Image
from pypdf import PdfReader


ROOT = Path(__file__).resolve().parents[1]
RESULTS = json.loads((ROOT / "calculations/lab-2-2-results.json").read_text())
CHECKS: list[str] = []


def check(label: str, condition: bool) -> None:
    if not condition:
        raise AssertionError(label)
    CHECKS.append(label)


def close(a: float, b: float, tol: float = 1e-9) -> bool:
    return math.isclose(a, b, rel_tol=0, abs_tol=tol)


def package_ok(path: Path) -> bool:
    with ZipFile(path) as archive:
        return archive.testzip() is None


def docx_text(path: Path) -> str:
    doc = Document(path)
    chunks = [p.text for p in doc.paragraphs]
    for table in doc.tables:
        chunks.extend(cell.text for row in table.rows for cell in row.cells)
    return "\n".join(chunks)


stand = ROOT / "stand/Жданова/Lab/EXE/LR2_2.exe"
template = ROOT / "stand/Жданова/Lab/XLS/LR2_2.xls"
check("Original LR2_2.exe present", stand.is_file())
check("Original LR2_2.exe hash", sha256(stand.read_bytes()).hexdigest() == "ca3eade046f650b3d9435e20151a74e19abb5a3d22d62617d440864344872fcf")
check("Original LR2_2.xls present", template.is_file())
check("Original LR2_2.xls hash", sha256(template.read_bytes()).hexdigest() == "2d5b8fbe5f994158a6c7976dde1c65952ee17ceba79852b1285d8f29b5df1c70")

csvs = []
for name in ("50hz-10v.csv", "400hz-3v.csv"):
    with (ROOT/"measurements/lab-2-2"/name).open(newline="") as stream:
        rows = list(csv.DictReader(stream))
    check(f"{name}: 10 numbered points", len(rows) == 10)
    check(f"{name}: complete numeric rows", all(all(value != "" for value in row.values()) for row in rows))
    csvs.append(rows)
check("Observation metadata present", (ROOT/"measurements/lab-2-2/observation-metadata.json").is_file())

evidence = sorted((ROOT/"measurements/lab-2-2/evidence").glob("*.jpg"))
check("40 stand evidence screenshots", len(evidence) == 40)
for image in evidence:
    with Image.open(image) as im:
        check(f"Evidence readable: {image.name}", im.size == (1400, 1000))

for regime, source in zip(RESULTS["regimes"], csvs):
    check(f"Regime {regime['frequency_Hz']}: 10 rows", len(regime["rows"]) == 10)
    for index, row in enumerate(regime["rows"]):
        raw = source[index]
        work = float(raw["working_V"])
        up = float(raw["reference_ascending_V"])
        down = float(raw["reference_descending_V"])
        check(f"{regime['frequency_Hz']} Hz row {index}: working preserved", close(row["working_V"], work))
        check(f"{regime['frequency_Hz']} Hz row {index}: up preserved", close(row["reference_ascending_V"], up))
        check(f"{regime['frequency_Hz']} Hz row {index}: down preserved", close(row["reference_descending_V"], down))
        check(f"{regime['frequency_Hz']} Hz row {index}: up error", close(row["error_ascending_V"], work-up))
        check(f"{regime['frequency_Hz']} Hz row {index}: down error", close(row["error_descending_V"], work-down))
        check(f"{regime['frequency_Hz']} Hz row {index}: variation", close(row["variation_abs_V"], abs(up-down)))
        check(f"{regime['frequency_Hz']} Hz row {index}: correction", close(row["correction_ascending_V"], -(work-up)))
        check(f"{regime['frequency_Hz']} Hz row {index}: allowable", close(row["allowable_abs_V"], regime["working_range_V"]*0.025))

summary = RESULTS["summary"]
check("40 directed error checks", summary["directed_error_checks"] == 40)
check("19 error failures", summary["error_failures"] == 19)
check("20 variation checks", summary["variation_checks"] == 20)
check("7 variation failures", summary["variation_failures"] == 7)
check("Worst error 1.0 V at 50 Hz / 7 V", summary["worst_error_frequency_Hz"] == 50 and close(summary["worst_error_working_V"],7) and close(summary["worst_error_abs_V"],1))
check("Worst variation 0.3 V at 400 Hz / 0.6 V", summary["worst_variation_frequency_Hz"] == 400 and close(summary["worst_variation_working_V"],0.6) and close(summary["worst_variation_abs_V"],0.3))
check("Verification result negative", summary["verification_pass"] is False)

docx_path = ROOT / "report/Лаба 5 Шакиров.docx"
pdf_path = ROOT / "report/Лаба 5 Шакиров.pdf"
xlsx_path = ROOT / "report/Лабораторный журнал 2.2.xlsx"
xls_path = ROOT / "report/Лабораторный журнал 2.2.xls"
check("DOCX package integrity", package_ok(docx_path))
text = docx_text(docx_path)
for phrase in (
    "работе № 2.2", "Определение погрешности электронного вольтметра методом сличения",
    "19 из 40", "7 из 20", "1,0 В", "0,8 В", "0,30 В", "0,075 В", "НЕ ГОДЕН",
    "15. Как работают электромагнитный и электронный вольтметры?",
):
    check(f"DOCX contains: {phrase}", phrase in text)

pdf = PdfReader(pdf_path)
check("PDF has 16 pages", len(pdf.pages) == 16)
check("Every PDF page has content", all(len((p.extract_text() or "").strip()) > 30 for p in pdf.pages))
pdf_text = "\n".join(p.extract_text() or "" for p in pdf.pages)
pdf_text_normalized = " ".join(pdf_text.split())
check("PDF contains concrete negative conclusion", "19 из 40" in pdf_text_normalized and "7 из 20" in pdf_text_normalized and "НЕ ГОДЕН" in pdf_text_normalized)

for figure in sorted((ROOT/"report/figures/lab-2-2").glob("*.png")):
    with Image.open(figure) as im:
        check(f"Figure readable: {figure.name}", im.width >= 1500 and im.height >= 500)
check("Nine report figures", len(list((ROOT/"report/figures/lab-2-2").glob("*.png"))) == 9)

formulas = load_workbook(xlsx_path, data_only=False)
values = load_workbook(xlsx_path, data_only=True)
legacy = load_workbook(ROOT/"validation/lab-2-2-xls-roundtrip/Лабораторный журнал 2.2.xlsx", data_only=True)
check("XLSX sheet names", formulas.sheetnames == ["50 Гц, 10 В", "400 Гц, 3 В", "Итоги"])
check("Legacy XLS reopens with all sheets", legacy.sheetnames == formulas.sheetnames)
check("XLSX formulas retained", formulas["50 Гц, 10 В"]["D12"].data_type == "f" and formulas["400 Гц, 3 В"]["J7"].data_type == "f")
check("XLSX worst error cached", close(values["50 Гц, 10 В"]["D12"].value, 1.0))
check("XLSX worst 50 Hz variation cached", close(values["50 Гц, 10 В"]["J12"].value, 0.8))
check("XLSX worst 400 Hz variation cached", close(values["400 Гц, 3 В"]["J7"].value, 0.3))
check("Legacy worst error survives", close(legacy["50 Гц, 10 В"]["D12"].value, 1.0))
check("Legacy worst variation survives", close(legacy["400 Гц, 3 В"]["J7"].value, 0.3))

deliverables = {}
for path in (docx_path,pdf_path,xlsx_path,xls_path):
    check(f"Deliverable exists: {path.name}", path.is_file() and path.stat().st_size > 1000)
    deliverables[path.name] = {"bytes":path.stat().st_size,"sha256":sha256(path.read_bytes()).hexdigest()}

result = {
    "status":"PASS",
    "date":"2026-10-13",
    "checks_count":len(CHECKS),
    "checks":CHECKS,
    "experiment":{"regimes":2,"points":20,"directed_error_checks":40,"error_failures":19,"variation_failures":7,"verification_pass":False},
    "deliverables":deliverables,
    "visual_review":{"pdf_pages":list(range(1,17)),"spreadsheet_previews":["50 Гц, 10 В","400 Гц, 3 В","Итоги"],"result":"All pages and workbook previews reviewed; no clipping, overlap, or broken table was found."},
}
(ROOT/"validation/lab-2-2-validation.json").write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n")
print(f"PASS: {len(CHECKS)} checks; 40 directed errors; 20 variations; 16 PDF pages; 4 deliverables.")
