"""Arithmetic checks on an analytic sequence, never experimental observations."""
import json
import math
from pathlib import Path
import numpy as np
from process_observations import calculate

a = np.arange(1, 61, dtype=float)
# For integers 1..n: mean=(n+1)/2 and unbiased variance=n(n+1)/12.
r = calculate(a, [1.0])
assert r['n'] == 60
assert math.isclose(r['mean'], 30.5, rel_tol=1e-13)
assert math.isclose(r['sd'], math.sqrt(305), rel_tol=1e-13)
assert math.isclose(r['se'], math.sqrt(61/12), rel_tol=1e-13)
assert r['student_df'] == 59
assert math.isclose(r['student_t'], 2.001, abs_tol=0.0001)
assert math.isclose(r['theta'], 1.1, rel_tol=1e-13)
assert r['combination_rule'] == 'random'
assert sum(r['pearson']['counts']) == 60

state = {
    'kind': 'arithmetic verification on analytic integers 1..60',
    'experimental': False,
    'passed': ['count', 'mean', 'unbiased_sd', 'standard_error',
               'student_quantile', 'systematic_bound', 'histogram_count'],
    'not_verified': ['agreement with actual LR1_3 export', 'stand binning conventions',
                     'actual instrument settings', 'measured results']
}
out = Path(__file__).resolve().parents[1] / 'validation/arithmetic-check.json'
out.write_text(json.dumps(state, ensure_ascii=False, indent=2) + '\n')
print(json.dumps(state, ensure_ascii=False))
