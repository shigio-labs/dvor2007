# Sheet 2 of the game map: the whole game on one sheet - the hero's town, the flight, the nameless city,
# and the strip of the 13 locations with the way from each one to the next.
#   python -I map_world.py      -> codex/02_Геймдизайн/map/02_вся_игра.png
# The geography is a PROPOSAL (only the hero's district is built); the 13 locations, bosses and anomalies are the approved plan.
import sys, math, random, textwrap
sys.path.insert(0, r'D:\dvor2007_work\scripts')
from map_kit import *
from matplotlib.patches import ConnectionPatch
from shapely.geometry import LineString, box as sbox

W, H = 2600, 1800
fig = sheet(W, H)
title(fig, 'Лист 2 · Вся игра на одной карте',
      'Город героя → перелёт → безымянный город. 13 локаций утверждённого плана и переходы между ними. География — моё предложение: построен пока только район героя.')

LAND = '#ebe6d8'

# =====================================================================  the hero's town
XL, YL = (0.0, 6.5), (-0.07, 4.0)
aw = 0.640
MAPB = 0.325
ax = map_axes(fig, [0.012, MAPB, aw, aw * W / H * (YL[1] - YL[0]) / (XL[1] - XL[0])], XL, YL)
ax.set_facecolor(LAND)
MAPT = MAPB + aw * W / H * (YL[1] - YL[0]) / (XL[1] - XL[0])


def line_poly(a, pts, width, fc, ec=None, lw=0.8, z=3, alpha=1.0):
    g = LineString(pts).buffer(width / 2, cap_style=2, join_style=1)
    return poly(a, list(g.exterior.coords), fc, ec, lw, z, alpha)


# fields beyond the river, the forest in the east
box(ax, 0, -0.07, 6.5, 0.3, C['field'], z=1)
box(ax, 0, 3.55, 4.9, 4.0, '#e3ddc6', z=1)
poly(ax, [(4.86, 0.62), (5.05, 1.1), (4.95, 1.75), (5.15, 2.4), (4.9, 3.0), (5.15, 3.6), (5.0, 4.0), (6.5, 4.0), (6.5, 0.55), (5.6, 0.55)], C['forest'], z=1.2, alpha=0.9)
poly(ax, [(4.78, 2.05), (4.95, 1.75), (5.15, 2.4), (4.9, 3.0), (4.7, 2.75)], C['forest'], z=1.2, alpha=0.9)
random.seed(7)
for i in range(250):
    x = random.uniform(4.9, 6.45); y = random.uniform(0.6, 3.95)
    if 5.28 < x < 6.02 and 1.28 < y < 2.02: continue
    if x < 5.02 + 0.12 * math.sin(y * 3.0): continue
    disc(ax, x, y, 0.028, '#8fa77c', None, z=1.3, alpha=0.8)
river = [(-0.2, 0.44), (1.3, 0.37), (2.6, 0.41), (3.7, 0.39), (4.5, 0.45), (5.3, 0.38), (6.7, 0.30)]
line_poly(ax, river, 0.30, C['water'], '#8fb0c4', 0.8, z=1.6)
label(ax, 1.25, 0.37, 'р е к а', size=10.5, color='#5b8199', style='italic', hl=0)
# the railway along the north edge
ax.plot([0.0, 6.5], [3.74, 3.74], color=C['rail'], lw=1.6, zorder=2.4)
for x in [i * 0.06 for i in range(0, 109)]:
    ax.plot([x, x], [3.725, 3.755], color=C['rail'], lw=0.7, zorder=2.4)
box(ax, 2.47, 3.60, 2.73, 3.70, '#cbbfa8', C['soft'], 0.8, z=4)
label(ax, 2.6, 3.83, 'вокзал', size=8.6, color=C['soft'], hl=2.2, hc=LAND)

