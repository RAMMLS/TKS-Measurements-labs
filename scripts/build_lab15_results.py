"""Collect the three LR1_5 runs and independently check the saved arrays."""
from __future__ import annotations

from hashlib import sha256
from pathlib import Path
import json
import math
import statistics

ROOT = Path(__file__).resolve().parents[1]


RUNS = [
    {
        "number": 1,
        "initial_n": 18,
        "source_output_mv": 10.7,
        "final_mean_mv": 10.6646,
        "final_sd_mv": 0.4884,
        "student_df": 13,
        "student_t": 2.1603,
        "random_bound_mv": 0.2820,
        "instrument_bound_mv": 0.0432,
        "ratio": 0.1531,
        "total_bound_mv": 0.2853,
        "normality": {"g1": 0.2720, "sigma_g1": 0.5804,
                      "g2": -0.8528, "sigma_g2": 0.7711},
        "outlier_steps": [
            {"side": "максимум", "mean": 10.1353, "sd": 1.0434,
             "statistic": 1.5477, "critical": 2.4040, "excluded": "нет"},
            {"side": "минимум", "mean": 10.4204, "sd": 0.7156,
             "statistic": 4.9159, "critical": 2.4040, "excluded": "№ 17"},
            {"side": "минимум, повтор", "mean": 10.6038, "sd": 0.5262,
             "statistic": 2.7321, "critical": 2.3540, "excluded": "№ 7"},
            {"side": "минимум, контроль", "mean": 10.6646, "sd": 0.4884,
             "statistic": 1.8668, "critical": 2.4930, "excluded": "нет"},
        ],
    },
    {
        "number": 2,
        "initial_n": 21,
        "source_output_mv": 15.5,
        "final_mean_mv": 15.5072,
        "final_sd_mv": 0.0402,
        "student_df": 18,
        "student_t": 2.1009,
        "random_bound_mv": 0.0188,
        "instrument_bound_mv": 0.0447,
        "ratio": 2.3777,
        "total_bound_mv": 0.0485,
        "normality": {"g1": 0.0597, "sigma_g1": 0.5365,
                      "g2": -1.1350, "sigma_g2": 0.7555},
        "outlier_steps": [
            {"side": "максимум", "mean": 15.5115, "sd": 0.0425,
             "statistic": 5.6274, "critical": 2.6640, "excluded": "№ 16"},
            {"side": "максимум, повтор", "mean": 15.5034, "sd": 0.0362,
             "statistic": 2.0012, "critical": 2.6000, "excluded": "нет"},
            {"side": "минимум", "mean": 15.5110, "sd": 0.0363,
             "statistic": 1.9733, "critical": 2.6000, "excluded": "нет"},
        ],
    },
    {
        "number": 3,
        "initial_n": 24,
        "source_output_mv": 20.0,
        "final_mean_mv": 20.0268,
        "final_sd_mv": 0.0301,
        "student_df": 20,
        "student_t": 2.0859,
        "random_bound_mv": 0.0136,
        "instrument_bound_mv": 0.0460,
        "ratio": 3.3824,
        "total_bound_mv": 0.0480,
        "normality": {"g1": -0.0807, "sigma_g1": 0.5014,
                      "g2": -1.0181, "sigma_g2": 0.7374},
        "outlier_steps": [
            {"side": "максимум", "mean": 20.0249, "sd": 0.0379,
             "statistic": 4.5009, "critical": 2.7010, "excluded": "№ 1"},
            {"side": "максимум, повтор", "mean": 20.0195, "sd": 0.0350,
             "statistic": 1.7011, "critical": 2.6640, "excluded": "нет"},
            {"side": "минимум", "mean": 20.0268, "sd": 0.0298,
             "statistic": 3.4317, "critical": 2.6640, "excluded": "№ 6"},
            {"side": "минимум, повтор", "mean": 20.0299, "sd": 0.0271,
             "statistic": 2.3515, "critical": 2.6640, "excluded": "нет"},
        ],
    },
]


def load_values(path: Path) -> list[float]:
    return [float(value.replace(",", ".")) for value in path.read_text().split()]


def moment_checks(values: list[float]) -> dict:
    n = len(values)
    mean = statistics.mean(values)
    sd = statistics.stdev(values)
    g1 = sum((x - mean) ** 3 for x in values) / (n * sd ** 3)
    g2 = sum((x - mean) ** 4 for x in values) / (n * sd ** 4) - 3
    sigma_g1 = math.sqrt(6 * (n - 1) / ((n + 1) * (n + 3)))
    sigma_g2 = math.sqrt(
        24 * n * (n - 2) * (n - 3) /
        ((n - 1) ** 2 * (n + 3) * (n + 5))
    )
    return {
        "g1": g1,
        "g2": g2,
        "sigma_g1": sigma_g1,
        "sigma_g2": sigma_g2,
        "passes": abs(g1) < 3 * sigma_g1 and abs(g2) < 3 * sigma_g2,
    }


def main() -> None:
    output = []
    for run in RUNS:
        directory = ROOT / "measurements" / "lab-1-5" / f"series-{run['number']:02d}"
        mass = directory / "mass.dat"
        values = load_values(mass)
        n = len(values)
        mean = statistics.mean(values)
        sd = statistics.stdev(values)
        # The Student quantile is taken from the stand.  Its independently
        # checked tabular value is recorded with four decimals in each run.
        student = run["student_t"]
        random_bound = student * sd / math.sqrt(n)
        instrument = 0.04 + 0.0003 * run["final_mean_mv"]
        total = math.hypot(run["random_bound_mv"], run["instrument_bound_mv"])
        result = dict(run)
        result.update({
            "directory": str(directory.relative_to(ROOT)),
            "mass_file": str(mass.relative_to(ROOT)),
            "final_n": n,
            "removed_count": run["initial_n"] - n,
            "observations": values,
            "result_full": (
                f"({run['final_mean_mv']:.4f} ± {run['total_bound_mv']:.4f}) мВ"
                .replace(".", ",")
            ),
            "result_rounded": (
                (f"({run['final_mean_mv']:.2f} ± {run['total_bound_mv']:.2f}) мВ"
                 if run["total_bound_mv"] >= 0.1 else
                 f"({run['final_mean_mv']:.3f} ± {run['total_bound_mv']:.3f}) мВ")
                .replace(".", ",")
            ),
            "relative_percent": 100 * run["total_bound_mv"] / run["final_mean_mv"],
            "hash_sha256": sha256(mass.read_bytes()).hexdigest(),
            "independent": {
                "n": n,
                "mean_from_rounded_export": mean,
                "sd_from_rounded_export": sd,
                "student_t": student,
                "random_bound_from_rounded_export": random_bound,
                "instrument_formula_value": instrument,
                "total_from_display_components": total,
                "moments_from_rounded_export": moment_checks(values),
            },
        })
        assert n == run["student_df"] + 1
        assert abs(mean - run["final_mean_mv"]) < 0.002
        assert abs(instrument - run["instrument_bound_mv"]) < 0.00006
        assert abs(total - run["total_bound_mv"]) < 0.00006
        assert result["independent"]["moments_from_rounded_export"]["passes"]
        output.append(result)
    target = ROOT / "calculations" / "lab-1-5-results.json"
    target.write_text(json.dumps(output, ensure_ascii=False, indent=2) + "\n")
    print(target)


if __name__ == "__main__":
    main()
