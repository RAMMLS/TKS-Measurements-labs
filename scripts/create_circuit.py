"""Draw the measurement circuit described in the lab manual."""
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Circle, Rectangle

ROOT = Path(__file__).resolve().parents[1]
out = ROOT / 'report/figures'
out.mkdir(exist_ok=True)
plt.rcParams.update({'font.family': 'DejaVu Serif', 'font.size': 12})
fig, ax = plt.subplots(figsize=(10, 4.2))
ax.set(xlim=(-.8, 9.6), ylim=(-.55, 4.3), aspect='equal')
ax.axis('off')

def wire(xs, ys):
    ax.plot(xs, ys, color='black', lw=1.5)

def resistor(x, low, high, label):
    ax.add_patch(Rectangle((x-.17,low), .34, high-low, facecolor='white', edgecolor='black', lw=1.5))
    ax.text(x+.28, (low+high)/2, label, va='center')

ax.add_patch(Circle((0, 1.8), .46, facecolor='white', edgecolor='black', lw=1.5))
ax.text(0, 2, '+', ha='center', va='center')
ax.text(0, 1.6, '−', ha='center', va='center')
wire([0,0,3],[2.26,3.7,3.7])
wire([0,0,3,5.4],[1.34,0,0,0])
wire([3,3],[3.7,3.15])
resistor(3,2.45,3.15,'R₁')
wire([3,3],[2.45,1.9])
resistor(3,.65,1.35,'R₂')
wire([3,3],[1.9,1.35])
wire([3,3],[.65,0])
wire([3,5.4,5.4],[1.9,1.9,1.36])
wire([5.4,5.4],[.44,0])
ax.add_patch(Circle((5.4,.9), .46, facecolor='white', edgecolor='black', lw=1.5))
ax.text(5.4,.9,'V',ha='center',va='center',fontsize=16)
ax.plot([3,3],[0,1.9],'o',color='black',ms=4)
ax.text(-.45,3.9,'УИП',ha='left')
ax.text(.65,2.6,'1–15 В',ha='center')
ax.text(3,4.02,'Делитель 1:500',ha='center')
ax.text(5.4,2.22,'2–30 мВ',ha='center')
ax.text(5.4,-.38,'Цифровой\nмультиметр',ha='center',va='top',fontsize=11)
ax.add_patch(Rectangle((7.3,.42),1.7,.95,facecolor='white',edgecolor='black',lw=1.5))
ax.text(8.15,.9,'ЦУОИИ',ha='center',va='center')
ax.annotate('',xy=(7.25,.9),xytext=(5.94,.9),arrowprops={'arrowstyle':'->','linestyle':'--','color':'black','lw':1.2})
ax.text(6.6,1.58,'Ряд\nнаблюдений',ha='center',fontsize=10)
ax.text(8.15,-.05,'Обработка\nи сохранение',ha='center',va='top',fontsize=11)
fig.savefig(out/'measurement-circuit.png',dpi=220,bbox_inches='tight',pad_inches=.15)
fig.savefig(out/'measurement-circuit.svg',bbox_inches='tight',pad_inches=.15)
plt.close(fig)
print(out/'measurement-circuit.png')