# urban blocks
SITES = [sbox(0.5, 2.6, 1.08, 3.05), sbox(3.72, 1.2, 4.08, 1.86), sbox(4.1, 2.3, 4.6, 2.8), sbox(4.15, 0.76, 4.78, 1.24), sbox(2.45, 2.4, 2.75, 2.7)]
random.seed(3)
xs = [0.28 + i * 0.335 for i in range(14)]
ys = [0.80 + j * 0.29 for j in range(9)]
for i, x in enumerate(xs):
    for j, y in enumerate(ys):
        x0, y0, x1, y1 = x + 0.03, y + 0.03, x + 0.305, y + 0.26
        if x1 > 4.82 or y1 > 3.4: continue
        g = sbox(x0, y0, x1, y1)
        if any(g.intersects(s) for s in SITES): continue
        if x0 > 4.4 and y0 > 1.3 and y0 < 2.3: continue
        if random.random() < 0.10: continue
        tone = random.choice(['#d8d2c5', '#d3cdc0', '#dbd5c9', '#d0cabd'])
        box(ax, x0, y0, x1, y1, tone, '#c4bdb0', 0.5, z=2)
        if random.random() < 0.75:
            for k in range(random.randint(1, 3)):
                if random.random() < 0.5:
                    bx = random.uniform(x0 + 0.02, x1 - 0.17); by = random.uniform(y0 + 0.03, y1 - 0.05)
                    box(ax, bx, by, bx + 0.15, by + 0.028, '#bdb5a7', None, z=2.1)
                else:
                    bx = random.uniform(x0 + 0.03, x1 - 0.05); by = random.uniform(y0 + 0.02, y1 - 0.15)
                    box(ax, bx, by, bx + 0.028, by + 0.13, '#bdb5a7', None, z=2.1)

ROADS = {
    'kosm': [(0.12, 2.55), (2.6, 2.55)],
    'prosp': [(2.6, 3.62), (2.6, 0.05)],
    'nab': [(0.45, 0.70), (4.2, 0.70)],
    'market': [(3.7, 0.70), (3.7, 2.2)],
    'hosp': [(3.7, 2.02), (4.0, 2.02), (4.25, 2.38)],
    'ring': [(0.12, 3.45), (6.4, 3.45)],
    'base': [(5.65, 3.45), (5.65, 1.98)],
    'east': [(2.6, 1.55), (3.7, 1.55)],
}
for k, pts in ROADS.items():
    line_poly(ax, pts, 0.062 if k in ('kosm', 'prosp', 'ring') else 0.045, '#fbfaf5', '#bdb6a8', 0.7, z=3)
ax.plot([2.6, 2.6], [3.58, 0.78], color=C['rail'], lw=1.1, ls=(0, (2, 2)), zorder=3.5)
ax.add_patch(patches.Circle((2.6, 2.55), 0.085, facecolor='#fbfaf5', edgecolor='#bdb6a8', linewidth=0.8, zorder=3.2))
ax.add_patch(patches.Circle((2.6, 2.55), 0.04, facecolor=C['lawn'], edgecolor='#bdb6a8', linewidth=0.6, zorder=3.3))
box(ax, 2.555, 0.26, 2.645, 0.58, '#fbfaf5', '#8d8478', 0.9, z=3.4)


def site(x0, y0, x1, y1, fc, name, num, kind, npos=None, lpos=None, size=10, la='center', inside=False):
    ax.add_patch(patches.FancyBboxPatch((x0, y0), x1 - x0, y1 - y0, boxstyle='round,pad=0,rounding_size=0.03', facecolor=fc, edgecolor=C['ink'], linewidth=1.3, zorder=6))
    nx, ny = npos or (x0 + 0.075, y1 - 0.075)
    mark(ax, nx, ny, num, kind, size=11.5)
    lx, ly = lpos or ((x0 + x1) / 2, y0 - 0.075)
    label(ax, lx, ly, name, size=size, weight='bold', ha=la, hl=0 if inside else 2.8, hc=LAND, z=22)

