"""Calculate Lab 2.1 results and draw the four plots required by the manual."""
from __future__ import annotations

import csv
import json
import math
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "measurements" / "lab-2-1"
OUT = ROOT / "calculations" / "lab-2-1-results.json"
FIG = ROOT / "report" / "figures" / "lab-2-1"
FONT = "/System/Library/Fonts/Supplemental/Arial.ttf"


def allowable_abs(u: float, full_scale: float) -> float:
    """DC voltage limit in volts: ±[0.1 + 0.02(Uk/U−1)] %."""
    return 0.0008 * u + 0.0002 * full_scale


def font(size: int, bold: bool = False):
    path = "/System/Library/Fonts/Supplemental/Arial Bold.ttf" if bold else FONT
    return ImageFont.truetype(path, size)


def plot(path: Path, title: str, x: list[float], series: list[dict],
         x_label: str, y_label: str, *, zero: bool = True):
    scale = 2
    w, h = 1500 * scale, 850 * scale
    margin = (145 * scale, 95 * scale, 65 * scale, 125 * scale)
    left, top, right, bottom = margin
    img = Image.new("RGB", (w, h), "white")
    d = ImageDraw.Draw(img)
    values = [v for s in series for v in s["y"] if math.isfinite(v)]
    ymin, ymax = min(values), max(values)
    if zero:
        ymin, ymax = min(ymin, 0), max(ymax, 0)
    pad = (ymax - ymin) * 0.10 or 1.0
    ymin, ymax = ymin - pad, ymax + pad
    xmin, xmax = min(x), max(x)
    px = lambda v: left + (v - xmin) / (xmax - xmin or 1) * (w - left - right)
    py = lambda v: top + (ymax - v) / (ymax - ymin or 1) * (h - top - bottom)
    grid = (218, 223, 230)
    for i in range(7):
        yy = ymin + i * (ymax - ymin) / 6
        yp = py(yy)
        d.line((left, yp, w - right, yp), fill=grid, width=2)
        label = f"{yy:.3f}" if abs(yy) < 10 else f"{yy:.2f}"
        d.text((left - 18 * scale, yp), label, fill=(65, 70, 78), font=font(18 * scale), anchor="rm")
    for i in range(6):
        xx = xmin + i * (xmax - xmin) / 5
        xp = px(xx)
        d.line((xp, top, xp, h - bottom), fill=grid, width=2)
        d.text((xp, h - bottom + 20 * scale), f"{xx:.2f}", fill=(65, 70, 78), font=font(18 * scale), anchor="ma")
    d.line((left, top, left, h - bottom), fill=(35, 41, 50), width=3)
    d.line((left, h - bottom, w - right, h - bottom), fill=(35, 41, 50), width=3)
    if ymin <= 0 <= ymax:
        d.line((left, py(0), w - right, py(0)), fill=(115, 120, 128), width=3)
    for s in series:
        pts = [(px(a), py(b)) for a, b in zip(x, s["y"]) if math.isfinite(b)]
        d.line(pts, fill=s["color"], width=s.get("width", 5), joint="curve")
        if s.get("points"):
            for p in pts[:: max(1, len(pts)//45)]:
                r = 4 * scale
                d.ellipse((p[0]-r, p[1]-r, p[0]+r, p[1]+r), fill=s["color"])
    d.text((w//2, 30 * scale), title, fill=(22, 28, 37), font=font(27 * scale, True), anchor="ma")
    d.text((w//2, h - 38 * scale), x_label, fill=(38, 44, 52), font=font(21 * scale), anchor="ma")
    d.text((38 * scale, h//2), y_label, fill=(38, 44, 52), font=font(21 * scale), anchor="mm", stroke_width=0)
    lx, ly = left + 20 * scale, top + 18 * scale
    for s in series:
        d.line((lx, ly, lx + 55 * scale, ly), fill=s["color"], width=6)
        d.text((lx + 70 * scale, ly), s["name"], fill=(40, 45, 52), font=font(17 * scale), anchor="lm")
        ly += 30 * scale
    img.resize((1500, 850), Image.Resampling.LANCZOS).save(path, optimize=True)


def circuit(path: Path):
    img = Image.new("RGB", (1500, 520), "white")
    d = ImageDraw.Draw(img)
    boxes = [
        (70, 170, 330, 350, "ППВ", "образцовая мера\nнапряжения"),
        (430, 170, 760, 350, "Цифровой мультиметр", "поверяемый\nвольтметр"),
        (860, 170, 1140, 350, "ЦУУОИИ", "управление и\nсбор данных"),
        (1240, 170, 1440, 350, "ПК", "сохранение\nрезультатов"),
    ]
    for x1, y1, x2, y2, head, sub in boxes:
        d.rounded_rectangle((x1, y1, x2, y2), 18, fill=(239, 244, 250), outline=(43, 95, 138), width=4)
        d.text(((x1+x2)//2, y1+52), head, font=font(27, True), fill=(24, 47, 67), anchor="mm")
        d.multiline_text(((x1+x2)//2, y1+120), sub, font=font(21), fill=(55, 65, 75), anchor="mm", align="center", spacing=5)
    for x1, x2 in [(330, 430), (760, 860), (1140, 1240)]:
        d.line((x1+8, 260, x2-14, 260), fill=(190, 45, 45), width=7)
        d.polygon(((x2-14, 246), (x2-14, 274), (x2, 260)), fill=(190, 45, 45))
    d.text((750, 55), "Схема прямой поверки цифрового вольтметра", font=font(34, True), fill=(24, 47, 67), anchor="ma")
    d.text((250, 420), "Uэт", font=font(22, True), fill=(190, 45, 45), anchor="ma")
    d.text((595, 420), "Uизм", font=font(22, True), fill=(190, 45, 45), anchor="ma")
    img.save(path, optimize=True)


def main():
    FIG.mkdir(parents=True, exist_ok=True)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    rows = list(csv.DictReader((DATA / "automatic-sweep.csv").open(encoding="utf-8")))
    up = [(float(r["reference_V"]), float(r["indication_V"])) for r in rows if r["direction"] == "ascending"]
    down = {float(r["reference_V"]): float(r["indication_V"]) for r in rows if r["direction"] == "descending"}
    auto = []
    for u, yu in up:
        yd = down[u]
        limit = allowable_abs(u, 2.0)
        variation = abs(yu - yd)
        auto.append({
            "reference_V": u, "ascending_V": yu, "descending_V": yd,
            "error_ascending_mV": (yu-u)*1000, "error_descending_mV": (yd-u)*1000,
            "relative_error_ascending_percent": None if u == 0 else (yu-u)/u*100,
            "relative_error_descending_percent": None if u == 0 else (yd-u)/u*100,
            "allowable_abs_mV": limit*1000,
            "allowable_relative_percent": None if u == 0 else limit/u*100,
            "variation_abs_mV": variation*1000,
            "variation_relative_percent": None if u == 0 else variation/u*100,
            "error_pass": abs(yu-u) <= limit and abs(yd-u) <= limit,
            "variation_pass": variation <= limit,
        })
    manual = []
    for r in csv.DictReader((DATA / "manual-sweep.csv").open(encoding="utf-8")):
        u = float(r["reference_mV"])/1000
        yu = float(r["ascending_mV"])/1000
        yd = float(r["descending_mV"])/1000
        limit = allowable_abs(u, 0.2)
        manual.append({
            "reference_mV": u*1000, "ascending_mV": yu*1000, "descending_mV": yd*1000,
            "error_ascending_mV": (yu-u)*1000, "error_descending_mV": (yd-u)*1000,
            "relative_error_ascending_percent": None if u == 0 else (yu-u)/u*100,
            "relative_error_descending_percent": None if u == 0 else (yd-u)/u*100,
            "allowable_abs_mV": limit*1000,
            "variation_abs_mV": abs(yu-yd)*1000,
            "variation_relative_percent": None if u == 0 else abs(yu-yd)/u*100,
            "error_pass": abs(yu-u) <= limit+1e-12 and abs(yd-u) <= limit+1e-12,
            "variation_pass": abs(yu-yd) <= limit+1e-12,
        })
    worst_err = max(
        ((abs(r[k]), r["reference_V"], k, r["allowable_abs_mV"]) for r in auto for k in ("error_ascending_mV", "error_descending_mV")),
        key=lambda z: z[0]/z[3],
    )
    worst_var = max(auto, key=lambda r: r["variation_abs_mV"]/r["allowable_abs_mV"])
    result = {
        "method": "direct measurement against PPV reference",
        "manual": manual,
        "automatic": auto,
        "summary": {
            "automatic_error_failures": sum(not r["error_pass"] for r in auto),
            "automatic_variation_failures": sum(not r["variation_pass"] for r in auto),
            "manual_error_failures": sum(not r["error_pass"] for r in manual),
            "manual_variation_failures": sum(not r["variation_pass"] for r in manual),
            "worst_error_abs_mV": worst_err[0], "worst_error_reference_V": worst_err[1],
            "worst_error_direction": worst_err[2], "worst_error_allowable_mV": worst_err[3],
            "worst_variation_abs_mV": worst_var["variation_abs_mV"],
            "worst_variation_reference_V": worst_var["reference_V"],
            "worst_variation_allowable_mV": worst_var["allowable_abs_mV"],
            "verification_pass": False,
            "conclusion": "Individual errors comply, but indication variation exceeds the permissible band; verification result is negative.",
        },
    }
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2)+"\n", encoding="utf-8")
    xs = [r["reference_V"] for r in auto]
    blue, orange, red, green = (30, 105, 170), (224, 112, 34), (190, 45, 45), (38, 130, 84)
    plot(FIG/"absolute-error.png", "Абсолютная погрешность цифрового вольтметра", xs, [
        {"name":"возрастание", "y":[r["error_ascending_mV"] for r in auto], "color":blue, "points":True},
        {"name":"убывание", "y":[r["error_descending_mV"] for r in auto], "color":orange, "points":True},
        {"name":"+допуск", "y":[r["allowable_abs_mV"] for r in auto], "color":red},
        {"name":"−допуск", "y":[-r["allowable_abs_mV"] for r in auto], "color":red},
    ], "Показание / эталонное напряжение, В", "Δ, мВ")
    nz = auto[1:]; xnz = xs[1:]
    plot(FIG/"relative-error.png", "Относительная погрешность цифрового вольтметра", xnz, [
        {"name":"возрастание", "y":[r["relative_error_ascending_percent"] for r in nz], "color":blue, "points":True},
        {"name":"убывание", "y":[r["relative_error_descending_percent"] for r in nz], "color":orange, "points":True},
        {"name":"+допуск", "y":[r["allowable_relative_percent"] for r in nz], "color":red},
        {"name":"−допуск", "y":[-r["allowable_relative_percent"] for r in nz], "color":red},
    ], "Показание / эталонное напряжение, В", "δ, %")
    plot(FIG/"absolute-variation.png", "Абсолютная вариация показаний", xs, [
        {"name":"вариация", "y":[r["variation_abs_mV"] for r in auto], "color":green, "points":True},
        {"name":"допустимый предел", "y":[r["allowable_abs_mV"] for r in auto], "color":red},
    ], "Показание / эталонное напряжение, В", "b, мВ")
    plot(FIG/"relative-variation.png", "Относительная вариация показаний", xnz, [
        {"name":"вариация", "y":[r["variation_relative_percent"] for r in nz], "color":green, "points":True},
        {"name":"допустимый предел", "y":[r["allowable_relative_percent"] for r in nz], "color":red},
    ], "Показание / эталонное напряжение, В", "b, %")
    circuit(FIG/"measurement-circuit.png")
    print(json.dumps(result["summary"], ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
