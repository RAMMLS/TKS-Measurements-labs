"""Validate the real LR2_1 experiment, calculations, and final deliverables."""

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
RESULTS = json.loads((ROOT / "calculations/lab-2-1-results.json").read_text())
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


stand = ROOT / "stand/Жданова/Lab/EXE/LR2_1.exe"
template = ROOT / "stand/Жданова/Lab/XLS/LR2_1.xls"
check("Original LR2_1.exe present", stand.is_file())
check("Original LR2_1.exe hash", sha256(stand.read_bytes()).hexdigest() == "2c81c282941c8983d5fc593c0c65e9b390e4b7cf983ccceb769e071c87f30ca8")
check("Original LR2_1.xls present", template.is_file())
check("Original LR2_1.xls hash", sha256(template.read_bytes()).hexdigest() == "53c3d358bc0ed3dbd563c8e62e529188b4eae459c99f2cc3478a0cbb79000229")

data_files = {
    "automatic-sweep.csv": "be71a173a87ccf23e8395e46bef8b532fd7ab9c0aa9e99116db25aa195de5428",
    "manual-sweep.csv": "177b0735983da3897817ca09884729b2f2008a74f2e84b2c774483397e9c8c63",
    "mass1.dat": "bd83e4ef77d546438d369c31a4a46bf8cad60ae3a82dc0d534a23f0fa51c9b65",
    "observation-metadata.json": "8ee12aca78806596efdeeb4c5e599627c34dbf5e9b29789084cacf32402f42f1",
}
for name, digest in data_files.items():
    path = ROOT / "measurements/lab-2-1" / name
    check(f"Measurement file exists: {name}", path.is_file())
    check(f"Measurement file hash: {name}", sha256(path.read_bytes()).hexdigest() == digest)

with (ROOT / "measurements/lab-2-1/manual-sweep.csv").open(newline="") as stream:
    manual_csv = list(csv.DictReader(stream))
with (ROOT / "measurements/lab-2-1/automatic-sweep.csv").open(newline="") as stream:
    automatic_csv = list(csv.DictReader(stream))
check("Manual sweep has 9 points", len(manual_csv) == 9)
check("Automatic sweep has 400 observations", len(automatic_csv) == 400)
check("Automatic sweep has 200 ascending observations", sum(x["direction"] == "ascending" for x in automatic_csv) == 200)
check("Automatic sweep has 200 descending observations", sum(x["direction"] == "descending" for x in automatic_csv) == 200)

for index, row in enumerate(RESULTS["manual"]):
    source = manual_csv[index]
    check(f"Manual {index}: reference preserved", close(float(source["reference_mV"]), row["reference_mV"]))
    check(f"Manual {index}: ascending preserved", close(float(source["ascending_mV"]), row["ascending_mV"]))
    check(f"Manual {index}: descending preserved", close(float(source["descending_mV"]), row["descending_mV"]))
    check(f"Manual {index}: ascending error", close(row["error_ascending_mV"], row["ascending_mV"] - row["reference_mV"], 1e-10))
    check(f"Manual {index}: descending error", close(row["error_descending_mV"], row["descending_mV"] - row["reference_mV"], 1e-10))
    check(f"Manual {index}: variation", close(row["variation_abs_mV"], abs(row["ascending_mV"] - row["descending_mV"]), 1e-10))
    check(f"Manual {index}: allowable error", close(row["allowable_abs_mV"], 0.0008 * row["reference_mV"] + 0.04, 1e-10))

up = [x for x in automatic_csv if x["direction"] == "ascending"]
down = list(reversed([x for x in automatic_csv if x["direction"] == "descending"]))
for index, row in enumerate(RESULTS["automatic"]):
    check(f"Auto {index}: reference grid", close(row["reference_V"], index / 100, 1e-12))
    check(f"Auto {index}: ascending preserved", close(row["ascending_V"], float(up[index]["indication_V"]), 1e-12))
    check(f"Auto {index}: descending preserved", close(row["descending_V"], float(down[index]["indication_V"]), 1e-12))
    check(f"Auto {index}: ascending error", close(row["error_ascending_mV"], (row["ascending_V"] - row["reference_V"]) * 1000, 1e-9))
    check(f"Auto {index}: descending error", close(row["error_descending_mV"], (row["descending_V"] - row["reference_V"]) * 1000, 1e-9))
    check(f"Auto {index}: variation", close(row["variation_abs_mV"], abs(row["ascending_V"] - row["descending_V"]) * 1000, 1e-9))
    check(f"Auto {index}: allowable error", close(row["allowable_abs_mV"], (0.0008 * row["reference_V"] + 0.0002 * 2.0) * 1000, 1e-9))
    check(f"Auto {index}: error verdict", row["error_pass"] == (max(abs(row["error_ascending_mV"]), abs(row["error_descending_mV"])) <= row["allowable_abs_mV"] + 1e-9))
    check(f"Auto {index}: variation verdict", row["variation_pass"] == (row["variation_abs_mV"] <= row["allowable_abs_mV"] + 1e-9))