site(0.55, 2.64, 1.03, 3.0, C['hero'], 'микрорайон героя\nквартира · подъезд · двор · «Сиксеновочка»', '1–3', 'done', npos=(0.79, 2.82), lpos=(0.79, 3.14), size=9.6)
site(3.76, 1.24, 4.04, 1.5, '#d8b98a', 'рынок', '5', 'plan', lpos=(3.93, 1.30), inside=True, size=9.4)
site(3.78, 1.62, 4.04, 1.82, '#e6c36f', 'ТЦ «Радуга»', '6', 'plan', lpos=(4.09, 1.71), la='left')
site(4.14, 2.34, 4.56, 2.76, '#c7dccb', 'госпиталь\n«Гармония-Фарм»', '7', 'plan', lpos=(4.35, 2.89))
site(4.19, 0.80, 4.74, 1.20, '#e3c4d6', 'парк «Сказка»', '9', 'plan', lpos=(4.41, 0.87), inside=True, size=9.6)
site(5.32, 1.32, 5.98, 1.98, '#c3c7a7', 'военная база', '10', 'plan', lpos=(5.65, 1.22))
ax.add_patch(patches.Circle((5.78, 1.52), 0.075, facecolor='#e9e4d0', edgecolor=C['ink'], linewidth=1.0, zorder=7))
label(ax, 5.78, 1.52, 'H', size=9, weight='bold', hl=0, z=8)
ax.add_patch(patches.Circle((4.60, 1.05), 0.07, facecolor='none', edgecolor='#8b3f68', linewidth=1.4, zorder=7))
for a in range(0, 360, 45):
    ax.plot([4.60, 4.60 + 0.07 * math.cos(math.radians(a))], [1.05, 1.05 + 0.07 * math.sin(math.radians(a))], color='#8b3f68', lw=0.7, zorder=7)
ax.add_patch(patches.Ellipse((4.93, 1.86), 0.42, 0.26, facecolor='#eadcf3', edgecolor=C['anomaly'], linewidth=1.3, linestyle=(0, (3, 2)), zorder=6))
mark(ax, 4.80, 1.90, '8', 'anomaly', size=11.5)
label(ax, 4.99, 1.83, 'Backrooms\nвне карты', size=8.6, color=C['anomaly'], weight='bold', hl=0, z=22)

for x, y, s in ((1.55, 1.75, 'спальные районы'), (3.15, 1.83, 'центр'), (1.5, 0.98, 'частный сектор'), (3.3, 3.02, 'промзона'), (5.9, 2.9, 'лес'), (3.4, 0.12, 'заречье')):
    label(ax, x, y, s.upper(), size=9.5, color='#9b9283', hl=2.5, hc=LAND, style='italic')
label(ax, 1.20, 2.63, 'ул. Космонавтов', size=8.8, color=C['soft'], hl=2.2, hc=LAND)
label(ax, 2.535, 3.05, 'проспект · трамвай', size=8.8, color=C['soft'], rot=90, hl=2.2, hc=LAND)
label(ax, 1.3, 0.765, 'набережная', size=8.8, color=C['soft'], hl=2.2, hc=LAND)
label(ax, 3.765, 1.02, 'Рыночная ул.', size=8.2, color=C['soft'], rot=90, hl=2.2, hc=LAND)
label(ax, 4.3, 3.51, 'объездная', size=8.8, color=C['soft'], hl=2.2, hc=LAND)
label(ax, 2.6, 0.155, 'мост — выезд из города\nперекрыт кордоном', size=8.6, color=C['plan'], weight='bold', hl=2.6, hc=LAND)
label(ax, 2.72, 2.70, 'кольцо', size=8.2, color=C['soft'], hl=2.2, hc=LAND, ha='left')

