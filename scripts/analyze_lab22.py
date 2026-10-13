"""Calculate Lab 2.2 comparison results and draw the figures required by the manual."""
from __future__ import annotations

import csv
import json
import math
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "measurements" / "lab-2-2"
OUT = ROOT / "calculations" / "lab-2-2-results.json"
FIG = ROOT / "report" / "figures" / "lab-2-2"
FONT = "/System/Library/Fonts/Supplemental/Arial.ttf"


def font(size: int, bold: bool = False):
    path = "/System/Library/Fonts/Supplemental/Arial Bold.ttf" if bold else FONT
    return ImageFont.truetype(path, size)


def process(path: Path, frequency: int, working_range: float, reference_range: float):
    limit = 0.025 * working_range
    result = []
    for raw in csv.DictReader(path.open(encoding="utf-8")):
        work = float(raw["working_V"])
        up = float(raw["reference_ascending_V"])
        down = float(raw["reference_descending_V"])
        du, dd = work - up, work - down
        b = abs(up - down)
        result.append({
            "working_V": work,
            "reference_ascending_V": up,
            "reference_descending_V": down,
            "error_ascending_V": du,
            "error_descending_V": dd,
            "relative_error_ascending_percent": du / up * 100 if up else None,
            "relative_error_descending_percent": dd / down * 100 if down else None,
            "correction_ascending_V": -du,
            "correction_descending_V": -dd,
            "allowable_abs_V": limit,
            "actual_to_allowable_ascending": abs(du) / limit,
            "actual_to_allowable_descending": abs(dd) / limit,
            "variation_abs_V": b,
            "variation_relative_percent": b / work * 100,
            "allowable_relative_percent": limit / work * 100,
            "error_pass": abs(du) <= limit + 1e-12 and abs(dd) <= limit + 1e-12,
            "variation_pass": b <= limit + 1e-12,
        })
    return {
        "frequency_Hz": frequency,
        "working_range_V": working_range,
        "reference_range_V": reference_range,
        "working_class_percent": 2.5,
        "reference_class_percent": 0.5,
        "allowable_abs_V": limit,
        "rows": result,
    }


