"""Zeichnet alle Bilder im Origami-Stil nach bilder/.
Aufruf: python3 tools/origami.py [name ...]   (braucht Pillow, Node und Playwright; das Spiel selbst braucht nichts davon)
Alles besteht aus gefalteten Flächen: Punkte bekommen eine Höhe, daraus folgt, wie hell jede Facette ist.
Das Licht kommt von links oben. Der Nullpunkt der Gebäude liegt unten in der Mitte."""
import math, os, random, subprocess, sys, tempfile
from PIL import Image
OUT = os.path.join(os.path.dirname(__file__), '..', 'bilder')
DEFS = '''<defs>
<filter id="a" x="-30%" y="-30%" width="170%" height="170%"><feDropShadow dx="1" dy="1.6" stdDeviation="1" flood-color="#2a0f33" flood-opacity=".42"/></filter>
<filter id="b" x="-20%" y="-20%" width="150%" height="150%"><feDropShadow dx="2.5" dy="4.5" stdDeviation="3.6" flood-color="#2a0f33" flood-opacity=".42"/></filter>
<filter id="c" x="-10%" y="-20%" width="120%" height="140%"><feDropShadow dx="0" dy="-1.5" stdDeviation="5" flood-color="#1d0a26" flood-opacity=".34"/><feDropShadow dx="3" dy="5" stdDeviation="5" flood-color="#1d0a26" flood-opacity=".4"/></filter>
<filter id="t" x="0" y="0" width="100%" height="100%" color-interpolation-filters="sRGB"><feTurbulence type="fractalNoise" baseFrequency=".5" numOctaves="3" seed="4"/><feDiffuseLighting lighting-color="#fff" surfaceScale="SCALE" diffuseConstant="1.12" result="l"><feDistantLight azimuth="225" elevation="62"/></feDiffuseLighting><feComposite in="SourceGraphic" in2="l" operator="arithmetic" k1="1"/></filter>
<radialGradient id="g"><stop stop-color="#fff2b0" stop-opacity=".7"/><stop offset="1" stop-color="#ffd27a" stop-opacity="0"/></radialGradient>
<pattern id="wellen" width="10" height="5" patternUnits="userSpaceOnUse"><g fill="none" stroke="#fff" stroke-width=".7"><path d="M0 5a5 5 0 0110 0M2.500 5a2.500 2.500 0 015 0M-5 2.500a5 5 0 0110 0M5 2.500a5 5 0 0110 0"/></g></pattern>
<pattern id="punkte" width="7" height="7" patternUnits="userSpaceOnUse"><circle cx="1.700" cy="1.700" r="1" fill="#fff"/><circle cx="5.200" cy="5.200" r="1" fill="#fff"/></pattern>
<pattern id="stern" width="10" height="10" patternUnits="userSpaceOnUse"><path d="M0 5h10M5 0v10M0 0l10 10M10 0L0 10M5 0l5 5-5 5-5-5z" stroke="#fff" stroke-width=".55" fill="none"/></pattern></defs>'''
def doc(x, y, w, h, body, k=2): return f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="{x} {y} {w} {h}">{DEFS.replace("SCALE", ".22" if k == 2 else ".12")}<g filter="url(#t)"><rect x="{x}" y="{y}" width="{w}" height="{h}" fill="none"/>{body}</g></svg>'

STONE, STRAW, WOOD, DARK, GOLD, RED, BLUE, INK = '#fdebd9', '#eab95c', '#c97c4a', '#8a4a3c', '#ffc23d', '#dc4260', '#3f8fb4', '#4d2745'
GREEN, TEAL, PLUM, GREY = '#3fa184', '#2f8a7c', '#8a4d92', '#d3daee'

# ---- Falten ----
def mix(c, t, k): return '#' + ''.join(f'{round(int(c[i:i+2],16)*(1-k)+int(t[i:i+2],16)*k):02x}' for i in (1, 3, 5))
def tone(c, k): return mix(c, '#fffaf0', min(k, .8)) if k > 0 else mix(c, '#451746', min(-k, .75))
pt = lambda p: ' '.join(f'{x:.1f},{y:.1f}' for x, y, *_ in p)
def F(pts, c, k=0):  # eine Facette mit heller Falzkante
    c = tone(c, k); return f'<polygon points="{pt(pts)}" fill="{c}" stroke="{mix(c, "#ffffff", .3)}" stroke-width=".5" stroke-linejoin="round"/>'
def G(s, f='a'): return f'<g filter="url(#{f})">{s}</g>'
LIGHT = (-.48, -.62, .62)
def lit(a, b, c, s=.62):  # Helligkeit einer Facette aus ihrer Neigung
    u, v = [b[i] - a[i] for i in range(3)], [c[i] - a[i] for i in range(3)]
    n = (u[1]*v[2]-u[2]*v[1], u[2]*v[0]-u[0]*v[2], u[0]*v[1]-u[1]*v[0]); l = math.hypot(*n) or 1
    if n[2] < 0: l = -l
    return (sum(n[i] / l * LIGHT[i] for i in range(3)) - LIGHT[2]) * s
def fan(o, c, col, z, base=0):  # Pyramide: Umriss, Spitze, Höhe
    o = [(x, y, base) for x, y, *_ in o]; t = (*c, z + base)
    return ''.join(F((o[i], o[(i + 1) % len(o)], t), col, lit(o[i], o[(i + 1) % len(o)], t)) for i in range(len(o)))
def gem(o, c, col, z=14, s=.5, top=6):  # geschliffene Form: steiler Rand, flachere Mitte
    m = [(c[0] + (x - c[0]) * s, c[1] + (y - c[1]) * s, z) for x, y in o]; o = [(x, y, 0) for x, y in o]; r = ''
    for i in range(len(o)):
        j = (i + 1) % len(o)
        for t in (((o[i], o[j], m[j]), (o[i], m[j], m[i])) if i % 2 else ((o[i], o[j], m[i]), (o[j], m[j], m[i]))): r += F(t, col, lit(*t))
    return r + fan(m, c, col, top, z)
def pat(pts, name, o=.4): return f'<polygon points="{pt(pts)}" fill="url(#{name})" opacity="{o}"/>'
def ngon(x, y, r, n, a=0, q=None): return [(x + (q if q and i % 2 else r) * math.cos(a + i * 2 * math.pi / n), y + (q if q and i % 2 else r) * math.sin(a + i * 2 * math.pi / n)) for i in range(n)]
def rosette(x, y, r, n, c, c2=None):  # Ziehharmonika zum Kreis gelegt
    p = ngon(x, y, r, n, .1, r * .93); return G(''.join(F((p[i], p[(i + 1) % n], (x, y)), (c2 or c) if i % 2 else c, (.2 if i % 2 else -.06) + .12 * math.cos(2 * math.pi * i / n + 2.2)) for i in range(n)))
def pleat(x, y, w, h, n, c, tip=0, dy=0):  # Ziehharmonika-Streifen, oben gezackt
    s = w / n; return ''.join(F(((x+i*s, y+(dy if i%2 else 0)), (x+i*s, y-h-(tip if i%2 else 0)), (x+i*s+s, y-h-(0 if i%2 else tip)), (x+i*s+s, y+(0 if i%2 else dy))), c, -.17 if i % 2 else .1) for i in range(n))
def line(pts, w, c): return F([(x + d * w / 2, y) for x, y in pts for d in (1,)] + [(x - w / 2, y) for x, y in pts[::-1]], c)
def stick(x1, y1, x2, y2, w, c=DARK):
    l = math.hypot(x2 - x1, y2 - y1); a, b = -(y2 - y1) / l * w / 2, (x2 - x1) / l * w / 2
    return F(((x1 + a, y1 + b), (x2 + a, y2 + b), (x2, y2), (x1, y1)), c, .16) + F(((x1 - a, y1 - b), (x2 - a, y2 - b), (x2, y2), (x1, y1)), c, -.16)
g = lambda x, y, k, s, r=0: f'<g transform="translate({x} {y}) rotate({r}) scale({k})">{s}</g>'
glow = lambda x, y, r: f'<circle cx="{x}" cy="{y}" r="{r}" fill="url(#g)"/>'

# ---- Bauteile ----
def win(x, y, w=8, h=13):  # Fenster mit spitzer Faltkante, x = Mitte, y = unten
    f = lambda d: [(x-w/2-d, y+d*.6), (x-w/2-d, y-h*.62), (x, y-h-d*1.3), (x+w/2+d, y-h*.62), (x+w/2+d, y+d*.6)]
    a = f(0); return F(f(1.7), INK) + F((a[0], a[1], a[2], (x, y)), '#ffe28a', .15) + F(((x, y), a[2], a[3], a[4]), '#ffc95c')
def gate(x, y, w, h):  # Tor mit aufgeklappten Flügeln
    return G(F(((x-w/2-3, y), (x-w/2-3, y-h*.62), (x, y-h-4), (x+w/2+3, y-h*.62), (x+w/2+3, y)), INK)) + win(x, y, w, h) + G(F(((x-w/2, y), (x-w/2, y-h*.62), (x-w*.2, y-h*.5), (x-w*.2, y+2)), WOOD, .15) + F(((x+w/2, y), (x+w/2, y-h*.62), (x+w*.2, y-h*.5), (x+w*.2, y+2)), WOOD, -.2))
def prism(x, y, w, h, c, s=.6):  # Schachtel über Eck gesehen
    e, m = w * .13, x + w * s; a, b, d = (x, y-e), (m, y), (x+w, y-e); u = lambda p: (p[0], p[1] - h)
    return F((a, u(a), u(b)), c, .13) + F((a, u(b), b), c, .04) + F((b, u(b), u(d)), c, -.22) + F((b, u(d), d), c, -.3)