# ----- the route
CH = C['plan']
chase = [(0.98, 2.60), (1.06, 2.55), (2.52, 2.55), (2.6, 2.47), (2.6, 0.80), (2.68, 0.70), (3.62, 0.70), (3.7, 0.78), (3.7, 1.30)]
route(ax, chase, CH, lw=3.0, ls=(0, (5, 2)), z=12, head=8)
mark(ax, 1.22, 2.42, '4', 'plan', size=11.5)
label(ax, 1.33, 2.42, 'погоня на «Матизе» · 3,5 км', size=9.4, weight='bold', color=CH, hl=2.6, hc=LAND, ha='left')
for x, y, s, ha in ((1.33, 2.30, 'а · «Волги» и «шестёрки» подрезают — выдавить в столб', 'left'),
                    (2.68, 1.30, 'б · трамвай в лоб,\nвстречная, взрыв АЗС', 'left'),
                    (3.15, 0.585, 'в · ПАЗ-таран уходит в реку', 'center'), (3.63, 0.98, 'г · колесо,\nвстречный КрАЗ', 'right')):
    label(ax, x, y, s, size=8.4, color=C['ink'], ha=ha, hl=2.4, hc=LAND)
ax.scatter([3.7], [1.32], marker='X', s=170, color=C['danger'], edgecolors='white', linewidths=1.0, zorder=14)
label(ax, 3.63, 1.37, 'авария', size=8.8, color=C['danger'], weight='bold', ha='right', hl=2.4, hc=LAND)
route(ax, [(3.73, 1.34), (3.9, 1.40), (3.9, 1.60)], C['done'], lw=2.4, z=12, head=7)
route(ax, [(3.98, 1.84), (3.98, 2.02), (4.22, 2.36)], CH, lw=2.6, ls=(0, (5, 2)), z=12, head=7)
label(ax, 3.92, 2.17, 'фургон\nбригады', size=8.4, color=CH, ha='right', hl=2.4, hc=LAND)
route(ax, [(4.5, 2.34), (4.74, 2.0)], C['anomaly'], lw=2.2, ls=(0, (1, 2)), z=12, head=7)
label(ax, 4.70, 2.21, 'лифт на\n«нулевой этаж»', size=8.4, color=C['anomaly'], ha='left', hl=2.4, hc=LAND)
route(ax, [(4.86, 1.73), (4.62, 1.22)], C['anomaly'], lw=2.2, ls=(0, (1, 2)), z=12, head=7)
label(ax, 4.82, 1.44, 'дверь в\n«Комнату страха»', size=8.4, color=C['anomaly'], ha='left', hl=2.4, hc=LAND)
route(ax, [(4.74, 1.02), (5.0, 1.12), (5.3, 1.45)], C['done'], lw=2.4, z=12, head=7)
label(ax, 5.04, 1.01, 'с горок — через забор и лес', size=8.4, color=C['done'], ha='left', hl=2.4, hc=LAND)
route(ax, [(5.86, 1.60), (6.2, 1.9), (6.44, 2.45)], CH, lw=3.0, ls=(0, (8, 3)), z=12, head=0, arrow=False)
label(ax, 6.06, 2.03, 'Ми-8', size=9.5, weight='bold', color=CH, hl=2.6, hc=LAND, ha='right')

scale_bar(ax, 0.2, 0.0, 1.0, unit='км', step=0.5, h=0.035)
compass(ax, 6.28, 0.14, 0.13, north_deg=90)
label(ax, 0.16, 3.88, 'ГОРОД ГЕРОЯ · одна длинная ночь, дождь', size=13, weight='bold', ha='left', hl=3, hc=LAND)