def plot(path: Path, title: str, rows: list[dict], key_up: str, key_down: str | None,
         y_label: str, *, limit_key: str | None = None, positive_only: bool = False):
    w, h = 1600, 900
    left, top, right, bottom = 150, 100, 70, 130
    img = Image.new("RGB", (w, h), "white")
    d = ImageDraw.Draw(img)
    xs = [r["working_V"] for r in rows]
    series = [("возрастание", [r[key_up] for r in rows], (30, 105, 170))]
    if key_down:
        series.append(("убывание", [r[key_down] for r in rows], (224, 112, 34)))
    if limit_key:
        lim = [r[limit_key] for r in rows]
        series.append(("допуск", lim, (190, 45, 45)))
        if not positive_only:
            series.append(("−допуск", [-v for v in lim], (190, 45, 45)))
    vals = [v for _, arr, _ in series for v in arr]
    ymin, ymax = min(vals), max(vals)
    if positive_only:
        ymin = 0
    else:
        ymin, ymax = min(ymin, 0), max(ymax, 0)
    pad = max((ymax - ymin) * 0.12, 1e-6)
    ymax += pad
    if not positive_only:
        ymin -= pad
    xmin, xmax = min(xs), max(xs)
    px = lambda x: left + (x - xmin) / (xmax - xmin) * (w - left - right)
    py = lambda y: top + (ymax - y) / (ymax - ymin) * (h - top - bottom)
    grid = (222, 226, 232)
    for i in range(7):
        y = ymin + i * (ymax - ymin) / 6
        yp = py(y)
        d.line((left, yp, w-right, yp), fill=grid, width=2)
        d.text((left-18, yp), f"{y:.3f}", font=font(25), fill=(60, 65, 72), anchor="rm")
    for i in range(10):
        x = xs[i]
        xp = px(x)
        d.line((xp, top, xp, h-bottom), fill=grid, width=2)
        d.text((xp, h-bottom+20), f"{x:g}", font=font(24), fill=(60, 65, 72), anchor="ma")
    d.line((left, top, left, h-bottom), fill=(30, 36, 44), width=3)
    d.line((left, h-bottom, w-right, h-bottom), fill=(30, 36, 44), width=3)
    if ymin <= 0 <= ymax:
        d.line((left, py(0), w-right, py(0)), fill=(110, 115, 123), width=3)
    for name, values, color in series:
        pts = [(px(x), py(y)) for x, y in zip(xs, values)]
        d.line(pts, fill=color, width=5, joint="curve")
        for x, y in pts:
            d.ellipse((x-6, y-6, x+6, y+6), fill=color)
    d.text((w//2, 38), title, font=font(34, True), fill=(22, 28, 37), anchor="ma")
    d.text((w//2, h-40), "Показание рабочего вольтметра, В", font=font(27), fill=(38, 44, 52), anchor="ma")
    d.text((40, h//2), y_label, font=font(27), fill=(38, 44, 52), anchor="mm")
    x0, y0 = left+20, top+20
    for name, _, color in series:
        d.line((x0, y0, x0+65, y0), fill=color, width=7)
        d.text((x0+80, y0), name, font=font(23), fill=(40, 45, 52), anchor="lm")
        y0 += 38
    img.save(path, optimize=True)


def circuit(path: Path):
    img = Image.new("RGB", (1600, 760), "white")
    d = ImageDraw.Draw(img)
    d.text((800, 45), "Схема сличения электронного и электромагнитного вольтметров",
           font=font(36, True), fill=(25, 46, 66), anchor="ma")
    boxes = [
        (110, 270, 440, 500, "Генератор G", "~U, 50/400 Гц"),
        (650, 125, 1180, 330, "Vраб", "электронный вольтметр\nкласс 2,5"),
        (650, 440, 1180, 645, "Vобр", "электромагнитный вольтметр\nкласс 0,5"),
    ]
    for x1, y1, x2, y2, head, sub in boxes:
        d.rounded_rectangle((x1,y1,x2,y2), 20, fill=(239,244,250), outline=(43,95,138), width=5)
        d.text(((x1+x2)//2,y1+58), head, font=font(32,True), fill=(24,47,67), anchor="ma")
        d.multiline_text(((x1+x2)//2,y1+120), sub, font=font(27), fill=(55,65,75), anchor="ma", align="center", spacing=8)
    # Parallel connection from generator output to both voltmeters.
    red, blue = (190,45,45), (45,85,170)
    d.line((440,330,560,330,560,205,650,205), fill=red, width=8)
    d.line((560,330,560,520,650,520), fill=red, width=8)
    d.line((440,445,600,445,600,280,650,280), fill=blue, width=8)
    d.line((600,445,600,595,650,595), fill=blue, width=8)
    d.ellipse((550,320,570,340), fill=red)
    d.ellipse((590,435,610,455), fill=blue)
    d.text((510,300), "U~", font=font(28,True), fill=red, anchor="ma")
    d.text((1320,375), "Параллельное\nподключение", font=font(28), fill=(45,52,61), anchor="mm", align="center")
    d.line((1180,225,1300,225,1300,545,1180,545), fill=(80,88,98), width=4)
    img.save(path, optimize=True)


def main():
    FIG.mkdir(parents=True, exist_ok=True)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    regimes = [
        process(DATA/"50hz-10v.csv", 50, 10.0, 15.0),
        process(DATA/"400hz-3v.csv", 400, 3.0, [3.0, 15.0]),
    ]
    for r in regimes:
        tag = f"{r['frequency_Hz']}hz-{r['working_range_V']:g}v"
        rows = r["rows"]
        plot(FIG/f"{tag}-absolute-error.png", f"Абсолютная погрешность: {r['frequency_Hz']} Гц, предел {r['working_range_V']:g} В",
             rows, "error_ascending_V", "error_descending_V", "Δ, В", limit_key="allowable_abs_V")
        plot(FIG/f"{tag}-relative-error.png", f"Относительная погрешность: {r['frequency_Hz']} Гц, предел {r['working_range_V']:g} В",
             rows, "relative_error_ascending_percent", "relative_error_descending_percent", "δ, %",
             limit_key="allowable_relative_percent")
        plot(FIG/f"{tag}-absolute-variation.png", f"Абсолютная вариация: {r['frequency_Hz']} Гц, предел {r['working_range_V']:g} В",
             rows, "variation_abs_V", None, "b, В", limit_key="allowable_abs_V", positive_only=True)
        plot(FIG/f"{tag}-relative-variation.png", f"Относительная вариация: {r['frequency_Hz']} Гц, предел {r['working_range_V']:g} В",
             rows, "variation_relative_percent", None, "bδ, %", limit_key="allowable_relative_percent", positive_only=True)
    all_rows = [(r, row) for r in regimes for row in r["rows"]]
    worst_error = max(all_rows, key=lambda rr: max(abs(rr[1]["error_ascending_V"]), abs(rr[1]["error_descending_V"]))/rr[0]["allowable_abs_V"])
    worst_variation = max(all_rows, key=lambda rr: rr[1]["variation_abs_V"]/rr[0]["allowable_abs_V"])
    summary = {
        "directed_error_checks": 40,
        "error_failures": sum(2 - int(abs(row["error_ascending_V"]) <= r["allowable_abs_V"]+1e-12) - int(abs(row["error_descending_V"]) <= r["allowable_abs_V"]+1e-12) for r,row in all_rows),
        "variation_checks": 20,
        "variation_failures": sum(not row["variation_pass"] for _,row in all_rows),
        "worst_error_frequency_Hz": worst_error[0]["frequency_Hz"],
        "worst_error_working_V": worst_error[1]["working_V"],
        "worst_error_abs_V": max(abs(worst_error[1]["error_ascending_V"]), abs(worst_error[1]["error_descending_V"])),
        "worst_error_allowable_V": worst_error[0]["allowable_abs_V"],
        "worst_variation_frequency_Hz": worst_variation[0]["frequency_Hz"],
        "worst_variation_working_V": worst_variation[1]["working_V"],
        "worst_variation_abs_V": worst_variation[1]["variation_abs_V"],
        "worst_variation_allowable_V": worst_variation[0]["allowable_abs_V"],
        "verification_pass": False,
        "conclusion": "The working electronic voltmeter does not comply: errors and indication variation exceed the class 2.5 limits in both regimes."
    }
    OUT.write_text(json.dumps({"method":"comparison with an electromagnetic reference voltmeter", "regimes":regimes, "summary":summary}, ensure_ascii=False, indent=2)+"\n", encoding="utf-8")
    circuit(FIG/"measurement-circuit.png")
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