def pyr(x, y, w, h, c, o=4, s=.6, p=None):  # Faltdach
    e = w * .13; a, b, d, t = (x-o, y-e+1), (x+w*s, y+o*.7), (x+w+o, y-e+1), (x+w*.52, y-h); m = (x+w*.2, y+o*.2-e*.4)
    return F((a, m, t), c, .24) + F((m, b, t), c, .06) + F((b, d, t), c, -.3) + (pat((a, b, t), p) if p else '')
def flag(x, y, c=GOLD): return G(stick(x, y, x, y - 18, 1.8, DARK) + F(((x, y-18), (x+10, y-16.5), (x, y-10)), c, .15) + F(((x+10, y-16.5), (x+19, y-13), (x, y-10)), c, -.15))
def T(x, y, w, h, c=STONE, r=RED, p=None, k=1.7, light=True): return G(prism(x, y, w, h, c)) + (win(x + w * .3, y - h + 20, w * .26, 13) if light else '') + G(pyr(x, y - h, w, w * k, r, p=p))
def wall(x, y, w, h, n, c=STONE): return G(pleat(x, y, w, h, n, c, 5), 'b')
def house(x, y, w, h, rh, c, rc, a=.45, p=None, door=True):  # Haus mit Giebel, über Eck
    m, e = x + w * a, w * .05; q = x + w * a / 2
    s = F(((m, y), (m, y-h), (x+w, y-h-e), (x+w, y-e)), c, -.26) + F(((x, y-e), (x, y-h-e), (q, y-h-rh), (q, y-e*.5)), c, .12) + F(((q, y-e*.5), (q, y-h-rh), (m, y-h), (m, y)), c, .02)
    r = [(q, y-h-rh-2), (x+w-w*a*.35, y-h-rh-e-2), (x+w+5, y-h-e+3), (m+3, y-h+5)]
    s += F((r[0], r[1], r[3]), rc, .06) + F((r[1], r[2], r[3]), rc, -.12) + (pat(r, p) if p else '') + F(((q, y-h-rh-2), (x-5, y-h-e+4), (x-5, y-h-e-1), (q, y-h-rh-7)), rc, .3) + F(((q, y-h-rh-2), (m+3, y-h+5), (m+3, y-h), (q, y-h-rh-7)), rc, .16)
    return G(s, 'b') + (gate(q, y - 1, w * a * .36, h * .8) if door else '')
def eaves(x, y, w, h, c, p=None, k=.55):  # geschwungenes Tempeldach, x = Mitte
    a, b, m, n, t, u = (x-w/2-7, y-6), (x+w/2+7, y-6), (x-w/2+6, y+1), (x+w/2-6, y+1), (x-w*k/2, y-h), (x+w*k/2, y-h)
    return G(F((a, m, t), c, .3) + F((m, (x, y+1), t), c, .1) + F(((x, y+1), u, t), c, 0) + F(((x, y+1), n, u), c, -.1) + F((n, b, u), c, -.3) + (pat((m, n, u, t), p) if p else ''))
def tree(x, y, k, c=GREEN):
    s = stick(0, 2, 0, -10, 5)
    for b, h, w, d in ((-6, 26, 18, 0), (-21, 24, 14.5, .05), (-35, 22, 11, .1)): s += G(F(((-w, b), (0, b+4), (0, b-h)), c, .2+d) + F(((0, b+4), (w, b), (0, b-h)), c, -.26+d) + F(((-w, b), (0, b+4), (-w*.35, b-3)), c, .5))
    return g(x, y, k, s)
def crane(x, y, k, c=STONE, r=0, thread=0, p='wellen'):
    s = f'<path d="M4-6V{-thread}" stroke="#fff" stroke-opacity=".5" stroke-width="{.7/k:.2f}"/>' if thread else ''
    s += F(((0, 0), (14, -38), (15, 1)), c, -.3) + F(((-4, 5), (-42, -13), (7, -2)), c, .1) + F(((-4, 5), (-42, -13), (2, 9)), c, -.25) + F(((7, -2), (36, -21), (13, 9)), c, .12) + F(((36, -21), (47, -13), (33, -16)), RED, 0)
    s += F(((-8, 2), (4, 13), (6, -3)), c, -.05) + F(((4, 13), (17, 3), (6, -3)), c, -.28) + F(((-8, 2), (-17, -40), (3, 0)), c, .25) + F(((3, 0), (-17, -40), (12, 0)), c, .02) + (pat(((-8, 2), (-17, -40), (12, 0)), p, .6) if c != STONE else '')
    return g(x, y, k, G(s), r)
def cloud(x, y, k, c='#ffeadb', thread=1):
    o = [(0, 0), (7, -15), (22, -17), (31, -30), (50, -28), (58, -14), (74, -13), (84, 0)]
    return (f'<path d="M{x+20*k} {y-90}V{y-10*k}M{x+62*k} {y-90}V{y-8*k}" stroke="#fff" stroke-opacity=".4" stroke-width=".7"/>' if thread else '') + g(x, y, k, G(fan(o, (40, -9), c, 13), 'b'))
def log(x, y, r=6): return G(fan(ngon(x, y, r, 6, .5), (x, y), WOOD, 1) + fan(ngon(x, y, r * .62, 6, .5), (x, y), '#ffd7a8', 2))
logs = lambda pts, r=6.5: ''.join(log(x, y, r) for x, y in pts)
coins = lambda pts, r=5.5: ''.join(G(gem(ngon(x, y, r, 8, .4), (x, y), GOLD, 2.2, .6, -1)) for x, y in pts)
def wheat(xs, y=0): return ''.join(G(stick(x, y, x, y - 16, 1.6, '#b9803f') + F(((x-4.5, y-20), (x, y-13), (x, y-30)), GOLD, .25) + F(((x, y-13), (x+4.5, y-20), (x, y-30)), GOLD, -.2)) for x in xs)
def field(x, y, w, n): return G(''.join(F(((x+i*w/n, y), (x+(i+1)*w/n, y), (x+(i+1)*w/n+5, y+7), (x+i*w/n+5, y+7)), '#b9803f', .12 if i % 2 else -.14) for i in range(n)))
def pin(x, y, r, c1, c2):  # gefaltetes Windrad
    s = ''
    for i in range(4):
        a = i * math.pi / 2 + .35; q = lambda d, t: (x + r * d * math.cos(a + t), y + r * d * math.sin(a + t))
        s += F(((x, y), q(1, 0), q(.72, .78)), c1, .12 - .1 * i) + F(((x, y), q(.72, .78), q(.36, .95)), c2, .15 - .1 * i)
    return G(stick(x, y, x, y + r * 1.0, 1.5) + s) + coins([(x, y)], r * .13)
def banner(x, y, c=RED, h=20): return G(F(((x-5, y), (x, y), (x, y+h-4), (x-5, y+h)), c, .1) + F(((x, y), (x+5, y), (x+5, y+h), (x, y+h-4)), c, -.2)) + coins([(x, y + 6)], 2.4)
def boulder(k, c, seed=1, h=66):
    o = [(-48*k, 0), (-42*k, -30*k), (-22*k, -52*k), (4*k, -h*k), (24*k, -46*k), (40*k, -26*k), (47*k, 0)]; return G(gem(o, (-2*k, -18*k), c, 26*k, .55, 7*k), 'b')
def tunnel(x, k=1): return G(F(((x-14*k, 1), (x-14*k, -19*k), (x, -29*k), (x+14*k, -19*k), (x+14*k, 1)), INK)) + F(((x-8*k, 1), (x-8*k, -13*k), (x, -20*k), (x, 1)), '#ffd87a', .1) + F(((x, 1), (x, -20*k), (x+8*k, -13*k), (x+8*k, 1)), '#ffb84d') + G(stick(x-15*k, 1, x-15*k, -21*k, 6*k, WOOD) + stick(x+15*k, 1, x+15*k, -21*k, 6*k, WOOD) + stick(x-19*k, -19*k, x, -32*k, 6*k, WOOD) + stick(x, -32*k, x+19*k, -19*k, 6*k, WOOD))
def cart(x): return coins([(x-7, -17), (x+7, -17), (x, -21)], 5.5) + G(F(((x-14, -16), (x+2, -16), (x+1, -4), (x-10, -4)), '#7d6b9a', .12) + F(((x+2, -16), (x+14, -16), (x+10, -4), (x+1, -4)), '#7d6b9a', -.2)) + G(fan(ngon(x-6, -2, 4, 6), (x-6, -2), INK, 2) + fan(ngon(x+6, -2, 4, 6), (x+6, -2), INK, 2))
rail = lambda: G(F(((-68, 1), (68, 1), (68, 4), (-68, 4)), DARK, .1))
def crystal(x, y, s, c, r=0): return g(x, y, s / 20, G(F(((-7, 0), (-8, -12), (0, -24), (1, 2)), c, .35) + F(((1, 2), (0, -24), (8, -13), (7, 0)), c, -.12)), r)
def saw(x, y, r): return G(fan(ngon(x, y, r, 20, 0, r * .8), (x, y), GREY, 4)) + coins([(x, y)], r * .24)
def wheel(x, y, r):
    s = ''
    for i in range(8):
        a = i * math.pi / 4; q = lambda d, t: (x + d * math.cos(a + t), y + d * math.sin(a + t))
        s += F((q(r, 0), q(r, math.pi / 4), q(r*.8, math.pi / 4), q(r*.8, 0)), WOOD, .18 * math.cos(a + 2.4)) + F(((x, y), q(r*.84, .12), q(r*.84, -.12)), WOOD, .2 * math.cos(a + 2.4))
    return G(fan(ngon(x, y, r * .82, 8), (x, y), '#58b4c0', 3) + s, 'b') + coins([(x, y)], r * .2)