# =====================================================================  the nameless city
bx, bw = 0.664, 0.324
bh = bw * W / H * (2.5 / 4.3)
ax2 = map_axes(fig, [bx, MAPT - bh, bw, bh], (0, 4.3), (0, 2.5))
ax2.set_facecolor(LAND)
random.seed(11)
canal = [(2.55, -0.1), (2.5, 0.9), (2.62, 1.6), (2.55, 2.6)]
line_poly(ax2, canal, 0.20, C['water'], '#8fb0c4', 0.8, z=1.6)
for i in range(13):
    for j in range(8):
        x0, y0 = 0.72 + i * 0.275, 0.08 + j * 0.30
        x1, y1 = x0 + 0.235, y0 + 0.25
        if x1 > 4.25 or y1 > 2.45: continue
        g = sbox(x0, y0, x1, y1)
        if g.intersects(LineString(canal).buffer(0.16)) or g.intersects(sbox(3.3, 1.2, 4.3, 2.5)): continue
        if 0.80 < y0 + 0.12 < 1.38: continue
        if y0 > 2.1 and x0 < 2.3: continue
        if y0 < 0.3 and x0 > 2.9: continue
        if random.random() < 0.08: continue
        box(ax2, x0, y0, x1, y1, random.choice(['#d8d2c5', '#d3cdc0', '#dbd5c9', '#cdc7ba']), '#c4bdb0', 0.5, z=2)
        if random.random() < 0.6:
            bxx = random.uniform(x0 + 0.03, x1 - 0.09); byy = random.uniform(y0 + 0.03, y1 - 0.09)
            box(ax2, bxx, byy, bxx + 0.07, byy + 0.07, '#b9b1a3', None, z=2.1)
for j in range(7):
    box(ax2, 0.10, 0.36 + j * 0.10, 0.62, 0.42 + j * 0.10, C['garage'], '#8d8478', 0.5, z=2)
label(ax2, 0.36, 1.25, 'гаражи', size=8.6, color=C['soft'], hl=2.2, hc=LAND)
line_poly(ax2, [(0.0, 1.075), (4.3, 1.075)], 0.085, '#fbfaf5', '#bdb6a8', 0.7, z=3)
line_poly(ax2, [(3.3, 1.075), (3.45, 1.4), (3.62, 1.56)], 0.05, '#fbfaf5', '#bdb6a8', 0.7, z=3)
box(ax2, 2.40, 1.02, 2.72, 1.13, '#fbfaf5', '#8d8478', 0.9, z=3.4)
ax2.add_patch(patches.Ellipse((3.74, 1.78), 0.86, 1.0, facecolor='#cfd6b8', edgecolor='#aab592', linewidth=0.8, zorder=2.5))
ax2.add_patch(patches.Ellipse((3.74, 1.78), 0.56, 0.66, facecolor='#c5cead', edgecolor='#aab592', linewidth=0.6, zorder=2.6))
ax2.add_patch(patches.FancyBboxPatch((3.55, 1.52), 0.36, 0.24, boxstyle='round,pad=0,rounding_size=0.02', facecolor='#e3c4d6', edgecolor=C['ink'], linewidth=1.2, zorder=6))
ax2.plot([3.73, 3.73], [1.76, 2.24], color=C['ink'], lw=2.2, zorder=7)
ax2.plot([3.66, 3.73, 3.80], [1.76, 2.05, 1.76], color=C['ink'], lw=1.0, zorder=7)
for r in (0.06, 0.11, 0.16):
    ax2.add_patch(patches.Arc((3.73, 2.24), r * 2, r * 2, theta1=20, theta2=160, color=C['plan'], lw=1.2, zorder=7))
