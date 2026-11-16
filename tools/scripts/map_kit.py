# Shared drawing kit for the game map sheets (map_district.py, map_world.py, map_locs.py).
# Light work only: matplotlib, no engine. All sheets share the palette, fonts and marker language.
import os
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager, patches, patheffects

for f in ('segoeui.ttf', 'seguisb.ttf', 'segoeuib.ttf', 'segoeuii.ttf'):
    p = os.path.join(r'C:\Windows\Fonts', f)
    if os.path.exists(p):
        font_manager.fontManager.addfont(p)
plt.rcParams['font.family'] = 'Segoe UI'
plt.rcParams['axes.unicode_minus'] = False

OUT = r'E:\dvor2007\codex\02_Геймдизайн\map'

C = dict(
    paper='#f4f0e6', ink='#2b2723', soft='#6f675c', faint='#a39a8c', line='#8d8478',
    asphalt='#dedad1', road='#cfc9bd', avenue='#c2bcae', walk='#e7e2d6', lawn='#c8d2b1', soil='#b9ab8f',
    house='#b7ada0', hero='#9c8c77', far='#d2cbc0', shop='#e3b458', pharm='#9bc4a2', garage='#a9a6a0', util='#b5a48f',
    car='#5f6b78', tree='#7f9a6a', water='#a8c6d8', forest='#a9bd96', field='#d9d3b4', rail='#6d655b',
    done='#27485c', plan='#c2337a', danger='#b3352b', gold='#b07a16', anomaly='#7a3fb0', load='#1d1b19',
    panel='#fbf8f1',
)


def sheet(w_px, h_px, dpi=100):
    fig = plt.figure(figsize=(w_px / dpi, h_px / dpi), dpi=dpi)
    fig.patch.set_facecolor(C['paper'])
    return fig


def map_axes(fig, rect, xlim, ylim, frame=True):
    ax = fig.add_axes(rect)
    ax.set_xlim(*xlim); ax.set_ylim(*ylim)
    ax.set_aspect('equal', adjustable='box')
    ax.set_xticks([]); ax.set_yticks([])
    ax.set_facecolor(C['asphalt'])
    for s in ax.spines.values():
        s.set_visible(frame); s.set_color(C['line']); s.set_linewidth(1.2)
    return ax


def text_axes(fig, rect):
    ax = fig.add_axes(rect)
    ax.set_xlim(0, 1); ax.set_ylim(0, 1)
    ax.axis('off')
    return ax


def halo(w=2.6, color=None):
    return [patheffects.withStroke(linewidth=w, foreground=color or C['paper'])]


def box(ax, x0, y0, x1, y1, fc, ec=None, lw=0.8, z=3, alpha=1.0, hatch=None, ls='-'):
    r = patches.Rectangle((min(x0, x1), min(y0, y1)), abs(x1 - x0), abs(y1 - y0), facecolor=fc, edgecolor=ec or 'none',
                          linewidth=lw, zorder=z, alpha=alpha, hatch=hatch, linestyle=ls)
    ax.add_patch(r)
    return r


def poly(ax, pts, fc, ec=None, lw=0.8, z=3, alpha=1.0, hatch=None, ls='-'):
    p = patches.Polygon(pts, closed=True, facecolor=fc, edgecolor=ec or 'none', linewidth=lw, zorder=z, alpha=alpha, hatch=hatch, linestyle=ls)
    ax.add_patch(p)
    return p


def disc(ax, x, y, r, fc, ec=None, lw=0.6, z=4, alpha=1.0):
    c = patches.Circle((x, y), r, facecolor=fc, edgecolor=ec or 'none', linewidth=lw, zorder=z, alpha=alpha)
    ax.add_patch(c)
    return c


def label(ax, x, y, s, size=9, color=None, weight='normal', ha='center', va='center', rot=0, z=20, style='normal', hl=2.4, hc=None, ls=1.15):
    return ax.text(x, y, s, fontsize=size, color=color or C['ink'], fontweight=weight, ha=ha, va=va, rotation=rot, zorder=z,
                   fontstyle=style, path_effects=halo(hl, hc) if hl else None, linespacing=ls)


def mark(ax, x, y, s, kind='done', size=10.5, r=None, z=30):
    """Numbered beat marker: dark = built, pink = planned, violet = anomaly, red = boss."""
    col = C[kind]
    ax.text(x, y, s, fontsize=size, color='white', fontweight='bold', ha='center', va='center', zorder=z + 1,
            bbox=dict(boxstyle='circle,pad=0.28', facecolor=col, edgecolor='white', linewidth=1.3))


