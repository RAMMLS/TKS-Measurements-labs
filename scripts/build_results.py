"""Reproducible processing of original stand exports and recorded panel readings."""
from pathlib import Path
from hashlib import sha256
import json, math
import numpy as np
from scipy import stats
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from process_observations import read_observations, calculate

ROOT = Path(__file__).resolve().parents[1]
SERIES = ['series-01', 'series-02-retry', 'series-03']


def manual_result(mean, sd, n):
    se = sd / math.sqrt(n)
    t = float(stats.t.ppf(.975, n-1))
    eps = t * se
    meter = (.1-.02)*abs(mean)/100 + .02*199.9/100
    theta = 1.1*meter
    ratio = theta/se
    ssum = math.sqrt(meter**2/3 + se**2)
    k = (eps+theta)/(se+meter/math.sqrt(3))
    delta = eps if ratio < .8 else theta if ratio > 8 else k*ssum
    decimals = 1-math.floor(math.log10(delta))
    rounded_delta = round(delta, decimals)
    rounded_mean = round(mean, decimals)
    fmt = lambda v: f'{v:.{decimals}f}'.replace('.', ',')
    return dict(n=n, mean=mean, sd=sd, se=se, t=t, epsilon=eps,
                meter_component=meter, theta=theta, ratio=ratio, K=k, Ssum=ssum,
                delta=delta, relative_percent=100*delta/abs(mean),
                lower=mean-delta, upper=mean+delta,
                result=f'({fmt(rounded_mean)} ± {fmt(rounded_delta)}) мВ',
                decimals=decimals, rounded_mean=rounded_mean, rounded_delta=rounded_delta)


def main():
    out=[]
    plt.rcParams.update({'font.family':'DejaVu Serif', 'font.size':11})
    for idx,name in enumerate(SERIES,1):
        folder=ROOT/'measurements'/name
        panel=json.loads((folder/'panel-values.json').read_text())
        assert panel['normality_not_rejected']
        raw=read_observations(folder/'mass.dat')
        assert len(raw)==panel['n']
        h=np.loadtxt(folder/'hist.dat', converters=lambda s: float(s.replace(',', '.')))
        assert len(h)==panel['r'] and int(h[:,1].sum())==len(raw)
        manual=manual_result(panel['mean_mv'],panel['sd_mv'],len(raw))
        raw_check=calculate(raw,[manual['meter_component']], intervals=panel['r'])
        # Original exporter rounds observations to 0.01 mV. It cannot recover the
        # internal unrounded sample, particularly histogram boundary membership.
        assert abs(raw.mean()-panel['mean_mv']) <= .00505
        assert abs(raw.std(ddof=1)-panel['sd_mv']) <= .0051
        assert abs(manual['se']-panel['se_mv']) <= .000051
        # NI 7.1 reports 2.0009 for df=59; SciPy gives 2.000995378. Preserve
        # this small numerical difference rather than treating the display as exact.
        assert abs(manual['t']-panel['student_t']) <= .0002
        assert abs(manual['epsilon']-panel['epsilon_mv']) <= .00007
        critical=float(stats.chi2.ppf(.95,panel['pearson_df']))
        assert abs(critical-panel['chi2_critical']) <= .000051
        assert panel['chi2'] < critical
        hashes={p.name:sha256(p.read_bytes()).hexdigest() for p in [folder/'mass.dat',folder/'hist.dat',folder/'panel-values.json']}
        item=dict(number=idx,directory=name,panel=panel,manual=manual,
                  observations=raw.tolist(),histogram=h.tolist(),raw_check=raw_check,
                  hashes=hashes,raw_mean_difference=float(raw.mean()-panel['mean_mv']),
                  raw_sd_difference=float(raw.std(ddof=1)-panel['sd_mv']))
        out.append(item)
        fig,ax=plt.subplots(figsize=(7.1,3.3),layout='constrained')
        width=float(np.median(np.diff(h[:,0])))
        ax.bar(h[:,0],h[:,1],width=width*.9,color='white',edgecolor='black',linewidth=.8,label='Частоты из hist.dat')
        x=np.linspace(h[0,0]-width,h[-1,0]+width,400)
        ax.plot(x,len(raw)*width*stats.norm.pdf(x,panel['mean_mv'],panel['sd_mv']),color='#444444',lw=1.5,label='Нормальная модель по СКО ряда')
        ax.set(xlabel='Напряжение, мВ',ylabel='Число наблюдений',title=f'Серия {idx}: n = {len(raw)}; χ² = {panel["chi2"]:.4f}'.replace('.',','))
        ax.legend(fontsize=9,frameon=False);ax.set_ylim(bottom=0);ax.grid(axis='y',alpha=.18)
        fig.savefig(ROOT/f'report/figures/histogram-{idx}.png',dpi=220)
        plt.close(fig)
    (ROOT/'calculations/results.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps([{**x['manual'],'series':x['number']} for x in out],ensure_ascii=False,indent=2))


if __name__=='__main__': main()