mark(ax2, 3.46, 1.64, '12', 'plan', size=11)
mark(ax2, 3.50, 2.20, '13', 'plan', size=11)
label(ax2, 3.36, 2.20, 'рубильник', size=8.6, color=C['plan'], ha='right', hl=2.4, hc=LAND)
label(ax2, 4.24, 1.37, 'телецентр и вышка «Гармония-ТВ»', size=9.2, weight='bold', hl=2.8, hc=LAND, ha='right')
ride = [(0.36, 0.50), (0.36, 1.02), (0.75, 1.075), (2.38, 1.075), (2.74, 1.075), (3.28, 1.075), (3.44, 1.38), (3.6, 1.52)]
route(ax2, ride, C['plan'], lw=3.0, ls=(0, (5, 2)), z=12, head=8)
ax2.scatter([0.36], [0.44], marker='X', s=170, color=C['danger'], edgecolors='white', linewidths=1.0, zorder=14)
mark(ax2, 0.36, 0.22, '11', 'plan', size=11)
label(ax2, 0.52, 0.22, 'Ми-8 подбит, жёсткая посадка', size=8.8, color=C['danger'], ha='left', weight='bold', hl=2.4, hc=LAND)
label(ax2, 1.50, 1.215, 'на «Урале» с коляской · 4 км', size=9.4, weight='bold', color=C['plan'], hl=2.6, hc=LAND)
label(ax2, 0.74, 0.72, 'а · по крышам\nгаражей, прыжки', size=8.4, ha='left', hl=2.4, hc=LAND)
label(ax2, 1.62, 0.93, 'б · проспект: байкеры-фурри', size=8.4, hl=2.4, hc=LAND)
label(ax2, 2.56, 0.84, 'в · мост:\nдуэль с Волком', size=8.4, hl=2.4, hc=LAND)
label(ax2, 3.36, 0.93, 'г · подъём\nна холм', size=8.4, hl=2.4, hc=LAND, ha='left')
label(ax2, 0.12, 2.33, 'БЕЗЫМЯННЫЙ ГОРОД · утро и день', size=13, weight='bold', ha='left', hl=3, hc=LAND)
scale_bar(ax2, 3.1, 0.07, 1.0, unit='км', step=0.5, h=0.03)

# the flight from one map to the other
con = ConnectionPatch(xyA=(6.44, 2.45), coordsA=ax.transData, xyB=(0.30, 0.52), coordsB=ax2.transData, arrowstyle='-|>', mutation_scale=24,
                      color=C['plan'], lw=3.0, linestyle=(0, (8, 3)), zorder=40, connectionstyle='arc3,rad=-0.25')
fig.add_artist(con)

# =====================================================================  the panel under the city
lg = panel(fig, [bx, MAPB, bw, MAPT - bh - MAPB - 0.014])
lg.text(0.03, 0.93, 'Как читать', fontsize=12.5, fontweight='bold', va='top')
items = [
    ('line', C['plan'], (0, (5, 2)), 'на колёсах и по воздуху: «Матиз», фургон бригады, Ми-8, «Урал»'),
    ('line', C['done'], '-', 'пешком'),
    ('line', C['anomaly'], (0, (1, 2)), 'через аномалию: вошёл в одном месте — вышел в другом'),
    ('mark', C['done'], '1', 'построено и играется'),
    ('mark', C['plan'], '4', 'по плану, ещё не начато'),
    ('mark', C['anomaly'], '8', 'мир-аномалия'),
]
yy = 0.80
for k, col, ls, s in items:
    if k == 'line':
        lg.plot([0.03, 0.10], [yy - 0.03, yy - 0.03], color=col, lw=2.8, ls=ls)
    else:
        lg.text(0.065, yy - 0.03, ls, fontsize=9, color='white', fontweight='bold', ha='center', va='center',
                bbox=dict(boxstyle='circle,pad=0.25', facecolor=col, edgecolor='white', linewidth=1.0))
    for ln in textwrap.wrap(s, 34):
        lg.text(0.125, yy, ln, fontsize=9.8, va='top'); yy -= 0.052
    yy -= 0.038
