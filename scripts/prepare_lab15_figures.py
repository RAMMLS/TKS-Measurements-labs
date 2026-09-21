"""Crop the noVNC margins from the LR1_5 evidence screenshots."""
from pathlib import Path
from PIL import Image


ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "report" / "figures" / "lab-1-5"
OUT.mkdir(parents=True, exist_ok=True)

FILES = {
    "series-1-observations.png": "series-01/01-observations.png",
    "series-1-outlier.png": "series-01/03-min-test-before-exclusion.png",
    "series-1-normality.png": "series-01/07-normality.png",
    "series-1-total.png": "series-01/09-total-bound.png",
    "series-2-observations.png": "series-02/01-observations.png",
    "series-2-outlier.png": "series-02/02-max-test-before-exclusion.png",
    "series-2-normality.png": "series-02/05-normality.png",
    "series-2-random.png": "series-02/06-random-bound.png",
    "series-3-observations.png": "series-03/01-observations.png",
    "series-3-max-outlier.png": "series-03/02-max-test-before-exclusion.png",
    "series-3-min-outlier.png": "series-03/05-min-test-before-exclusion.png",
    "series-3-normality.png": "series-03/07-normality.png",
    "series-3-random.png": "series-03/08-random-bound.png",
}

for target, source in FILES.items():
    image = Image.open(ROOT / "measurements" / "lab-1-5" / source).convert("RGB")
    if image.size != (1280, 900):
        raise ValueError(f"Unexpected screenshot size {image.size}: {source}")
    # Complete LabVIEW window; black noVNC field and desktop panel are excluded.
    cropped = image.crop((180, 84, 1101, 796))
    cropped.save(OUT / target, format="PNG", optimize=True)

print(f"Prepared {len(FILES)} figures in {OUT}")