def water(): return G(''.join(F(((-68+i*9, 4 if i % 2 else 0), (-59+i*9, 0 if i % 2 else 4), (-59+i*9, 5 if i % 2 else 9), (-68+i*9, 9 if i % 2 else 5)), '#7ccbd6', .2 if i % 2 else -.1) for i in range(6)))
def tent(x, k, c, p=None): return g(x, 0, k, G(F(((-24, -2), (-3, 2), (0, -38)), c, .16) + F(((-3, 2), (8, 1), (0, -38)), INK) + F(((8, 1), (24, -4), (0, -38)), c, -.25) + F(((-3, 2), (-8, -1), (0, -38)), c, .4) + (pat(((-24, -2), (-3, 2), (0, -38)), p) if p else ''), 'b'))
def target(x): return G(stick(x-6, 2, x, -16, 2) + stick(x+6, 2, x, -16, 2)) + G(fan(ngon(x, -17, 10, 8, .4), (x, -17), STONE, 2)) + fan(ngon(x, -17, 6.5, 8, .4), (x, -17), RED, 2) + fan(ngon(x, -17, 2.8, 8, .4), (x, -17), GOLD, 1)
def shield(x, y, c=RED, k=1): return g(x, y, k, G(F(((-6, 0), (0, -2), (0, 14), (-6, 7)), c, .18) + F(((0, -2), (6, 0), (6, 7), (0, 14)), c, -.2)))
def kabuto(x, y, k, c=RED): return g(x, y, k, G(F(((-9, -8), (-24, -22), (-4, -17)), GOLD, .2) + F(((9, -8), (24, -22), (4, -17)), GOLD, -.12) + F(((-17, 0), (0, -20), (0, 0)), c, .16) + F(((0, 0), (0, -20), (17, 0)), c, -.18) + F(((-17, 0), (0, -7), (17, 0), (0, 4)), GOLD, .1)))
def statue(x): return G(prism(x - 7, 1, 14, 8, '#e9b9a8')) + crane(x - 1, -13, .27, GOLD)
def pillars(xs, y, h): return ''.join(G(F(((x-4, y), (x-4, y-h), (x, y-h), (x, y)), STONE, .1) + F(((x, y), (x, y-h), (x+4, y-h), (x+4, y)), STONE, -.25)) for x in xs)
def box(x, y, w, h, n=6, c=STONE): return G(pleat(x, y, w, h, n, c))
def steps(x, y, w, h=5, c='#e9b9a8'): return G(F(((-w/2+x, y), (-w/2+x+3, y-h), (x, y-h), (x, y)), c, .12) + F(((x, y), (x, y-h), (x+w/2-3, y-h), (x+w/2, y)), c, -.08))
def meadow(w): return G(F(((-w, 3), (-w*.5, -13), (0, 5)), GREEN, .12) + F(((-w*.5, -13), (w*.45, -14), (0, 5)), GREEN) + F(((w*.45, -14), (w, 3), (0, 5)), GREEN, -.15))
def pal(xs): return G(''.join(F(((x-5.5, 4), (x-5.5, -17), (x, -26), (x, 4)), WOOD, .15) + F(((x, 4), (x, -26), (x+5.5, -17), (x+5.5, 4)), WOOD, -.16) for x in xs))

BURG = [
 meadow(72) + G(prism(-18, -8, 36, 52, WOOD)) + G(stick(-16, -14, 2, -54, 2.5) + stick(-16, -56, 2, -12, 2.5)) + G(stick(-19, -58, -19, -84, 4) + stick(19, -58, 19, -84, 4)) + G(pleat(-24, -56, 48, 11, 8, DARK, 3)) + G(pyr(-22, -80, 44, 36, STRAW, 7), 'b') + gate(-2, -7, 12, 20) + pal((-62, -51, -40, -29)) + pal((29, 40, 51, 62)) + flag(1, -113),
 T(-17, -14, 34, 74, p='wellen') + flag(1, -143) + wall(-46, -2, 92, 38, 10) + T(-60, 2, 27, 48) + T(33, 2, 27, 48) + gate(0, 0, 20, 30) + win(-25, -14) + win(25, -14),
 T(-42, -22, 27, 62, r=PLUM) + T(15, -22, 27, 62, r=PLUM) + T(-18, -16, 36, 94, p='wellen') + flag(1, -169) + wall(-64, -2, 128, 42, 14) + T(-83, 2, 29, 58) + T(54, 2, 29, 58) + gate(0, 0, 22, 33) + win(-37, -15) + win(37, -15) + banner(-20, -39) + banner(20, -39),
 glow(0, -90, 98) + ''.join(T(x, y, 23, h, r=GOLD, p='stern') + flag(x + 12, y - h - 37, RED) for x, y, h in ((-55, -34, 74), (32, -34, 74), (-36, -30, 100), (13, -30, 100))) + T(-19, -24, 38, 108, p='wellen', k=1.6) + flag(1, -191) + wall(-54, -34, 108, 40, 12, '#ffd9c9') + rosette(0, -55, 13, 24, GOLD, '#fff0b8') + wall(-72, -2, 144, 40, 16) + T(-94, 2, 31, 62, p='punkte') + T(63, 2, 31, 62, p='punkte') + gate(0, 0, 26, 37) + win(-48, -14, 9, 14) + win(48, -14, 9, 14) + banner(-27, -36, h=24) + banner(27, -36, h=24) + steps(0, 5, 54, 4),
]
ROCK = '#a77fb4'
MINE = [
 boulder(.74, ROCK) + G(F(((-14, 1), (-12, -16), (-1, -25), (12, -15), (13, 1)), INK)) + F(((-14, 1), (-12, -16), (-1, -25), (-6, 1)), '#6b3a72') + G(stick(26, 1, 42, -26, 3.5, WOOD)) + G(F(((27, -29), (42, -29), (41, -24)), GREY, .3) + F(((42, -29), (56, -17), (41, -24)), GREY, -.15)) + G(gem(ngon(24, -5, 7, 6), (24, -5), ROCK, 4)),
 boulder(1, ROCK) + tunnel(-2, 1) + coins([(34, -5), (45, -5), (40, -14)], 6.5),
 boulder(1.16, ROCK) + crystal(-34, -46, 18, GOLD, -30) + crystal(26, -50, 17, GOLD, 28) + tunnel(-15, 1.12) + tunnel(28, .78) + rail() + cart(55) + coins([(-48, -4), (-59, -4), (-53, -13)], 6),
 glow(0, -50, 68) + ''.join(crystal(*a) for a in ((-50, -44, 24, GOLD, -42), (-34, -64, 28, '#8fd8e4', -26), (-10, -80, 32, GOLD, -6), (18, -76, 30, '#8fd8e4', 14), (38, -54, 26, GOLD, 34))) + boulder(1.3, '#b58ac4') + tunnel(0, 1.4) + wheel(0, -60, 14) + rail() + cart(49) + cart(-50) + coins([(27, -4), (-26, -4)], 5),
]
HALLE = [
 house(-36, 0, 70, 24, 22, '#e0935f', STRAW) + shield(6, -21, RED, .9) + shield(22, -21, BLUE, .9),
 steps(0, 2, 92, 7) + box(-34, -5, 68, 30) + pillars((-31, 31), -5, 29) + gate(-3, -5, 14, 22) + win(-20, -15, 7, 11) + eaves(0, -31, 80, 26, BLUE, 'wellen', .4) + coins([(0, -40)], 5.5),
 steps(0, 3, 120, 6) + steps(0, -3, 100, 6, STONE) + box(-22, -50, 44, 26, 4) + win(-11, -61, 6, 9) + win(11, -61, 6, 9) + eaves(0, -72, 60, 22, BLUE, 'wellen', .3) + flag(0, -92) + box(-42, -8, 84, 34, 8) + pillars((-39, -20, 20, 39), -8, 33) + gate(0, -8, 15, 25) + eaves(0, -38, 100, 22, BLUE, 'wellen', .6) + coins([(0, -46)], 5.5) + statue(-59) + statue(59),
 glow(0, -60, 70) + steps(0, 4, 138, 6) + steps(0, -2, 118, 6, STONE) + box(-13, -76, 26, 16, 2) + eaves(0, -88, 40, 20, GOLD, 'stern', .16) + flag(0, -105, RED) + box(-24, -47, 48, 24, 4) + win(-12, -55, 6, 8) + win(12, -55, 6, 8) + eaves(0, -66, 64, 17, GOLD, 'stern', .55) + box(-46, -7, 92, 32, 8) + pillars((-43, -25, 25, 43), -7, 31) + gate(0, -7, 16, 26) + banner(-34, -34, BLUE, 18) + banner(34, -34, BLUE, 18) + eaves(0, -36, 112, 20, RED, 'wellen', .6) + coins([(0, -44)], 6) + statue(-62) + statue(62),
]
stack = lambda x, y, n: G(''.join(F(((x, y-5*i), (x, y-5*i-5), (x+26, y-5*i-5), (x+26, y-5*i)), '#eba66c', .2 if i % 2 else -.05) for i in range(n)))
PLANK = '#e0935f'
WALD = [
 G(stick(-34, 0, -34, -32, 5) + stick(8, 0, 8, -28, 5)) + G(F(((-46, -28), (-18, -48), (-8, -27)), GREEN, .15) + F(((-18, -48), (16, -46), (-8, -27)), GREEN, -.02) + F(((16, -46), (22, -23), (-8, -27)), GREEN, -.2), 'b') + logs([(-22, -6), (-9, -6), (-15.500, -17)]) + G(prism(27, 1, 20, 9, WOOD)) + G(stick(36, -8, 48, -32, 3.5)) + G(F(((40, -38), (50, -33), (43, -24)), GREY, .3) + F(((50, -33), (58, -28), (43, -24)), GREY, -.1)),
 house(-38, 0, 72, 30, 22, PLANK, PLUM, p='punkte', door=False) + saw(-21, -16, 13) + win(12, -11, 9, 13) + logs([(41, -6), (54, -6), (47.500, -17)]),
 G(prism(4, -58, 11, 28, ROCK)) + house(-34, 0, 62, 54, 24, PLANK, PLUM, p='punkte', door=False) + wheel(-46, -20, 20) + saw(-17, -16, 13) + win(-19, -40) + win(9, -34) + win(9, -12) + water() + stack(33, 1, 4) + logs([(39, -26), (52, -26), (45.500, -37)]),
 glow(0, -46, 64) + G(prism(-6, -72, 12, 30, ROCK)) + cloud(-14, -103, .36, thread=0) + house(-40, 0, 58, 66, 22, PLANK, RED, p='wellen', door=False) + house(10, 1, 54, 32, 18, '#d9855a', RED, p='wellen', door=False) + wheel(-49, -22, 22) + saw(-22, -18, 14) + win(-26, -52) + win(4, -48) + win(4, -26) + saw(22, -15, 10) + win(47, -13) + water() + stack(36, 5, 2) + logs([(6, 0), (19, 0), (12.500, -11)]) + flag(14, -88, GOLD),
]
def silo(x, h): return G(prism(x - 9, 0, 18, h, GREY) + pyr(x - 9, -h, 18, 17, RED, 3))
barn = lambda x, k=1, p=None: g(x, 0, k, house(-30, 0, 58, 30, 25, '#e2574f', STONE, .52, p, False) + G(F(((-23, -1), (-23, -20), (-15, -20), (-15, 0)), STONE, .1) + F(((-15, 0), (-15, -20), (-7, -20), (-7, 0)), STONE, -.12)) + F(((-23, -20), (-15, -10), (-7, -20)), '#e2574f', .1) + F(((-23, -1), (-15, -10), (-7, 0)), '#e2574f', -.1) + win(-15, -29, 7, 10) + win(13, -11, 8, 10))
HOF = [
 house(-36, 0, 50, 20, 24, STONE, STRAW, .5) + field(21, -3, 28, 6) + wheat((27, 37, 47)),
 barn(-18) + field(20, -3, 40, 8) + wheat((26, 36, 46, 56)),
 silo(-54, 58) + barn(-12, 1.12) + field(28, -14, 32, 6) + wheat((35, 45, 55), -11) + field(25, 1, 40, 8) + wheat((31, 41, 51, 61), 4),
 glow(0, -46, 64) + G(F(((36, 0), (42, -58), (49, -58), (49, 2)), STONE, .1) + F(((49, 2), (49, -58), (56, -58), (63, -1)), STONE, -.25), 'b') + G(pyr(41, -56, 16, 20, RED, 4)) + win(47, -22, 8, 12) + pin(49, -64, 28, GOLD, RED) + silo(-60, 72) + silo(-43, 58) + barn(-6, 1.18, 'wellen') + field(-68, 4, 36, 8) + wheat((-61, -51, -41), 7) + field(24, 4, 42, 8) + wheat((31, 41, 51, 61), 7),
]
S2 = '#d9def0'
KASERNE = [
 tent(-22, 1.12, BLUE, 'wellen') + tent(17, .88, '#6fb1c9') + target(48) + G(pleat(-62, 4, 16, 12, 4, WOOD, 5)) + flag(-22, -40, RED),
 T(-46, 1, 26, 46, S2, BLUE) + wall(-22, 0, 50, 30, 6, S2) + gate(5, 1, 15, 22) + shield(-12, -24) + shield(21, -24) + target(51),
 T(-13, -14, 26, 46, S2, BLUE, 'wellen') + flag(1, -101, RED) + wall(-36, -1, 72, 34, 8, S2) + T(-56, 2, 25, 40, S2, BLUE) + T(31, 2, 25, 40, S2, BLUE) + gate(0, 0, 18, 26) + shield(-22, -28) + shield(22, -28),
 glow(0, -46, 64) + T(-39, -28, 22, 36, S2, RED, 'stern') + T(17, -28, 22, 36, S2, RED, 'stern') + flag(-27, -98) + flag(29, -98) + wall(-30, -28, 60, 26, 8, '#c4cce6') + wall(-48, -1, 96, 34, 12, S2) + T(-70, 2, 27, 44, S2, BLUE, 'wellen') + T(43, 2, 27, 44, S2, BLUE, 'wellen') + gate(0, 1, 20, 29) + kabuto(0, -42, 1) + banner(-27, -31) + banner(27, -31),
]
GEBAEUDE = dict(burg=BURG, mine=MINE, halle=HALLE, wald=WALD, hof=HOF, kaserne=KASERNE)
GERUEST = G(''.join(stick(x, 4, x, -84, 4.5, '#dfa06b') for x in (-54, -18, 18, 54)) + ''.join(stick(-60, y, 60, y, 5, WOOD) for y in (-74, -44, -14)) + stick(-52, -43, -20, -15, 3, '#dfa06b') + stick(20, -73, 52, -45, 3, '#dfa06b')) + crane(-36, -80, .42, STONE)