lg.plot([0.445, 0.445], [0.05, 0.95], color=C['faint'], lw=0.8)
lg.text(0.47, 0.93, 'Почему путь именно такой', fontsize=12.5, fontweight='bold', va='top')
lg.text(0.47, 0.845, 'Герой идёт по цепочке «Гармонии-Фарм» — туда, куда увезли Сашу:', fontsize=9.6, color=C['soft'], va='top')
why = [
    ('1–3', 'done', 'двор: кордон, бригады ловят соседей'),
    ('5', 'plan', 'рынок: после аварии Сашу грузят в фургон'),
    ('6', 'plan', 'ТЦ: единственный проход через центр и оружие'),
    ('7', 'plan', 'госпиталь: сюда свозят пойманных; енот — участковый врач героя'),
    ('9', 'plan', 'парк: праздник для «новеньких»; сюда выводит дверь из Backrooms'),
    ('10', 'plan', 'база: отсюда Сашу отправили бортом на «показательную вакцинацию»'),
    ('12', 'plan', 'вышка: отсюда идёт эфир — и там её покажут всем'),
]
yy = 0.755
for t, k, s in why:
    lg.text(0.495, yy - 0.03, t, fontsize=7.6 if len(t) > 2 else 8.6, color='white', fontweight='bold', ha='center', va='center',
            bbox=dict(boxstyle='circle,pad=0.22', facecolor=C[k], edgecolor='white', linewidth=1.0))
    for ln in textwrap.wrap(s, 50):
        lg.text(0.535, yy, ln, fontsize=9.6, va='top'); yy -= 0.052
    yy -= 0.026

# =====================================================================  the strip of 13 locations
st = text_axes(fig, [0.012, 0.012, 0.976, 0.300])
FS = 10.3
LOCS = [
    ('1', 'Квартира', 12, 'плен на стуле, первая драка', 'лис, кот, гиена; ножка стула и нож', '—', '', 'лестница', 'done', 5),
    ('2', 'Подъезд', 8, 'кол сверху, вниз по этажам', 'кот прыгает с перил', 'Медведь-управдом', '', 'дверь · загрузка', 'half', 6),
    ('3', 'Двор → магазин', 10, 'вспышка, автомат с балкона, бойня под «НЯ!», роллет', 'первая орда; скунс', '—', '', '«Матиз»', 'half', 8),
    ('4', 'Погоня', 10, 'за рулём, Саша стреляет', 'машины фурри', 'ПАЗ-таран', '', 'авария · темнота', 'plan', 7),
    ('5', 'Улицы и рынок', 12, 'Сашу увозят; оборона с крыши машины; катана', 'медведь-танк кидает лавки', 'Кабан-мясник', '', 'площадь', 'plan', 8),
    ('6', 'ТЦ «Радуга»', 15, 'магазины-арсеналы, лифт под натиском орды', 'заяц-ведьма, заяц-аниматор', 'Охранник-носорог', 'ретро-шутер 90-х → ретро-рывок', 'фургон бригады', 'plan', 7),
    ('7', 'Госпиталь', 12, 'тихий хоррор, код сейфа: Сашу увезли на базу', 'енот-доктор с дротиками', 'Енот на погрузчике', '', 'лифт «0»', 'plan', 5),
    ('8', 'Backrooms', 10, 'жёлтый лабиринт, выход по мигающим лампам', 'офисные фурри, степлеры', 'Начальник отдела кадров', 'сама локация → нуль-клип', 'дверь в парк', 'anomaly', 4),
    ('9', 'Парк «Сказка»', 15, 'хоррор, концерт-оборона, спуск на горках', 'аниматроники', 'Пушистик', 'уютная ферма → «урожай»', 'горки · лес', 'plan', 8),
    ('10', 'Военная база', 15, 'тайком внутрь, «Утёс», огромная толпа', 'лис с огнемётом, вся орда', 'Генерал-барсук на БТР', '', 'Ми-8', 'plan', 10),
    ('11', 'Безымянный город', 10, 'гонка на «Урале», стрельба одной рукой', 'байкеры-фурри', 'Волк, вожак байкеров', '', 'подъём к вышке', 'plan', 7),
    ('12', 'Телевышка', 15, 'штурм по этажам, «сцена вакцинации»', 'все виды разом', 'Мягков-химера', 'аниме-институт → аниме-спешл', 'лифт вышки', 'plan', 9),
    ('13', 'Рубильник', 3, 'эфир гаснет; за спиной портал', '', '—', '', 'титры', 'plan', 2),
]
n = len(LOCS)
gap = 0.006
cw = (1.0 - gap * (n - 1)) / n
top, bot = 0.775, 0.02
st.text(0.0, 0.99, 'Лента игры: 13 локаций · ≈ 2 ч 25 мин без аномалий', fontsize=13.5, fontweight='bold', va='top')
st.text(1.0, 0.985, 'кривая — моя оценка напряжения по локациям', fontsize=9.5, color=C['soft'], va='top', ha='right')
py0, py1 = 0.805, 0.925
xsr = [i * (cw + gap) + cw / 2 for i in range(n)]
ysr = [py0 + (py1 - py0) * L[9] / 10.0 for L in LOCS]
st.fill_between(xsr, [py0] * n, ysr, color='#e9d3de', alpha=0.7, zorder=1)
st.plot(xsr, ysr, color=C['plan'], lw=2.0, zorder=2)
st.scatter(xsr, ysr, s=26, color=C['plan'], zorder=3)
for i, s in ((0, 'шок'), (6, 'тишина'), (7, 'странность'), (9, 'пик'), (12, 'выдох')):
    st.text(xsr[i], ysr[i] + 0.018, s, fontsize=8.6, color=C['plan'], ha='center', va='bottom')
