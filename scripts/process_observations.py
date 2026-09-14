"""Independent calculations for exported LR1_3 observations (all voltages in mV).

No observations are generated here. Each input row must contain one measured value.
Instrument error bounds are supplied explicitly from the actual stand settings.
"""
from pathlib import Path
from hashlib import sha256
import argparse
import json
import math
import re
import numpy as np
from scipy import stats


def read_observations(path):
    values = []
    for line_no, line in enumerate(path.read_text(encoding='utf-8-sig').splitlines(), 1):
        line = line.strip()
        if not line:
            continue
        if not re.fullmatch(r'[+-]?\d+(?:[.,]\d*)?(?:[eE][+-]?\d+)?', line):
            raise ValueError(f'{path}:{line_no}: expected one numeric observation per row')
        values.append(float(line.replace(',', '.')))
    a = np.asarray(values, dtype=float)
    if not 50 <= len(a) <= 150 or not np.isfinite(a).all():
        raise ValueError('Lab 1.3 requires 50–150 finite observations')
    if np.std(a, ddof=1) <= 0:
        raise ValueError('The observation series has zero variance')
    return a


def calculate(a, components, probability=0.95, alpha=0.05, intervals=None):
    n = len(a)
    mean = float(np.mean(a))
    sd = float(np.std(a, ddof=1))
    se = sd / math.sqrt(n)
    t = float(stats.t.ppf((1 + probability) / 2, n - 1))
    epsilon = t * se
    # Formula 1.3.7 specifies k=1.1 for P=0.95 only.
    if probability != 0.95:
        raise ValueError('The manual coefficient k=1.1 is defined here only for P=0.95')
    if not components or any(x < 0 or not math.isfinite(x) for x in components):
        raise ValueError('Supply finite, nonnegative systematic component bounds')
    sum_sq = sum(x*x for x in components)
    theta = 1.1 * math.sqrt(sum_sq)
    q = theta / se
    systematic_sd = math.sqrt(sum_sq / 3)
    combined_sd = math.hypot(systematic_sd, se)
    k = (epsilon + theta) / (se + systematic_sd)
    if q < 0.8:
        delta, rule = epsilon, 'random'
    elif q > 8:
        delta, rule = theta, 'systematic'
    else:
        delta, rule = k * combined_sd, 'combined'
    r = intervals or math.ceil(1 + 3.32 * math.log10(n))
    if intervals is None and r % 2 == 0:
        r += 1
    counts, edges = np.histogram(a, bins=r)
    probabilities = np.diff(stats.norm.cdf(edges, loc=mean, scale=sd))
    expected = n * probabilities
    terms = (counts - expected) ** 2 / expected
    chi2 = float(np.sum(terms))
    df = r - 3
    critical = float(stats.chi2.ppf(1 - alpha, df))
    return {
        'units': 'mV', 'n': n, 'mean': mean, 'sd': sd, 'se': se,
        'min': float(a.min()), 'max': float(a.max()),
        'probability': probability, 'student_df': n-1, 'student_t': t,
        'epsilon': epsilon, 'systematic_components': components, 'theta': theta,
        'theta_over_se': q, 'combined_sd': combined_sd, 'combined_k': k,
        'delta': delta, 'combination_rule': rule,
        'interval': [mean-delta, mean+delta],
        'relative_delta_percent': 100*delta/abs(mean) if mean else None,
        'pearson': {'method': 'equal intervals from sample minimum to maximum; formula 1.3.5',
                    'alpha': alpha, 'r': r, 'df': df, 'chi2': chi2,
                    'critical': critical, 'not_rejected': chi2 < critical,
                    'edges': edges.tolist(), 'counts': counts.tolist(),
                    'probabilities': probabilities.tolist(), 'expected': expected.tolist(),
                    'terms': terms.tolist(), 'min_expected': float(expected.min()),
                    'probability_outside_observed_range': float(1-probabilities.sum())}
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    parser.add_argument('--component', action='append', type=float, required=True,
                        help='one systematic component bound in mV; may repeat')
    parser.add_argument('--intervals', type=int, help='actual number of stand histogram intervals')
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    result = calculate(read_observations(args.source), args.component, intervals=args.intervals)
    result['source'] = str(args.source)
    result['source_sha256'] = sha256(args.source.read_bytes()).hexdigest()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n')
    print(f"n={result['n']}, mean={result['mean']:.8g} mV, delta={result['delta']:.8g} mV")


if __name__ == '__main__':
    main()