# ---- Landschaft: Diorama aus ausgeschnittenen Bögen (Kirigami) ----
_n = [0]
def verlauf(a, b):  # senkrechter Farbverlauf, damit die Bögen von hinten beleuchtet wirken
    _n[0] += 1; k = f'v{_n[0]}'; return f'<defs><linearGradient id="{k}" x2="0" y2="1"><stop stop-color="{a}"/><stop offset="1" stop-color="{b}"/></linearGradient></defs>', f'url(#{k})'
def bogen(d, c, c2=None, f='c'):  # ein Bogen Papier mit heller Schnittkante und tiefem Schatten
    s, u = verlauf(c, c2 or c)
    return s + f'<g filter="url(#{f})"><path d="{d}" fill="{mix(c, "#fff6ea", .62)}" fill-rule="evenodd" transform="translate(-.9 -1.5)"/><path d="{d}" fill="{u}" fill-rule="evenodd"/></g>'
def glatt(p, zu=True):  # weiche Schnittlinie durch Punkte
    n = len(p); q = lambda i: p[i % n] if zu else p[max(0, min(n - 1, i))]; d = f'M{p[0][0]:.1f} {p[0][1]:.1f}'
    for i in range(n if zu else n - 1):
        a, b, c, e = q(i - 1), q(i), q(i + 1), q(i + 2); d += f'C{b[0]+(c[0]-a[0])/6:.1f} {b[1]+(c[1]-a[1])/6:.1f} {c[0]-(e[0]-b[0])/6:.1f} {c[1]-(e[1]-b[1])/6:.1f} {c[0]:.1f} {c[1]:.1f}'
    return d + ('z' if zu else '')
def loch(x, y, k, d, c='#ffd98a', r=0):  # Ausschnitt, durch den Licht fällt
    return f'<g transform="translate({x:.1f} {y:.1f}) rotate({r}) scale({k})"><path d="{d}" fill="#5a2440"/><path d="{d}" fill="{c}" transform="translate(.9 .5) scale(.84 .9)"/></g>'
BLATT, TANNE, TOR, RAUTE = 'M0 0Q-5-7 0-16 5-7 0 0z', 'M0-17L6-7H3L7 0H-7L-3-7H-6z', 'M-5 0v-9a5 5 0 0110 0v9z', 'M0 0L-5-8 0-16 5-8z'
def himmel(w, h, cx, cy, k=1):  # ineinanderliegende Wolkenbögen um die Sonne
    o = f'<rect x="-30" y="-30" width="{w+60}" height="{h+60}" fill="#ffe9ae"/>' + glow(cx, cy, 150 * k)
    o += ''.join(loch(cx + 60*k*math.cos(a), cy + 60*k*math.sin(a), 1.05*k, BLATT, '#ffb85c', a * 180 / math.pi + 90) for a in (i * math.pi / 10 for i in range(20))) + rosette(cx, cy, 47 * k, 36, '#fff3c4', '#ffdc86')
    for r, c, m, f in ((104, '#ffcf83', 9, .3), (140, '#ffb06c', 10, 1.1), (180, '#f58d67', 11, .2), (224, '#e26d70', 12, .8), (272, '#bd547c', 13, .1), (326, '#8f4680', 14, .6)):
        pts = []
        for i in range(m * 8):
            a = i * 2 * math.pi / (m * 8); q = r * k * (.93 + .1 * abs(math.sin(a * m / 2 + f)) + .035 * math.sin(3 * a + f)); pts.append(f'{cx+q*math.cos(a)*.94:.1f} {cy+q*math.sin(a):.1f}')
        o += bogen(f'M-40-40H{w+40}V{h+40}H-40z M' + 'L'.join(pts) + 'z', c, tone(c, .14))
    return o