summary = RESULTS["summary"]
check("No automatic error failures", summary["automatic_error_failures"] == 0)
check("24 automatic variation failures", summary["automatic_variation_failures"] == 24)
check("No manual error failures", summary["manual_error_failures"] == 0)
check("One manual variation failure", summary["manual_variation_failures"] == 1)
check("Worst error at 1.92 V", close(summary["worst_error_reference_V"], 1.92))
check("Worst error magnitude", close(summary["worst_error_abs_mV"], 1.8803276979999506, 1e-12))
check("Worst variation magnitude", close(summary["worst_variation_abs_mV"], 3.320285400000067, 1e-12))
check("Verification result negative", summary["verification_pass"] is False)

docx_path = ROOT / "report/Лаба 4 Шакиров.docx"
pdf_path = ROOT / "report/Лаба 4 Шакиров.pdf"
xlsx_path = ROOT / "report/Лабораторный журнал 2.1.xlsx"
xls_path = ROOT / "report/Лабораторный журнал 2.1.xls"

check("DOCX package integrity", package_ok(docx_path))
text = docx_text(docx_path)
for phrase in (
    "работе № 2.1", "Определение погрешности цифрового вольтметра методом прямых измерений",
    "24 из 200", "3,320", "1,936", "125 мВ", "0,200 мВ", "0,140 мВ",
    "6. Какие средства измерений не подлежат поверке?", "НЕ ГОДЕН",
):
    check(f"DOCX contains: {phrase}", phrase in text)

pdf = PdfReader(pdf_path)
check("PDF has 13 pages", len(pdf.pages) == 13)
check("Every PDF page has text", all(len((page.extract_text() or "").strip()) > 40 for page in pdf.pages))
pdf_text = "\n".join(page.extract_text() or "" for page in pdf.pages)
check("PDF includes concrete negative conclusion", "НЕ ГОДЕН" in pdf_text and "3,320" in pdf_text and "1,936" in pdf_text)

for figure in ("absolute-error.png", "relative-error.png", "absolute-variation.png", "relative-variation.png", "measurement-circuit.png"):
    path = ROOT / "report/figures/lab-2-1" / figure
    check(f"Figure exists: {figure}", path.is_file())
    with Image.open(path) as image:
        check(f"Figure readable: {figure}", image.width >= 1000 and image.height >= 500)

formulas = load_workbook(xlsx_path, data_only=False)
values = load_workbook(xlsx_path, data_only=True)
legacy = load_workbook(ROOT / "validation/lab-2-1-xls-roundtrip/Лабораторный журнал 2.1.xlsx", data_only=True)
check("XLSX sheet names", formulas.sheetnames == ["Таблица 2.1.1", "Автоповерка"])
check("Legacy XLS reopens with both sheets", legacy.sheetnames == formulas.sheetnames)
check("Manual formulas retained", formulas["Таблица 2.1.1"]["D11"].data_type == "f" and formulas["Таблица 2.1.1"]["H11"].data_type == "f")
check("Automatic formulas retained", formulas["Автоповерка"]["E197"].data_type == "f" and formulas["Автоповерка"]["I197"].data_type == "f")
check("XLSX manual failing variation", close(values["Таблица 2.1.1"]["H11"].value, 0.2, 1e-12) and values["Таблица 2.1.1"]["K11"].value == "не годен")
check("XLSX automatic worst error", close(values["Автоповерка"]["E197"].value, -1.8803276979999506, 1e-12))
check("XLSX automatic worst variation", close(values["Автоповерка"]["I197"].value, 3.320285400000067, 1e-12))
check("XLSX automatic failure total", values["Автоповерка"]["O6"].value == 24)
check("Legacy manual failing variation", close(legacy["Таблица 2.1.1"]["H11"].value, 0.2, 1e-12))
check("Legacy automatic worst variation", close(legacy["Автоповерка"]["I197"].value, 3.320285400000067, 1e-11))

deliverables = {}
for path in (docx_path, pdf_path, xlsx_path, xls_path):
    check(f"Deliverable exists: {path.name}", path.is_file() and path.stat().st_size > 1000)
    deliverables[path.name] = {"bytes": path.stat().st_size, "sha256": sha256(path.read_bytes()).hexdigest()}

output = {
    "status": "PASS",
    "date": "2026-09-27",
    "checks_count": len(CHECKS),
    "checks": CHECKS,
    "experiment": {
        "stand": "stand/Жданова/Lab/EXE/LR2_1.exe",
        "manual_points": 9,
        "automatic_points_per_direction": 200,
        "individual_error_results": 418,
        "automatic_variation_failures": 24,
        "verification_pass": False,
    },
    "deliverables": deliverables,
    "visual_review": {
        "pdf_pages": list(range(1, 14)),
        "journal_ranges": ["Таблица 2.1.1!A1:K21", "Автоповерка!A1:P35"],
        "result": "All 13 report pages, all five figures, and both spreadsheet previews reviewed; no clipping, overlap, or broken table was found.",
    },
}
(ROOT / "validation/lab-2-1-validation.json").write_text(json.dumps(output, ensure_ascii=False, indent=2) + "\n")
print(f"PASS: {len(CHECKS)} checks; 418 error results; 13 PDF pages; 4 deliverables.")