LP = 0.0445
for i, (num, name, mins, what, new, boss, anom, nxt, stt, _) in enumerate(LOCS):
    x0 = i * (cw + gap)
    st.add_patch(patches.FancyBboxPatch((x0, bot), cw, top - bot, boxstyle='round,pad=0,rounding_size=0.006', facecolor=C['panel'], edgecolor=C['faint'], linewidth=1.0, zorder=1))
    colbar = {'done': C['done'], 'plan': C['plan'], 'anomaly': C['anomaly'], 'half': C['done']}[stt]
    st.add_patch(patches.Rectangle((x0, top - 0.02), cw, 0.02, facecolor=colbar, edgecolor='none', zorder=2))
    if stt == 'half':
        st.add_patch(patches.Rectangle((x0 + cw * 0.55, top - 0.02), cw * 0.45, 0.02, facecolor=C['plan'], edgecolor='none', zorder=2.1))
    kind = {'done': 'done', 'half': 'done', 'plan': 'plan', 'anomaly': 'anomaly'}[stt]
    st.text(x0 + 0.0105, top - 0.070, num, fontsize=10.5, color='white', fontweight='bold', ha='center', va='center', zorder=5,
            bbox=dict(boxstyle='circle,pad=0.25', facecolor=C[kind], edgecolor='white', linewidth=1.0))
    y = top - 0.048
    for ln in textwrap.wrap(name, 12):
        st.text(x0 + 0.022, y, ln, fontsize=11.5, fontweight='bold', va='top'); y -= 0.052
    st.text(x0 + 0.022, y + 0.004, '%d мин' % mins, fontsize=8.8, color=C['soft'], va='top'); y -= 0.050
    for ln in textwrap.wrap(what, 21):
        st.text(x0 + 0.005, y, ln, fontsize=FS, va='top'); y -= LP
    y -= 0.012
    for head, body, col in (('НОВОЕ В БОЮ', new, C['done']), ('БОСС', boss if boss != '—' else '', C['danger']), ('АНОМАЛИЯ', anom, C['anomaly'])):
        if not body: continue
        st.text(x0 + 0.005, y, head, fontsize=7.6, color=col, fontweight='bold', va='top'); y -= 0.034
        for ln in textwrap.wrap(body, 21):
            st.text(x0 + 0.005, y, ln, fontsize=FS, color=col, va='top'); y -= LP
        y -= 0.010
    st.text(x0 + 0.005, bot + 0.012, 'дальше: ' + nxt + (' →' if i < n - 1 else ''), fontsize=8.5, fontweight='bold', color=C['ink'], va='bottom')
save(fig, '02_вся_игра.png')