def gipfel(p, base, c, c2, schnee=(), n=4):  # Bergkette aus einem Bogen, mit aufgestellten Winkelschnitten
    o = bogen('M-40 %s L' % base + ' '.join(f'{x} {y}' for x, y in p) + f' 440 {base}z', c, c2)
    for x, y in schnee: o += G(F(((x, y), (x-24, y+31), (x-14, y+27), (x-7, y+38), (x, y+28)), '#fff4e8', .1) + F(((x, y), (x, y+28), (x+8, y+39), (x+14, y+28), (x+25, y+32)), '#fff4e8', -.2))
    for x, y in p[1::2]:
        for i in range(n):
            w, z = 9 + i * 8, y + (42 if (x, y) in schnee else 18) + i * 13
            o += f'<path d="M{x-w} {z+w*.8:.1f}L{x} {z-2}L{x+w} {z+w*.8:.1f}L{x} {z+4.5}z" fill="{tone(c, -.42)}"/><path d="M{x-w} {z+w*.8:.1f}L{x} {z+1}L{x+w} {z+w*.8:.1f}L{x} {z+4.5}z" fill="{tone(c, .3)}"/>'
    return o
def baum(x, y, k, c='#3fa184', art=0, spur=1):  # aus dem Boden geschnitten und hochgeklappt: das Loch bleibt sichtbar
    h = [(0, -62), (10, -44), (5.5, -45), (15, -28), (8, -30), (20, -9), (3, -12), (3, 0), (0, 0)] if art == 0 else [(0, -64), (11, -56), (19, -40), (20, -26), (13, -14), (3, -11), (3, 0), (0, 0)]
    l = [(-a, b) for a, b in h]; s = ''
    if spur: s += f'<polygon points="{pt(l + h[::-1])}" transform="translate(5 1) skewX(-14) scale(1 -.34)" fill="#0f3438" opacity=".62"/>'
    s += f'<g filter="url(#b)"><polygon points="{pt(l + h[::-1])}" fill="#fff6ea" transform="translate(-.8 -1.2)"/>' + F(l, c, .17) + F(h, c, -.2) + '</g>'
    for i, z in enumerate((-20, -33, -45)[:2 if art == 0 else 3]):
        w = (11, 7, 0)[i] if art == 0 else (13, 13, 8)[i]
        for d in (-1, 1): s += f'<path d="M0 {z+4}Q{d*w*.4} {z-3} {d*w} {z-5}Q{d*w*.7} {z+2} 0 {z+4}z" fill="{"#ffe2a0" if art else tone(c, -.5)}"/>'
    return g(x, y, k, s)
def gras(x0, x1, y, c, seed, h=9):  # eingeschnittener, aufgestellter Grasstreifen
    r = random.Random(seed); d, x = f'M{x0} {y+6}V{y}', x0
    while x < x1: w = r.uniform(4, 8); d += f'Q{x+w*.35:.1f} {y-h*.4:.1f} {x+w*r.uniform(.2,.9):.1f} {y-r.uniform(.5,1)*h:.1f}Q{x+w*.8:.1f} {y-h*.3:.1f} {x+w:.1f} {y}'; x += w
    return bogen(d + f'V{y+6}z', tone(c, .1), f='a')
def terrasse(yb, yf, yc, c, d, form, seed, takt=21):  # Stufe einer Pop-up-Karte: Boden, Kante, Ausschnitte, Treppe
    q = lambda x, k=.93: 195 + (x - 195) * k; a, b, m = 156, 234, yf - 9; o = gras(-30, 420, yb, c, seed)
    def flaeche(p, k1, k2): s, u = verlauf(tone(c, k1), tone(c, k2)); return s + f'<polygon points="{pt(p)}" fill="{u}"/>'
    kante = lambda x0, x1, y: f'<path d="M{x0} {y}H{x1}" stroke="{mix(c, "#fff6ea", .7)}" stroke-width="1.5"/>'
    o += flaeche([(q(a), yb), (q(b), yb), (b, m), (a, m)], -.12, .1) + flaeche([(a, m), (b, m), (b, yc), (a, yc)], -.3, -.5)
    o += F(((q(172), yb), (q(218), yb), (220, m), (170, m)), '#ffdfae', .08); n, s = 5, (yc - m) / 5
    for i in range(n): w = 25 + i * 1.6; o += F(((195-w, m+i*s), (195+w, m+i*s), (195+w, m+i*s+s*.55), (195-w, m+i*s+s*.55)), '#ffdfae', -.24) + F(((195-w, m+i*s+s*.55), (195+w, m+i*s+s*.55), (195+w+1.6, m+(i+1)*s), (195-w-1.6, m+(i+1)*s)), '#ffdfae', .16)
    for x0, x1, e, seite in ((-30, a, d[0], a), (b, 420, d[1], b)):
        y = yf + e; o += flaeche([(q(x0), yb), (q(x1), yb), (x1, y), (x0, y)], -.1, .16) + flaeche([(x0, y), (x1, y), (x1, yc), (x0, yc)], -.2, -.42)
        z = 195 + (seite - 195) * .96; o += F(((seite, y), (z, m), (z, yc), (seite, yc)), c, -.52 if seite == a else -.06) + kante(x0, x1, y)
        x = x0 + 10
        while x < x1 - 8: o += loch(x, y + 27, 1, form); x += takt
    return f'<g filter="url(#c)">{o}</g>'
def zweig(x, y, k, r, c, n=7):  # Farn mit ausgeschnittenen Blattadern
    s = f'M-1.500 4L-.5 {-n*13} .5 {-n*13} 1.500 4z'
    for i in range(n):
        l, z = 27 - i * 2.6, -i * 12 - 4
        for d in (-1, 1): s += f'M0 {z}Q{d*l*.35:.1f} {z-14} {d*l:.1f} {z-l*.62:.1f}Q{d*l*.75:.1f} {z+3} 0 {z}z M{d*4} {z-2.5:.1f}Q{d*l*.45:.1f} {z-8.5:.1f} {d*l*.8:.1f} {z-l*.48:.1f}Q{d*l*.5:.1f} {z-4.5:.1f} {d*4} {z-2.5:.1f}z'
    return g(x, y, k, bogen(s + f'M0 {-n*12}Q-7 {-n*12-10} 0 {-n*12-24} 7 {-n*12-10} 0 {-n*12}z', c, f='b'), r)
def reh(x, y, k, c='#c97c4a'):
    return g(x, y, k, G(F(((-17, -26), (8, -27), (10, -14), (-15, -13)), c, .1) + F(((8, -27), (17, -44), (21, -41), (10, -14)), c, -.06) + F(((14, -44), (27, -41), (28, -37), (19, -36)), c, .16) + F(((15, -44), (10, -50), (18, -46)), c, -.2) + ''.join(F(((a, -15), (a+4, -15), (a+2.5, 0), (a+.5, 0)), c, e) for a, e in ((-15, .1), (-10, -.2), (4, .06), (7, -.22))) + F(((-17, -26), (-23, -20), (-15, -20)), '#fff4e8'), 'b') + f'<path d="M18-45L15-59M16.500-52L10-57M19-45L25-59M22-52L29-55" stroke="{DARK}" stroke-width="1.700" fill="none"/>' + F(((20, -41), (22, -42.500), (24, -41), (22, -40)), INK))

def ebenen():  # von hinten nach vorn; jede wird ein eigenes Bild und bekommt im Spiel eine eigene Tiefe
    B1, B2, B3, B4 = '#4bb199', '#3b9b88', '#2f8577', '#286f69'
    yield himmel(390, 560, 195, 104)
    yield gipfel([(-20, 196), (48, 150), (98, 206), (146, 132), (214, 214), (262, 168), (296, 200), (344, 136), (420, 214)], 330, '#c0668f', '#f0a08c', ((146, 132), (344, 136)), 5) + cloud(8, 92, .95) + cloud(300, 74, .85)
    yield gipfel([(-10, 226), (20, 196), (84, 246), (112, 222), (190, 262), (252, 214), (318, 252), (372, 200), (430, 250)], 340, '#7c4a8d', '#a9628f', (), 4) + crane(84, 142, .56, STONE, -6, 400) + crane(322, 128, .46, RED, 4, 400) + crane(272, 176, .32, BLUE, 0, 700)
    yield bogen(glatt([(-40, 262), (10, 240), (70, 250), (130, 236), (200, 246), (270, 234), (330, 248), (390, 236), (440, 252)], False) + 'V340H-40z', '#6cc3a4', '#4bb199') + ''.join(baum(x, y, k, '#5cb899', a, 0) for x, y, k, a in ((14, 250, .4, 0), (34, 252, .52, 0), (58, 254, .36, 1), (336, 254, .4, 1), (358, 250, .54, 0), (381, 250, .42, 0))) + terrasse(258, 298, 350, B1, (-4, -2), TOR, 3) + baum(134, 292, .0, B1) + baum(24, 290, .5, B2, 1) + baum(368, 290, .52, B2, 1)
    yield terrasse(312, 346, 420, B2, (4, 0), TANNE, 5, 23) + baum(149, 344, .42, B1) + baum(243, 340, .4, B1, 1)
    yield terrasse(402, 446, 520, B3, (3, 6), BLATT, 7, 16) + baum(148, 444, .54, B2, 1) + baum(240, 446, .44, B2)
    yield terrasse(496, 541, 600, B4, (3, -3), RAUTE, 9, 17) + baum(20, 536, .8, B2) + baum(366, 530, 1.05, B2, 0) + baum(334, 524, .72, B1, 1) + baum(262, 526, .62, B2, 0) + reh(300, 534, .62)
    R = '#54285c'; o = []
    for i in range(80):
        a = i / 80 * 4; e, u = int(a), a - int(a); w = 5 * abs(math.sin(i * math.pi / 4 + .6)) + 2 * math.sin(i * 1.1)
        o.append([(6 + u * 378, 8 + w), (384 - w, 8 + u * 541), (384 - u * 378, 549 - w), (6 + w, 549 - u * 541)][e])
    yield bogen('M-60-60H450V640H-60z M' + 'L'.join(f'{x:.1f} {y:.1f}' for x, y in o) + 'z', R, '#3b1a45') + zweig(-4, 4, .62, 128, R) + zweig(22, -6, .5, 158, '#6d3872', 6) + zweig(394, 2, .66, -126, R) + zweig(366, -6, .5, -160, '#6d3872', 6) + zweig(398, 566, .82, -40, R) + zweig(374, 566, .55, -12, '#6d3872') + zweig(-6, 566, .56, 34, R, 6) + ''.join(loch(x, 558, .5, BLATT, '#ffb872') for x in range(28, 370, 14))