def route(ax, pts, color=None, lw=2.2, ls='-', z=18, arrow=True, alpha=1.0, head=9):
    color = color or C['done']
    xs = [p[0] for p in pts]; ys = [p[1] for p in pts]
    ax.plot(xs, ys, color=color, linewidth=lw, linestyle=ls, zorder=z, alpha=alpha, solid_capstyle='round',
            path_effects=[patheffects.withStroke(linewidth=lw + 2.2, foreground=C['paper'], alpha=0.75)])
    if arrow and len(pts) >= 2:
        ax.annotate('', xy=pts[-1], xytext=pts[-2], zorder=z + 1,
                    arrowprops=dict(arrowstyle='-|>', color=color, lw=lw, mutation_scale=head * 1.8, shrinkA=0, shrinkB=0, alpha=alpha))


def scale_bar(ax, x, y, meters, unit='м', step=None, h=None, size=8.5):
    step = step or meters / 2
    h = h or meters * 0.035
    n = int(round(meters / step))
    for i in range(n):
        box(ax, x + i * step, y, x + (i + 1) * step, y + h, C['ink'] if i % 2 == 0 else C['paper'], C['ink'], 0.8, z=25)
    for i in range(n + 1):
        label(ax, x + i * step, y + h * 2.4, ('%g' % (i * step)) + (' ' + unit if i == n else ''), size=size, z=26)


def compass(ax, x, y, r, north_deg=90, size=9):
    """north_deg: direction of north on the sheet, degrees counter-clockwise from +x."""
    import math
    a = math.radians(north_deg)
    dx, dy = math.cos(a) * r, math.sin(a) * r
    ax.annotate('', xy=(x + dx, y + dy), xytext=(x - dx * 0.55, y - dy * 0.55), zorder=26,
                arrowprops=dict(arrowstyle='-|>', color=C['ink'], lw=1.6, mutation_scale=16))
    label(ax, x + dx * 1.45, y + dy * 1.45, 'С', size=size, weight='bold', z=27)


def title(fig, s, sub=None, x=0.018, y=0.972, size=25):
    fig.text(x, y, s, fontsize=size, fontweight='bold', color=C['ink'], ha='left', va='top')
    if sub:
        fig.text(x, y - 0.031 * (size / 25), sub, fontsize=12.5, color=C['soft'], ha='left', va='top')


def panel(fig, rect, fc=None):
    ax = text_axes(fig, rect)
    ax.add_patch(patches.FancyBboxPatch((0.0, 0.0), 1, 1, boxstyle='round,pad=0,rounding_size=0.012', facecolor=fc or C['panel'],
                                        edgecolor=C['faint'], linewidth=1.0, transform=ax.transAxes, zorder=0, clip_on=False))
    return ax


def para(ax, x, y, s, size=10.5, color=None, weight='normal', width=60, lh=None, style='normal'):
    """Wrapped paragraph in a 0..1 text axes; returns the y under the paragraph."""
    import textwrap
    lh = lh or size * 0.00178
    for raw in s.split('\n'):
        lines = textwrap.wrap(raw, width) or ['']
        for ln in lines:
            ax.text(x, y, ln, fontsize=size, color=color or C['ink'], fontweight=weight, ha='left', va='top', fontstyle=style)
            y -= lh
    return y


def bullet(ax, x, y, tag, kind, s, size=10.2, width=56, lh=None, tag_size=9.5, dx=0.062, tx=0.018):
    import textwrap
    lh = lh or size * 0.00178
    ax.text(x + tx, y - lh * 0.42, tag, fontsize=tag_size, color='white', fontweight='bold', ha='center', va='center',
            bbox=dict(boxstyle='circle,pad=0.25', facecolor=C[kind], edgecolor='white', linewidth=1.0))
    for ln in textwrap.wrap(s, width):
        ax.text(x + dx, y, ln, fontsize=size, color=C['ink'], ha='left', va='top')
        y -= lh
    return y - lh * 0.28


def save(fig, name):
    os.makedirs(OUT, exist_ok=True)
    p = os.path.join(OUT, name)
    fig.savefig(p, dpi=fig.dpi, facecolor=fig.get_facecolor())
    plt.close(fig)
    print('saved', p)
    return p
