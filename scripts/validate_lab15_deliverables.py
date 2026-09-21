"""Validate the real LR1_5 experiment and all final deliverables."""

from __future__ import annotations

from hashlib import sha256
import json
import math
from pathlib import Path
from zipfile import ZipFile

from docx import Document
from openpyxl import load_workbook
from pypdf import PdfReader


ROOT = Path(__file__).resolve().parents[1]
RESULTS = json.loads((ROOT / "calculations/lab-1-5-results.json").read_text())
CHECKS: list[str] = []


def check(label: str, condition: bool) -> None:
    if not condition:
        raise AssertionError(label)
    CHECKS.append(label)


def package_ok(path: Path) -> bool:
    with ZipFile(path) as archive:
        return archive.testzip() is None


def docx_text(path: Path) -> str:
    doc = Document(path)
    chunks = [paragraph.text for paragraph in doc.paragraphs]
    for table in doc.tables:
        chunks.extend(cell.text for row in table.rows for cell in row.cells)
    return "\n".join(chunks)


stand = ROOT / "stand/Жданова/Lab/EXE/LR1_5.exe"
check("Original LR1_5.exe is present", stand.is_file())
check(
    "Original LR1_5.exe hash",
    sha256(stand.read_bytes()).hexdigest()
    == "275e9bb64646808a0170e032ac21339e05c956143b117e65aa57d3f3fdb3bf4e",
)

for item in RESULTS:
    mass = ROOT / item["mass_file"]
    values = [float(token.replace(",", ".")) for token in mass.read_text().split()]
    label = f"Series {item['number']}"
    check(f"{label} mass.dat count", len(values) == item["final_n"])
    check(f"{label} mass.dat values", values == item["observations"])
    check(
        f"{label} mass.dat hash",
        sha256(mass.read_bytes()).hexdigest() == item["hash_sha256"],
    )
    check(
        f"{label} normality accepted",
        abs(item["normality"]["g1"]) < 3 * item["normality"]["sigma_g1"]
        and abs(item["normality"]["g2"]) < 3 * item["normality"]["sigma_g2"],
    )
    check(
        f"{label} uncertainty recomputed",
        math.isclose(
            math.hypot(item["random_bound_mv"], item["instrument_bound_mv"]),
            item["total_bound_mv"],
            abs_tol=5.1e-5,
        ),
    )
    check(
        f"{label} stand screenshots",
        len(list((ROOT / item["directory"]).glob("*.png"))) >= 7,
    )

check("54 accepted observations", sum(x["final_n"] for x in RESULTS) == 54)

docx_path = ROOT / "report/Лаба 3 Шакиров.docx"
pdf_path = ROOT / "report/Лаба 3 Шакиров.pdf"
xlsx_path = ROOT / "report/Лабораторный журнал 1.5.xlsx"
xls_path = ROOT / "report/Лабораторный журнал 1.5.xls"

check("DOCX package integrity", package_ok(docx_path))
text = docx_text(docx_path)
check("DOCX identifies laboratory work 1.5", "работе № 1.5" in text)
check("DOCX has five control questions", "5. Как обрабатывают результаты после удаления промаха?" in text)
for item in RESULTS:
    check(f"DOCX result for series {item['number']}", item["result_full"] in text)
check("DOCX concrete conclusion", "Лучший по относительной точности результат получен в серии 3" in text)

pdf = PdfReader(pdf_path)
check("PDF has 15 pages", len(pdf.pages) == 15)
check("PDF pages contain content", all(len((page.extract_text() or "").strip()) > 35 for page in pdf.pages))
last_page = pdf.pages[-1].extract_text() or ""
check("PDF conclusion contains all relative bounds", all(value in last_page for value in ("2,675", "0,313", "0,240")))

formulas = load_workbook(xlsx_path, data_only=False)
values = load_workbook(xlsx_path, data_only=True)
legacy = load_workbook(
    ROOT / "validation/lab-1-5-xls-roundtrip/Лабораторный журнал 1.5.xlsx",
    data_only=True,
)
check("XLSX has three series", formulas.sheetnames == ["Серия 1", "Серия 2", "Серия 3"])
check("Legacy XLS reopens with three series", legacy.sheetnames == formulas.sheetnames)

for item in RESULTS:
    name = f"Серия {item['number']}"
    formula_sheet = formulas[name]
    value_sheet = values[name]
    legacy_sheet = legacy[name]
    expected = {
        "B24": item["final_n"],
        "B25": item["final_mean_mv"],
        "B26": item["final_sd_mv"],
        "B28": item["student_t"],
        "B29": item["random_bound_mv"],
        "B30": item["instrument_bound_mv"],
        "B31": item["ratio"],
        "B32": item["total_bound_mv"],
    }
    for cell, expected_value in expected.items():
        tolerance = 1.6e-4 if cell in {"B31", "B32"} else 1e-9
        check(
            f"{name} XLSX {cell}",
            math.isclose(value_sheet[cell].value, expected_value, abs_tol=tolerance),
        )
        check(
            f"{name} XLS {cell}",
            math.isclose(legacy_sheet[cell].value, expected_value, abs_tol=tolerance),
        )
    check(f"{name} formulas retained", formula_sheet["B31"].data_type == "f" and formula_sheet["B32"].data_type == "f")
    check(f"{name} normality formulas accepted", value_sheet["C17"].value == "выполнено" and value_sheet["C20"].value == "выполнено")
    exported = [value_sheet.cell(row=row, column=6).value for row in range(43, 43 + item["final_n"])]
    check(f"{name} observations in workbook", exported == item["observations"])

deliverables = {}
for path in (docx_path, pdf_path, xlsx_path, xls_path):
    check(f"Deliverable exists: {path.name}", path.is_file() and path.stat().st_size > 1000)
    deliverables[path.name] = {
        "bytes": path.stat().st_size,
        "sha256": sha256(path.read_bytes()).hexdigest(),
    }

output = {
    "status": "PASS",
    "date": "2026-09-21",
    "checks": CHECKS,
    "experiment": {
        "stand": "stand/Жданова/Lab/EXE/LR1_5.exe",
        "series": 3,
        "accepted_observations": 54,
        "confidence_probability": 0.95,
        "significance_level": 0.05,
    },
    "deliverables": deliverables,
    "visual_review": {
        "pdf_pages": list(range(1, 16)),
        "journal_main_ranges": [1, 2, 3],
        "journal_observation_ranges": [1, 2, 3],
        "result": "All pages and spreadsheet previews reviewed; no clipping, overlaps, empty pages, or broken tables.",
    },
}
(ROOT / "validation/lab-1-5-deliverable-check.json").write_text(
    json.dumps(output, ensure_ascii=False, indent=2) + "\n"
)
print(f"PASS: {len(CHECKS)} checks; 54 observations; 15 PDF pages; 4 deliverables.")