def buehne():
    b = himmel(390, 240, 195, 92, .92) + gipfel([(-20, 150), (60, 88), (128, 150), (178, 118), (232, 156), (330, 84), (420, 150)], 220, '#c0668f', '#f0a08c', ((60, 88), (330, 84))) + cloud(28, 66, .7) + cloud(300, 60, .66) + crane(120, 56, .5, STONE, -5, 300) + crane(274, 44, .4, RED, 5, 300)
    b += gipfel([(-10, 160), (18, 142), (90, 180), (130, 160), (210, 184), (280, 152), (340, 178), (380, 146), (430, 170)], 230, '#7c4a8d', '#a9628f', (), 3)
    b += bogen(glatt([(-40, 184), (40, 168), (120, 178), (200, 168), (290, 178), (360, 166), (440, 184)], False) + 'V260H-40z', '#6cc3a4', '#4bb199') + gras(-30, 420, 190, '#4bb199', 4, 10)
    s, u = verlauf('#3b9b88', '#5cc0a5'); b += f'<g filter="url(#c)">{s}<path d="M-20 192H410V229H-20z" fill="{u}"/></g><path d="M-20 229H410" stroke="#d9f0e0" stroke-width="1.500"/><path d="M-20 229.700H410V250H-20z" fill="#1f5f5b"/>'
    return b + ''.join(baum(*a) for a in ((26, 216, 1.15, '#3b9b88', 0, 0), (66, 206, .8, '#4bb199', 1, 0), (362, 216, 1.2, '#3b9b88', 0, 0), (322, 206, .85, '#4bb199', 1, 0)))
def karte():  # Schlucht aus Papierbögen, lässt sich nahtlos untereinander legen
    H = 560; o = f'<rect x="-10" y="-10" width="410" height="{H+20}" fill="#1c5452"/>'
    for w, c, m, f in ((118, '#226260', 4, .4), (82, '#27706b', 5, 1.4), (47, '#2d7d74', 6, .2), (17, '#358b7d', 7, 2)):
        for s in (-1, 1):
            p = [(195 + s * (195 - w - 9 * abs(math.sin(math.pi * m * y / H + f)) - 13 * math.sin(2 * math.pi * y / H + f * 2 + s)), y) for y in range(-140, H + 141, 7)]
            o += bogen(f'M{195+s*260} -140L' + 'L'.join(f'{x:.1f} {y}' for x, y in p) + f'L{195+s*260} {H+140}z', c)
    return o
def symbol(): return himmel(180, 180, 90, 72, .82) + bogen(glatt([(-40, 146), (20, 128), (90, 138), (160, 126), (220, 146)], False) + 'V220H-40z', '#4bb199', '#3b9b88') + g(90, 160, .84, BURG[2]) + bogen(glatt([(-40, 160), (20, 166), (90, 171), (160, 166), (220, 160)], False) + 'V220H-40z', '#54285c')

# ---- Gegner ----
def eye(x, y, r, wild=1, c='#fff8ea'):  # sechseckiges Auge, schaut zur Mitte
    d = (60 - x) * .1; s = 1 if x <= 60 else -1
    o = G(F(ngon(x, y, r, 6, .52), c)) + F(ngon(x + d, y + r*.14, r*.58, 6, .52), '#34153c') + F(((x+d+r*.05, y-r*.32), (x+d+r*.36, y-r*.1), (x+d+r*.05, y+r*.05)), '#ffffff')
    return o + (G(F(((x-s*r*1.25, y-r*1.45), (x+s*r*1.15, y-r*.5), (x+s*r*.9, y-r*.05), (x-s*r*1.15, y-r*.8)), INK, .06)) if wild else '')
def cyc(x, y, r): return G(F(ngon(x, y, r, 8, .39), '#fff8ea')) + F(ngon(x, y+2, r*.55, 6, .52), '#34153c') + F(((x+1, y-4), (x+6, y-1), (x+1, y+2)), '#ffffff') + G(F(((x-r*1.2, y-r*1.2), (x, y-r*.5), (x, y-r*.05), (x-r*1.1, y-r*.65)), INK, .08) + F(((x+r*1.2, y-r*1.2), (x, y-r*.5), (x, y-r*.05), (x+r*1.1, y-r*.65)), INK, -.1))
def maul(x, y, w, h, n=3):
    o = [(x-w/2, y), (x+w/2, y), (x+w*.26, y+h), (x-w*.26, y+h)]; s = w * .8 / n
    return G(F(o, '#6b1f45')) + F(((x-w*.18, y+h*.62), (x+w*.18, y+h*.62), (x+w*.2, y+h), (x-w*.2, y+h)), '#f0708a') + ''.join(F(((x-w*.4+i*s, y), (x-w*.4+(i+1)*s, y), (x-w*.4+(i+.5)*s, y+h*.42)), '#fff8ea') for i in range(n))
def mir(p): return [(120 - x, y) for x, y in p]
def ohr(p, c, c2=None, f=.5):  # Ohr und sein Spiegelbild
    m = [sum(q[0] for q in p) / 3, sum(q[1] for q in p) / 3]; i = [(m[0] + (x - m[0]) * f, m[1] + (y - m[1]) * f) for x, y in p]
    return G(F(p, c, .12) + (F(i, c2) if c2 else '')) + G(F(mir(p), c, -.2) + (F(mir(i), c2, -.12) if c2 else ''))
KOPF = [(30, 28), (60, 20), (90, 28), (108, 56), (102, 88), (80, 110), (40, 110), (18, 88), (12, 56)]
def gegner(n):
    if n == 0:  # Wecker
        c = '#f4b73a'; return G(stick(36, 96, 26, 116, 8) + stick(84, 96, 94, 116, 8)) + G(stick(60, 26, 60, 10, 5) + fan(ngon(60, 7, 8, 6), (60, 7), DARK, 4)) + G(fan([(14, 30), (22, 8), (42, 6), (50, 20)], (30, 14), RED, 9)) + G(fan([(106, 30), (98, 8), (78, 6), (70, 20)], (90, 14), RED, 9)) + G(gem(ngon(60, 66, 46, 12, .26), (60, 66), c, 16, .74, 2), 'b') + cyc(60, 56, 17) + maul(60, 82, 34, 16)
    if n == 1:  # Couchkobold mit Fernbedienung
        c = '#7db84c'; return ohr([(26, 44), (4, 4), (50, 26)], c, '#f0a3a0') + G(gem(KOPF, (60, 66), c, 17, .62, 5), 'b') + eye(42, 58, 11) + eye(78, 58, 11) + maul(60, 82, 40, 17, 4) + G(prism(88, 116, 18, 30, INK)) + coins([(94, 94), (94, 102)], 2.4)
    if n == 2:  # Krümel: gefalteter Stern
        c = '#ea8a42'; return G(fan(ngon(60, 64, 54, 20, .15, 37), (60, 64), c, 20), 'b') + eye(36, 54, 9) + eye(60, 46, 9.5, 0) + eye(84, 54, 9) + maul(60, 76, 36, 17)
    if n == 3:  # Schweinehund
        c = '#f08fa0'; return G(gem(KOPF, (60, 64), c, 17, .62, 5), 'b') + G(F(((14, 22), (46, 20), (24, 42)), c, .22) + F(((14, 22), (24, 42), (12, 58)), c, -.12)) + G(F(((106, 22), (74, 20), (96, 42)), c, .05) + F(((106, 22), (96, 42), (108, 58)), c, -.3)) + eye(43, 53, 10.5) + eye(77, 53, 10.5) + maul(60, 91, 38, 15, 2) + G(gem([(42, 72), (60, 65), (78, 72), (76, 87), (60, 92), (44, 87)], (60, 79), '#ffbcc4', 8, .72, 0)) + F(((50, 75), (55, 77), (54, 85), (49, 82)), '#8f2f55') + F(((70, 75), (65, 77), (66, 85), (71, 82)), '#8f2f55')
    if n == 4:  # Krähe
        c = '#6a5aa6'; return G(F(((40, 60), (0, 30), (30, 96)), c, .08) + F(((0, 30), (4, 62), (30, 96)), c, -.2) + F(((80, 60), (120, 30), (90, 96)), c, -.22) + F(((120, 30), (116, 62), (90, 96)), c, -.38)) + G(F(((44, 100), (60, 122), (60, 98)), c, -.1) + F(((60, 98), (60, 122), (76, 100)), c, -.35)) + G(gem([(36, 26), (60, 14), (84, 26), (96, 54), (86, 92), (60, 108), (34, 92), (24, 54)], (60, 60), c, 16, .6, 5), 'b') + eye(43, 48, 11.5) + eye(77, 48, 11.5) + G(F(((46, 62), (60, 56), (60, 88)), GOLD, .2) + F(((60, 56), (74, 62), (60, 88)), GOLD, -.25)) + G(fan(ngon(98, 22, 12, 8, .4), (98, 22), RED, 4)) + F(((95, 15), (101, 15), (99, 24), (97, 24)), '#fff8ea') + F(((96, 26), (100, 26), (100, 29.5), (96, 29.5)), '#fff8ea')
    if n == 5:  # Wäscheberg
        def lage(p, c, q=None): return G(fan(p, (sum(x for x, y in p) / len(p), sum(y for x, y in p) / len(p)), c, 7) + (pat(p, q) if q else ''))
        return lage([(2, 114), (12, 82), (60, 74), (108, 82), (118, 114)], '#4fa9c2', 'wellen') + lage([(12, 88), (24, 58), (62, 50), (98, 60), (110, 90), (60, 100)], '#f3a45c', 'punkte') + lage([(24, 66), (38, 30), (62, 22), (86, 34), (98, 68), (60, 76)], '#5fb7cd') + G(F(((44, 30), (48, 4), (60, 4), (60, 24)), '#fff8ea', .1) + F(((60, 4), (60, 24), (74, 22), (82, 12)), '#fff8ea', -.18) + F(((47, 12), (60, 12), (60, 17), (46, 17)), RED)) + eye(46, 52, 10.5) + eye(76, 52, 10.5) + maul(60, 80, 42, 17, 4)
    if n == 6:  # Scrollschlange: gefalteter Streifen
        c = '#43a88c'; p = [(112, 92), (92, 112), (74, 90), (54, 114), (34, 88), (16, 108), (12, 74), (40, 78), (58, 60)]; o = ''
        for i, (a, b) in enumerate(zip(p, p[1:])): o += G(F(((a[0], a[1]-9), (a[0], a[1]+9), (b[0], b[1]+9), (b[0], b[1]-9)), c, .16 if i % 2 else -.2) + pat(((a[0], a[1]-9), (a[0], a[1]+9), (b[0], b[1]+9), (b[0], b[1]-9)), 'stern', .3))
        return G(F(((104, 90), (124, 74), (114, 98)), GOLD, .1)) + o + G(gem([(32, 20), (60, 8), (92, 18), (102, 42), (80, 66), (48, 68), (26, 46)], (63, 38), c, 14, .62, 4), 'b') + eye(48, 33, 10.5) + eye(78, 33, 10.5) + maul(63, 50, 32, 12, 2) + G(F(((60, 62), (66, 62), (68, 78), (63, 73), (57, 79)), RED))
    if n == 7:  # Königin
        c = '#b9569f'; return G(F(((60, 40), (6, 116), (34, 118)), c, .2) + F(((60, 40), (34, 118), (60, 114)), c, -.1) + F(((60, 40), (60, 114), (86, 118)), c, .02) + F(((60, 40), (86, 118), (114, 116)), c, -.32) + pat(((60, 40), (6, 116), (114, 116)), 'stern', .35), 'b') + G(gem([(30, 44), (60, 34), (90, 44), (98, 68), (80, 92), (40, 92), (22, 68)], (60, 64), '#d77ab8', 13, .64, 4), 'b') + eye(43, 60, 10.5) + eye(77, 60, 10.5) + maul(60, 77, 30, 12, 2) + G(pleat(28, 42, 64, 14, 8, GOLD, 14)) + coins([(36, 13), (52, 13), (68, 13), (84, 13)], 3.6) + G(F(((60, 30), (65, 35), (60, 41), (55, 35)), RED, .1))
    if n == 8:  # Geist
        c = '#dcd8f4'; return G(gem([(60, 10), (88, 22), (98, 52), (104, 108), (88, 98), (74, 114), (60, 100), (46, 114), (32, 98), (16, 108), (22, 52), (32, 22)], (60, 56), c, 15, .55, 4), 'b') + G(F(((20, 62), (0, 48), (18, 80)), c, .1) + F(((100, 62), (120, 48), (102, 80)), c, -.25)) + eye(44, 48, 11.5) + eye(76, 48, 11.5) + maul(60, 68, 28, 18, 2)
    if n == 9:  # Ritter mit Samuraihelm
        c = '#8f97bd'; return G(gem(KOPF, (60, 68), c, 15, .66, 4), 'b') + F(((22, 56), (60, 62), (98, 56), (94, 80), (60, 84), (26, 80)), INK) + eye(44, 68, 9, 0, '#ffe08a') + eye(76, 68, 9, 0, '#ffe08a') + G(pleat(38, 104, 44, 12, 8, c, 3)) + G(F(((40, 34), (6, 0), (54, 22)), GOLD, .22) + F(((80, 34), (114, 0), (66, 22)), GOLD, -.14)) + G(F(((4, 58), (60, 10), (60, 48)), RED, .14) + F(((60, 48), (60, 10), (116, 58)), RED, -.2) + F(((4, 58), (60, 44), (60, 62)), RED, .32) + F(((60, 44), (116, 58), (60, 62)), RED, -.04) + pat(((4, 58), (60, 10), (116, 58), (60, 44)), 'wellen'), 'b')
    if n == 10:  # Eule
        c = '#8560ac'; return ohr([(26, 40), (14, 2), (56, 24)], c, GOLD, .4) + G(gem([(24, 32), (60, 20), (96, 32), (104, 68), (92, 104), (60, 116), (28, 104), (16, 68)], (60, 66), c, 16, .6, 5), 'b') + G(F(((20, 58), (8, 92), (34, 106)), c, .12) + F(((100, 58), (112, 92), (86, 106)), c, -.34)) + ''.join(G(F(((x-9, y), (x+9, y), (x, y+13)), '#c9a7e0', d)) for y, xs in ((78, (50, 70)), (90, (40, 60, 80))) for x, d in zip(xs, (.15, 0, -.15))) + rosette(42, 52, 20, 16, '#f6dca8', '#ffeec8') + rosette(78, 52, 20, 16, '#f6dca8', '#ffeec8') + eye(43, 53, 11) + eye(77, 53, 11) + G(F(((52, 62), (60, 58), (60, 80)), GOLD, .2) + F(((60, 58), (68, 62), (60, 80)), GOLD, -.25))
    d = '#d8405c'; w = '#f39a52'  # Drache
    fl = lambda s: G(''.join(F([(60 + s * (x - 60), y) for x, y in t], w, k - (.2 if s < 0 else 0)) for t, k in ((((56, 62), (22, 4), (0, 26)), .2), (((56, 62), (0, 26), (2, 58)), -.02), (((56, 62), (2, 58), (18, 82)), .14))), 'b')
    return fl(1) + fl(-1) + G(F(((78, 100), (112, 108), (90, 116)), d, -.1) + F(((112, 108), (120, 80), (104, 98)), d, -.3) + F(((120, 80), (126, 66), (112, 76)), GOLD, .1)) + G(gem([(44, 56), (76, 56), (92, 88), (84, 116), (36, 116), (28, 88)], (60, 90), d, 12, .6, 3), 'b') + G(pleat(48, 114, 24, 42, 4, '#ffd9a8')) + G(F(((42, 22), (26, -4), (54, 14)), STONE, .1) + F(((78, 22), (94, -4), (66, 14)), STONE, -.2)) + G(gem([(36, 20), (60, 10), (84, 20), (92, 38), (76, 52), (72, 70), (48, 70), (44, 52), (28, 38)], (60, 40), '#e8566c', 14, .58, 4), 'b') + eye(45, 34, 9.5, 1, '#fff0a0') + eye(75, 34, 9.5, 1, '#fff0a0') + F(((52, 55), (56, 57), (54, 60)), '#7a1029') + F(((68, 55), (64, 57), (66, 60)), '#7a1029') + G(F(((49, 65), (54, 65), (51.500, 74)), '#fff8ea')) + G(F(((66, 65), (71, 65), (68.500, 74)), '#fff8ea'))

HELDEN = dict(frida=(RED, '#8a3b2a', '#f7cda8'), bodo=('#e0935f', INK, '#f2c199'), selma=(BLUE, '#ee8a45', '#f7cda8'), anton=(TEAL, INK, '#e9b48c'), yara=(PLUM, '#3a1a40', '#b9764f'), theo=('#5a6aa8', '#c98a35', '#f7cda8'))
def held(id):
    c, h, skin = HELDEN[id]; o = rosette(40, 40, 37, 32, '#ffd99a', '#ffe9c4'); face = [(26, 24), (54, 24), (57, 38), (50, 50), (40, 55), (30, 50), (23, 38)]
    if id == 'yara': o += G(F(((40, 8), (16, 30), (12, 64), (40, 60)), c, .14) + F(((40, 8), (64, 30), (68, 64), (40, 60)), c, -.24) + pat(((40, 8), (16, 30), (12, 64), (68, 64), (64, 30)), 'stern', .35))
    if id in ('frida', 'selma'): o += G(F(((26, 18), (14, 44), (18, 66), (32, 58)), h, .1) + F(((54, 18), (66, 44), (62, 66), (48, 58)), h, -.25))
    o += G(F(((8, 78), (18, 60), (34, 53), (40, 66)), c, .22) + F(((8, 78), (40, 66), (40, 78)), c, .05) + F(((72, 78), (62, 60), (46, 53), (40, 66)), c, -.14) + F(((72, 78), (40, 66), (40, 78)), c, -.3)) + G(F(((31, 53), (40, 56), (40, 68)), STONE, .1) + F(((49, 53), (40, 56), (40, 68)), STONE, -.12))
    o += G(gem(face, (40, 38), skin, 5, .72, 1))
    if id == 'frida': o += G(F(((23, 36), (24, 18), (40, 18), (38, 27)), h, .15) + F(((57, 36), (56, 18), (40, 18), (38, 27)), h, -.15)) + G(pleat(24, 20, 32, 6, 6, GOLD, 8))
    if id == 'bodo': o += G(pleat(25, 25, 30, 8, 6, '#fff8ea')) + G(gem([(24, 17), (17, 9), (26, 0), (40, -1), (54, 0), (63, 9), (56, 17)], (40, 9), '#fff4e4', 6)) + G(F(((40, 43), (29, 44), (33, 48)), h, .15) + F(((40, 43), (51, 44), (47, 48)), h))
    if id == 'selma': o += G(F(((22, 38), (22, 16), (40, 12), (34, 26)), h, .2) + F(((58, 38), (58, 16), (40, 12), (34, 26)), h, -.12)) + G(F(((22, 25), (40, 29), (40, 24), (22, 20)), GOLD, .15) + F(((58, 25), (40, 29), (40, 24), (58, 20)), GOLD, -.12))
    if id == 'anton': o += G(F(((23, 36), (31, 43), (40, 42), (40, 64)), h, .16) + F(((57, 36), (49, 43), (40, 42), (40, 64)), h)) + F(((36, 46), (44, 46), (40, 49)), '#e07a7a') + G(F(((23, 32), (25, 16), (40, 13), (40, 24)), h, .2) + F(((57, 32), (55, 16), (40, 13), (40, 24)), h, .04))
    if id == 'yara': o += G(F(((22, 42), (24, 20), (40, 12), (40, 22)), c, .28) + F(((58, 42), (56, 20), (40, 12), (40, 22)), c, -.08)) + G(F(((40, 15), (44, 20), (40, 26), (36, 20)), GOLD, .1))
    if id == 'theo': o += kabuto(40, 30, 1.18, '#8f97bd') + ''
    if id != 'anton': o += F(((35.500, 46), (44.500, 46), (40, 49.500)), '#a63a58') if id != 'bodo' else ''
    return o + ''.join(F(((x-2.6, 37), (x, 34.4), (x+2.6, 37), (x, 39.8)), '#34153c') for x in (34, 46))

def herz(k, c): return F(((20, 12), (12, 4), (4, 9), (3, 18)), c, .3*k) + F(((20, 12), (3, 18), (20, 36)), c, .08) + F(((20, 12), (28, 4), (36, 9), (37, 18)), c, -.08) + F(((20, 12), (37, 18), (20, 36)), c, -.3*k)
def blatt(x, y, s, l=11, c=GOLD): return F(((x, y), (x+s*2, y-l*.75), (x+s*l, y-l)), c, .22 if s < 0 else .02) + F(((x, y), (x+s*l*.95, y-l*.2), (x+s*l, y-l)), c, -.06 if s < 0 else -.26)
ICONS = dict(
 gold=G(gem(ngon(20, 20, 18, 8, .39), (20, 20), GOLD, 5, .66, 0)) + F(((20, 10), (20, 30), (12, 20)), '#e8962b', .1) + F(((20, 10), (28, 20), (20, 30)), '#e8962b', -.15),
 holz=logs([(11, 28), (30, 28), (20.5, 12)], 10.5),
 korn=G(stick(20, 39, 20, 10, 2.6, '#b9803f') + ''.join(blatt(20, y, s) for y in (34, 26, 18) for s in (-1, 1)) + F(((15, 9), (20, 14), (20, 0)), GOLD, .22) + F(((20, 14), (25, 9), (20, 0)), GOLD, -.2)),
 siegel=G(F(((13, 22), (5, 38), (13, 36), (20, 24)), RED, -.1) + F(((27, 22), (35, 38), (27, 36), (20, 24)), RED, -.35)) + rosette(20, 17, 16, 20, RED, '#e8697f') + G(fan(ngon(20, 17, 9.5, 10, -math.pi/2, 4.2), (20, 17), '#fff0dc', 4)),
 speer=G(stick(5, 37, 28, 12, 4)) + G(F(((38, 1), (22, 10), (27, 13)), '#a9b3d6', .35) + F(((38, 1), (30, 18), (27, 13)), '#a9b3d6', -.2)) + G(F(((21, 15), (26, 19), (22, 24), (17, 19)), RED)),
 bogen=G(stick(7, 4, 25, 9, 5, WOOD) + stick(25, 9, 34, 18, 5, WOOD) + stick(34, 18, 37, 34, 5, WOOD) + stick(7, 4, 37, 34, 1.4, INK)) + G(stick(5, 36, 28, 13, 3) + F(((36, 5), (24, 11), (27, 14)), '#a9b3d6', .3) + F(((36, 5), (30, 17), (27, 14)), '#a9b3d6', -.2)),
 reiter=G(F(((30, 38), (33, 20), (24, 7), (18, 6), (24, 20), (22, 38)), INK, .1) + F(((18, 1), (13, 9), (22, 10)), '#b56a45', .2) + F(((13, 9), (2, 23), (8, 29), (17, 22)), '#b56a45', .22) + F(((13, 9), (22, 10), (17, 22)), '#b56a45', .06) + F(((22, 10), (27, 22), (17, 22)), '#b56a45', -.1) + F(((17, 22), (27, 22), (27, 38)), '#b56a45', -.24) + F(((17, 22), (9, 38), (27, 38)), '#b56a45', -.04)) + F(((13, 14), (16, 15), (13, 18)), '#34153c'),
 bewegung=G(fan(ngon(25, 6, 5.5, 6), (25, 6), RED, 3) + stick(22, 14, 17, 26, 7, RED) + stick(21, 15, 33, 20, 4.5, RED) + stick(20, 15, 9, 20, 4.5, RED) + stick(17, 25, 28, 29, 5.5, RED) + stick(27, 28, 25, 39, 5, RED) + stick(16, 25, 5, 33, 5.5, RED)),
 kontakt=G(F(((2, 7), (38, 7), (20, 21)), '#fff8ea') + F(((2, 7), (2, 33), (20, 19)), BLUE, .2) + F(((38, 7), (38, 33), (20, 19)), BLUE, -.2) + F(((2, 33), (20, 17), (38, 33)), BLUE, .02)) + g(12, 4, .42, G(herz(1, RED))),
 haushalt=G(F(((8, 20), (20, 20), (20, 38), (8, 36)), '#f39a52', .12) + F(((20, 20), (32, 20), (32, 36), (20, 38)), '#f39a52', -.22)) + G(F(((1, 21), (20, 2), (20, 23)), RED, .14) + F(((20, 23), (20, 2), (39, 21)), RED, -.22)) + F(((11, 37), (11, 27), (16, 27), (16, 37.500)), '#fff0dc'),
 draussen=g(20, 38, .66, tree(0, 0, 1)),
 ruhe=G(F(((25, 2), (10, 8), (16, 16)), PLUM, .3) + F(((10, 8), (4, 22), (16, 16)), PLUM, .14) + F(((4, 22), (11, 34), (16, 16)), PLUM, -.04) + F(((11, 34), (18, 25), (16, 16)), PLUM, -.2) + F(((11, 34), (25, 38), (18, 25)), PLUM, -.1) + F(((25, 38), (37, 28), (18, 25)), PLUM, -.32)) + G(fan(ngon(30, 11, 6, 8, 0, 2.6), (30, 11), GOLD, 3)),
 taten=G(herz(1, RED)),
 sanduhr=G(F(((9, 6), (20, 6), (20, 20)), '#cfeef2', .3) + F(((20, 6), (31, 6), (20, 20)), '#cfeef2', -.12) + F(((9, 34), (20, 34), (20, 20)), '#cfeef2', .1) + F(((20, 34), (31, 34), (20, 20)), '#cfeef2', -.25) + F(((14, 12), (26, 12), (20, 20)), GOLD, .05) + F(((11, 34), (20, 25), (20, 34)), GOLD, .15) + F(((20, 34), (20, 25), (29, 34)), GOLD, -.15) + stick(6, 5, 34, 5, 6, WOOD) + stick(6, 35, 34, 35, 6, WOOD)))

def alles():
    yield 'karte', (0, 0, 390, 560), karte(), 2
    for i, s in enumerate(ebenen()): yield f'ebene-{i+1}', (-20, -20, 430, 600), s, 2
    yield 'buehne', (0, 0, 390, 240), buehne(), 2
    for k, v in GEBAEUDE.items():
        for i, s in enumerate(v): yield f'{k}-{i+1}', (-100, -215, 200, 230) if k == 'burg' else (-75, -122, 150, 137), s, 2
    yield 'geruest', (-75, -122, 150, 137), GERUEST, 2
    for i in range(12): yield f'gegner-{i+1}', (-6, -8, 134, 134), gegner(i), 2
    for k in HELDEN: yield f'held-{k}', (0, -3, 80, 82), held(k), 3
    for k, v in ICONS.items(): yield f'i-{k}', (-1, -1, 44, 44), v, 4
    yield 'app', (0, 0, 180, 180), symbol(), 3

if __name__ == '__main__':
    only = sys.argv[1:]; os.makedirs(OUT, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        jobs = []
        for n, box, body, k in alles():
            if only and n not in only: continue
            with open(f'{tmp}/{n}.svg', 'w') as f: f.write(doc(*box, body, k))
            jobs.append((n, k))
        subprocess.run(['node', os.path.join(os.path.dirname(__file__), 'rendern.cjs'), tmp] + [f'{n}:{k}' for n, k in jobs], check=True)
        for n, _ in jobs:
            im = Image.open(f'{tmp}/{n}.png')
            if n == 'app':
                for s in (180, 512): im.convert('RGB').resize((s, s), Image.LANCZOS).save(f'{OUT}/../icon-{s}.png')
            else: (im.convert('RGB') if n in ('ebene-1', 'karte', 'buehne') else im).save(f'{OUT}/{n}.webp', quality=86, method=6)
