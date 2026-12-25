"""Zeichnet alle Bilder im Papiertheater-Stil nach bilder/.
Aufruf: python3 tools/papier.py   (braucht Pillow, Node und Playwright; das Spiel selbst braucht nichts davon)
Jede Zeichnung ist SVG-Text. Der Nullpunkt der Gebäude liegt unten in der Mitte."""
import math, os, subprocess, sys, tempfile
from PIL import Image
OUT = os.path.join(os.path.dirname(__file__), '..', 'bilder')
DEFS = '''<defs>
<filter id="a" x="-30%" y="-30%" width="170%" height="170%"><feDropShadow dx="1.2" dy="1.8" stdDeviation="1.1" flood-color="#2a0f33" flood-opacity=".42"/></filter>
<filter id="b" x="-20%" y="-20%" width="150%" height="150%"><feDropShadow dx="2.5" dy="4.5" stdDeviation="4" flood-color="#2a0f33" flood-opacity=".45"/></filter>
<filter id="t" x="0" y="0" width="100%" height="100%" color-interpolation-filters="sRGB"><feTurbulence type="fractalNoise" baseFrequency=".55" numOctaves="4" seed="4"/><feDiffuseLighting lighting-color="#fff" surfaceScale="SCALE" diffuseConstant="1.12" result="l"><feDistantLight azimuth="225" elevation="62"/></feDiffuseLighting><feComposite in="SourceGraphic" in2="l" operator="arithmetic" k1="1"/></filter>
<radialGradient id="g"><stop stop-color="#fff2b0" stop-opacity=".75"/><stop offset="1" stop-color="#ffd27a" stop-opacity="0"/></radialGradient></defs>'''
def doc(x, y, w, h, body, k=2): return f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="{x} {y} {w} {h}">{DEFS.replace("SCALE", ".4" if k == 2 else ".2")}<g filter="url(#t)"><rect x="{x}" y="{y}" width="{w}" height="{h}" fill="none"/>{body}</g></svg>'
P=lambda d,c,f='b':f'<path d="{d}" fill="{c}" filter="url(#{f})"/>'
C=lambda x,y,r,c,f='a':f'<circle cx="{x}" cy="{y}" r="{r}" fill="{c}" filter="url(#{f})"/>'
R=lambda x,y,w,h,c,f='a':P(f'M{x} {y}h{w}v{h}h{-w}z',c,f)
def sky(w,h,cx,cy):
    o=f'<rect width="{w}" height="{h}" fill="#7b3f78"/>'
    for r,c in[(330,'#9c4a7a'),(270,'#c25a75'),(212,'#e5746c'),(158,'#f6966c'),(108,'#ffbd7c')]: 
        pts=[(cx+(r+7*math.sin(i*1.3+r))*math.cos(i*math.pi/18),cy+(r+7*math.sin(i*1.3+r))*math.sin(i*math.pi/18)) for i in range(36)]
        d='M'+' '.join(f'{(pts[i][0]+pts[(i+1)%36][0])/2:.1f} {(pts[i][1]+pts[(i+1)%36][1])/2:.1f} Q{pts[(i+1)%36][0]:.1f} {pts[(i+1)%36][1]:.1f}' if i==0 else f'{(pts[i][0]+pts[(i+1)%36][0])/2:.1f} {(pts[i][1]+pts[(i+1)%36][1])/2:.1f} Q{pts[(i+1)%36][0]:.1f} {pts[(i+1)%36][1]:.1f}' for i in range(36))+f' {(pts[0][0]+pts[1][0])/2:.1f} {(pts[0][1]+pts[1][1])/2:.1f}z'
        o+=P(d,c)
    return o+C(cx,cy,52,'#fff0b8','b')
cloud=lambda x,y,k,c='#ffe9d8':f'<g transform="translate({x} {y}) scale({k})">'+P('M0 30a15 15 0 0114-20 24 24 0 0144-4 18 18 0 0126 24z',c)+'</g>'+f'<path d="M{x+20*k} {y-60}V{y+4*k}M{x+62*k} {y-60}V{y+4*k}" stroke="#fff" stroke-opacity=".45" stroke-width=".7"/>'
def tree(x,y,k,a='#2f8a7c',b='#46a58c'): return f'<g transform="translate({x} {y}) scale({k})">'+R(-2,-10,4,12,'#5b2f45')+P('M0-58Q17-28 19-8 0-1-19-8-17-28 0-58z',a,'a')+P('M0-48Q10-26 11-13 0-9-11-13-10-26 0-48z',b,'a')+'<path d="M0-40v32M0-26l6-6M0-26l-6-6M0-17l7-7M0-17l-7-7" stroke="#1d5f5c" stroke-width="1.1" fill="none"/></g>'
glow=lambda x,y,r:f'<circle cx="{x}" cy="{y}" r="{r}" fill="url(#g)"/>'
W=lambda x,y,w=7,h=11:f'<path d="M{x} {y+h}v{-h+w/2}a{w/2} {w/2} 0 01{w} 0v{h-w/2}z" fill="#ffe08a"/><path d="M{x} {y+h}v{-h+w/2}a{w/2} {w/2} 0 01{w} 0" fill="none" stroke="#5b2f45" stroke-opacity=".55" stroke-width="1.4"/>'
def tower(x,y,w,h,c='#fff1e2',r='#d8405c'): return R(x,y-h,w,h,c)+R(x-3,y-h-5,w+6,9,'#f3d3c4')+P(f'M{x-6} {y-h-4}Q{x+w*.35} {y-h-w*.7} {x+w/2} {y-h-w*1.7} {x+w*.65} {y-h-w*.7} {x+w+6} {y-h-4}z',r,'a')+W(x+w/2-4,y-h+13,8,13)
flag=lambda x,y,c='#ffc94d':f'<path d="M{x} {y}v-19" stroke="#5b2f45" stroke-width="1.8"/>'+P(f'M{x} {y-19}l19 4-19 7z',c,'a')
g=lambda x,y,k,s:f'<g transform="translate({x} {y}) scale({k})">{s}</g>'

STONE, STRAW, WOOD, DARK, GOLD, RED, BLUE, INK = '#fff1e2', '#e8b660', '#c27848', '#8a4a3c', '#ffc94d', '#d8405c', '#3f86a8', '#5b2f45'
line = lambda d, c=DARK, w=1.4: f'<path d="{d}" stroke="{c}" stroke-width="{w}" fill="none" stroke-linecap="round"/>'
logs = lambda pts, r=6: ''.join(C(x, y, r, WOOD) + f'<circle cx="{x}" cy="{y}" r="{r*.55}" fill="#ffd3a3"/>' for x, y in pts)
coins = lambda pts, r=5: ''.join(C(x, y, r, GOLD) for x, y in pts)
wheat = lambda xs, y=0: ''.join(line(f'M{x} {y}v-15', '#c98a35', 1.6) + P(f'M{x} {y-28}q5 8 0 16-5-8 0-16z', GOLD, 'a') for x in xs)
def crenel(x, y, w, n, c=STONE):
    s = w / (n * 2 - 1); return ''.join(R(x + i * 2 * s, y - 8, s, 10, c) for i in range(n))
def arch(x, y, w, h, lit=True):
    r = w / 2; return P(f'M{x-r-3} {y}v{-(h-r)}a{r+3} {r+3} 0 01{w+6} 0v{h-r}z', INK, 'a') + (f'<path d="M{x-r+1} {y}v{-(h-r)}a{r-1} {r-1} 0 01{w-2} 0v{h-r}z" fill="#ffd77a"/>' if lit else '')
def banner(x, y, c=RED, h=22): return P(f'M{x-5} {y}h10v{h}l-5-5-5 5z', c, 'a') + f'<circle cx="{x}" cy="{y+7}" r="2.2" fill="{GOLD}"/>'
def planks(x, y, w, h, c=WOOD): return R(x, y, w, h, c, 'b') + ''.join(line(f'M{x} {y+i}h{w}') for i in range(8, int(h), 8))
def goldtower(x, y, w, h): return tower(x, y, w, h, STONE, GOLD) + flag(x + w / 2, y - h - w * 1.6, RED)

BURG = [
 # 1 Holzturm mit Palisade
 P('M-70 4Q-40-16 0-16T70 4z', '#46a58c') + planks(-17, -62, 34, 54) + R(-23, -70, 46, 10, DARK) + crenel(-23, -70, 46, 4, DARK) + line('M-17-62L17-10M17-62L-17-10') + P('M-28-86L0-114 28-86 21-88 14-84 7-88 0-84-7-88-14-84-21-88z', STRAW, 'a') + R(-20, -86, 4, 18, DARK) + R(16, -86, 4, 18, DARK) + arch(0, -8, 12, 18) + ''.join(P(f'M{x} 4v-22l5-7 5 7v22z', WOOD if i % 2 else '#d08a56', 'a') for i, x in enumerate(range(-64, 60, 10)) if abs(x + 5) > 12) + flag(0, -110),
 # 2 Steinerner Wohnturm
 tower(-15, -10, 30, 74) + flag(0, -132) + R(-46, -40, 92, 40, STONE, 'b') + crenel(-46, -40, 92, 6) + tower(-58, 0, 24, 52) + tower(34, 0, 24, 52) + arch(0, 0, 20, 28) + W(-26, -26) + W(19, -26),
 # 3 Burg mit fünf Türmen
 tower(-38, -20, 24, 62) + tower(14, -20, 24, 62) + tower(-15, -14, 30, 92) + flag(0, -153) + R(-66, -44, 132, 44, STONE, 'b') + crenel(-66, -44, 132, 8) + tower(-80, 0, 25, 64) + tower(55, 0, 25, 64) + arch(0, 0, 22, 32) + W(-43, -30) + W(36, -30),
 # 4 Schloss mit goldenen Dächern
 glow(0, -90, 95) + goldtower(-50, -30, 21, 78) + goldtower(29, -30, 21, 78) + goldtower(-33, -26, 20, 104) + goldtower(13, -26, 20, 104) + tower(-17, -20, 34, 118, STONE, RED) + flag(0, -194) + R(-52, -74, 104, 40, '#ffe3d2', 'b') + crenel(-52, -74, 104, 7, '#ffe3d2') + C(0, -56, 11, GOLD) + C(0, -56, 7, '#fff0b8') + line('M0-63v14M-7-56h14M-5-61l10 10M5-61l-10 10', '#c98a35') + R(-74, -44, 148, 44, STONE, 'b') + crenel(-74, -44, 148, 9) + tower(-90, 0, 27, 70) + tower(63, 0, 27, 70) + arch(0, 0, 26, 36) + W(-50, -30, 9, 13) + W(41, -30, 9, 13) + banner(-27, -36) + banner(27, -36) + P('M-24 4h48l5 6h-58z', '#f3d3c4', 'a'),
]
hill = lambda k, c='#a77fae', d='#8a6297': P(f'M{-46*k} 0Q{-40*k}{-42*k} {-14*k}{-52*k} {6*k}{-66*k} {24*k}{-46*k} {42*k}{-32*k} {48*k} 0z', c) + P(f'M{-34*k} 0Q{-28*k}{-30*k} {-6*k}{-38*k} {14*k}{-44*k} {26*k}{-26*k} {34*k}{-16*k} {36*k} 0z', d, 'a')
def frame(x, k=1): return P(f'M{x-15*k} 0v{-16*k}a{15*k} {15*k} 0 01{30*k} 0v{16*k}z', '#4a2350', 'a') + f'<path d="M{x-9*k} 0v{-12*k}a{9*k} {9*k} 0 01{18*k} 0v{12*k}z" fill="#ffcf6b"/>' + R(x - 21 * k, -31 * k, 42 * k, 6 * k, '#d98f5c') + R(x - 20 * k, -27 * k, 6 * k, 27 * k, WOOD) + R(x + 14 * k, -27 * k, 6 * k, 27 * k, WOOD)
cart = lambda x: coins([(x - 7, -18), (x, -21), (x + 7, -18)], 5) + P(f'M{x-14}-17h28l-4 13h-20z', '#7d6b8f', 'a') + C(x - 7, -3, 4, INK) + C(x + 7, -3, 4, INK)
MINE = [
 hill(.72) + P('M-13 0q0-22 13-22t13 22z', '#4a2350', 'a') + line('M26 0L42-24', DARK, 3) + P('M31-28q12-6 21 7-11-4-21-7z', '#dfe3f2', 'a') + C(22, -4, 5, '#a77fae') + C(29, -2, 4, '#8a6297'),
 hill(1) + frame(-1) + coins([(33, -4), (42, -4), (37, -11)]),
 hill(1.16) + P('M-30-52l6-9 7 8-5 9zM20-44l7-7 5 9-6 7z', GOLD, 'a') + frame(-14, 1.12) + frame(29, .8) + line('M-66 3H66', DARK, 2.5) + cart(52) + coins([(-46, -3), (-55, -3), (-50, -10)]),
 glow(0, -50, 66) + hill(1.3, '#b98bbf', '#94689f') + ''.join(P(f'M{x} {y}l{s*.5}-{s} {s*.5} {s}-{s*.5} {s*.35}z', c, 'a') for x, y, s, c in ((-44, -40, 17, GOLD), (-26, -58, 20, '#ffe08a'), (20, -56, 18, GOLD), (36, -34, 18, '#8fd3dc'), (-3, -72, 17, '#8fd3dc'))) + frame(0, 1.35) + C(-1, -58, 13, WOOD) + C(-1, -58, 9, '#94689f') + line('M-1-68v20M-11-58h20M-8-65l14 14M6-65L-8-51', WOOD, 2) + line('M-66 3H66', DARK, 2.5) + cart(47) + cart(-48) + coins([(25, -3), (-24, -3)], 4),
]
def pillars(xs, y, h): return ''.join(R(x - 4, y - h, 8, h, '#ffdcca') + R(x - 6, y - h - 3, 12, 4, STONE) for x in xs)
def statue(x, y=0): return R(x - 7, y - 10, 14, 10, '#e9b9a8') + P(f'M{x-6} {y-10}q0-16 6-17 6 1 6 17z', GOLD, 'a') + C(x, y - 30, 4.500, GOLD) + line(f'M{x+7} {y-10}v-24', '#c98a35', 1.8)
HALLE = [
 planks(-34, -26, 68, 26, '#e0935f') + P('M-44-22Q-34-44-24-50H24Q34-44 44-22z', STRAW, 'a') + line('M-30-30H30M-26-38H26', '#c98a35') + arch(0, 0, 13, 20) + C(-21, -12, 7, RED) + C(-21, -12, 2.500, GOLD) + C(21, -12, 7, BLUE) + C(21, -12, 2.500, GOLD),
 R(-42, -6, 84, 6, '#e9b9a8') + R(-36, -38, 72, 32, STONE) + pillars((-30, -13, 13, 30), -6, 30) + arch(0, -6, 11, 20) + P('M-46-38L0-66 46-38z', BLUE, 'a') + P('M-28-42L0-59 28-42z', '#6fb1c9', 'a') + C(0, -48, 5, GOLD),
 R(-58, -5, 116, 5, '#d9a392') + R(-52, -10, 104, 6, '#e9b9a8') + R(-28, -72, 56, 24, STONE) + W(-20, -68, 7, 11) + W(-3, -68, 7, 11) + W(13, -68, 7, 11) + P('M-36-71L0-94 36-71z', BLUE, 'a') + flag(0, -90) + R(-46, -42, 92, 32, STONE) + pillars((-40, -25, -11, 11, 25, 40), -10, 30) + arch(0, -10, 13, 24) + P('M-54-42L0-62 54-42z', BLUE, 'a') + C(0, -49, 5, GOLD) + statue(-58) + statue(58),
 glow(0, -60, 66) + R(-66, -5, 132, 5, '#d9a392') + R(-60, -10, 120, 6, '#e9b9a8') + R(-54, -15, 108, 6, STONE) + P('M-30-58a30 31 0 0160 0z', GOLD, 'b') + P('M-12-58a12 30 0 0124 0z', '#ffe08a', 'a') + R(-3, -96, 6, 9, GOLD) + flag(0, -91) + R(-34, -62, 68, 9, STONE) + R(-50, -48, 100, 34, STONE) + pillars((-44, -30, -15, 15, 30, 44), -15, 31) + arch(0, -15, 15, 27) + P('M-58-47L0-64 58-47z', RED, 'a') + C(0, -53, 5, GOLD) + banner(-37, -42, BLUE, 19) + banner(37, -42, BLUE, 19) + statue(-60) + statue(60),
]
saw = lambda x, y, r: P('M' + ' '.join(f'{x+(r if i%2 else r*.84)*math.cos(i*math.pi/12):.1f} {y+(r if i%2 else r*.84)*math.sin(i*math.pi/12):.1f}' for i in range(24)) + 'z', '#f1ecf5', 'a') + f'<circle cx="{x}" cy="{y}" r="{r*.25}" fill="#8a4d92"/>'
def wheel(x, y, r): return C(x, y, r, DARK) + C(x, y, r * .78, '#5ab0b8') + ''.join(line(f'M{x} {y}L{x+r*math.cos(a*math.pi/4):.1f} {y+r*math.sin(a*math.pi/4):.1f}', WOOD, 3) for a in range(8)) + C(x, y, r * .2, GOLD)
roofp = lambda x0, x1, y, h, c='#8a4d92': P(f'M{x0} {y}L{x0+(x1-x0)*.24} {y-h}H{x1-(x1-x0)*.1}L{x1} {y}z', c, 'a')
stack = lambda x, y, n: ''.join(R(x, y - 5 * (i + 1), 26, 5, '#ffd3a3' if i % 2 else '#e0935f') for i in range(n))
WALD = [
 R(-36, -34, 5, 34, DARK) + R(8, -26, 5, 26, DARK) + P('M-44-32L-2-46 22-26 18-22-40-27z', '#46a58c', 'a') + logs([(-22, -6), (-10, -6), (-16, -16)]) + P('M26 0v-11h18V0z', WOOD, 'a') + f'<ellipse cx="35" cy="-11" rx="9" ry="3" fill="#ffd3a3"/>' + line('M36-12L50-34', DARK, 3) + P('M43-37l12 7-3 7q-9-3-12-8z', '#dfe3f2', 'a'),
 planks(-36, -34, 64, 34, '#e0935f') + roofp(-46, 42, -31, 29) + saw(-12, -15, 13) + W(12, -26, 9, 13) + logs([(40, -6), (52, -6), (46, -16)]),
 R(-14, -72, 10, 24, '#b98bbf') + planks(-34, -62, 56, 62, '#e0935f') + roofp(-44, 34, -59, 26) + wheel(-44, -20, 20) + saw(0, -17, 14) + W(-20, -50) + W(0, -50) + line('M-62 2q12-5 24 0t24 0', '#8fd3dc', 3) + stack(30, 0, 4) + logs([(37, -26), (49, -26), (43, -36)]),
 glow(0, -46, 62) + R(-20, -92, 11, 26, '#b98bbf') + cloud(-16, -108, .3) + planks(-36, -74, 50, 74, '#e0935f') + roofp(-46, 26, -71, 26, RED) + planks(12, -44, 46, 44, '#d9855a') + roofp(6, 66, -41, 20, RED) + wheel(-46, -22, 22) + saw(-8, -18, 15) + W(-26, -60) + W(-9, -60) + W(8, -60, 5) + saw(35, -17, 11) + W(44, -36, 7, 10) + line('M-66 2q12-5 24 0t24 0', '#8fd3dc', 3) + flag(-2, -93, GOLD) + stack(40, 8, 2) + logs([(8, 2), (20, 2), (14, -7)], 5),
]
barn = lambda x, k=1: g(x, 0, k, R(-28, -34, 54, 34, '#e4564f', 'b') + P('M-36-31L-26-52-1-66 24-52 34-31 25-31 18-47-1-57-20-47-27-31z', STONE, 'a') + P('M-25-32L-18-46-1-56 16-46 23-32z', '#e4564f', 'a') + R(-12, -20, 22, 20, STONE) + line('M-12-20l22 20M10-20L-12 0', '#e4564f', 2.500) + W(-5, -46, 8, 10))
silo = lambda x, h: R(x - 9, -h, 18, h, '#dfe3f2') + line(f'M{x-9} {-h*.35}h18M{x-9} {-h*.68}h18', '#a9afca') + P(f'M{x-11} {-h}a11 12 0 0122 0z', RED, 'a')
fieldrow = lambda x, y, w: P(f'M{x} {y}h{w}l5 6h{-w-10}z', '#b9803f', 'a')
sails = lambda x, y, r: ''.join(f'<g transform="rotate({a} {x} {y})">' + R(x - 1, y - r, 2.5, r, DARK) + R(x + 1, y - r, 8, r * .72, STONE) + '</g>' for a in (20, 110, 200, 290)) + C(x, y, 4, GOLD)
HOF = [
 R(-32, -24, 38, 24, '#f3d3c4') + P('M-42-20Q-30-46-13-50 4-46 16-20 8-23 2-19-6-23-13-19-20-23-28-19-34-23z', STRAW, 'a') + arch(-13, 0, 10, 16) + fieldrow(22, -2, 26) + wheat((26, 35, 44)),
 barn(-20) + fieldrow(22, -2, 38) + wheat((26, 35, 44, 53)),
 silo(-52, 58) + barn(-12, 1.1) + fieldrow(30, -14, 30) + wheat((34, 43, 52, 60), -12) + fieldrow(28, 2, 36) + wheat((31, 40, 49, 58), 4),
 glow(0, -46, 62) + P('M34 0l5-58h16l5 58z', STONE, 'b') + P('M35-56q12-20 24 0z', RED, 'a') + W(43, -40, 8, 11) + sails(47, -60, 30) + silo(-58, 72) + silo(-42, 58) + barn(-8, 1.16) + fieldrow(20, -4, 42) + wheat((24, 33, 42, 51, 60), -2) + fieldrow(-64, 6, 34) + wheat((-60, -51, -42, -33), 9) + fieldrow(22, 6, 40) + wheat((26, 35, 44, 53), 9),
]
tent = lambda x, k, c: g(x, 0, k, P('M-22 0L0-36 22 0z', c, 'b') + P('M-7 0L0-24 7 0z', INK, 'a') + line('M0-36l3-6', DARK, 2))
target = lambda x: line(f'M{x-6} 2l5-18M{x+6} 2l-5-18', DARK, 2) + C(x, -17, 9, STONE) + C(x, -17, 6, RED) + C(x, -17, 2.500, GOLD)
shield = lambda x, y, c=RED: P(f'M{x-6} {y}h12v9q-6 9-12 0z', c, 'a')
S2 = '#dfe3f2'
KASERNE = [
 tent(-20, 1.1, BLUE) + tent(18, .85, '#6fb1c9') + target(46) + ''.join(P(f'M{x} 3v-9l3-4 3 4v9z', WOOD, 'a') for x in (-56, -48, 32)) + flag(-20, -42, RED),
 R(-26, -32, 62, 32, S2, 'b') + crenel(-26, -32, 62, 5, S2) + tower(-44, 0, 22, 44, S2, BLUE) + arch(6, 0, 15, 22) + shield(-13, -24) + shield(25, -24) + target(50),
 tower(-10, -20, 20, 48, S2, BLUE) + flag(0, -100, RED) + tower(-52, 0, 21, 44, S2, BLUE) + tower(31, 0, 21, 44, S2, BLUE) + R(-36, -36, 72, 36, S2, 'b') + crenel(-36, -36, 72, 6, S2) + arch(0, 0, 18, 26) + shield(-23, -27) + shield(23, -27),
 glow(0, -46, 62) + tower(-34, -24, 19, 40, S2, RED) + tower(15, -24, 19, 40, S2, RED) + R(-46, -58, 92, 30, '#cbd2e8', 'b') + crenel(-46, -58, 92, 7, '#cbd2e8') + tower(-66, 0, 23, 50, S2, BLUE) + tower(43, 0, 23, 50, S2, BLUE) + R(-48, -38, 96, 38, S2, 'b') + crenel(-48, -38, 96, 7, S2) + R(-19, -50, 38, 50, S2) + crenel(-19, -50, 38, 3, S2) + arch(0, 0, 20, 30) + shield(0, -46, GOLD) + banner(-33, -31) + banner(33, -31) + flag(-24, -94, GOLD) + flag(25, -94, GOLD),
]
GEBAEUDE = dict(burg=BURG, mine=MINE, halle=HALLE, wald=WALD, hof=HOF, kaserne=KASERNE)
GERUEST = ''.join(R(x, -84, 4, 88, '#d98f5c') for x in (-54, -20, 16, 50)) + ''.join(R(-60, y, 120, 5, WOOD) for y in (-76, -46, -16)) + line('M-52-44L-18-18M18-74L52-46', '#d98f5c', 3)

def szene():
    b = sky(390, 560, 195, 104) + cloud(18, 52, .95) + cloud(296, 32, .9) + cloud(306, 106, .6, '#ffd3bd')
    b += P('M-10 250L40 160 74 196 128 118 176 186 214 150 262 204 318 128 400 230V320H-10z', '#8d4a78') + P('M128 118l20 29-14-4-10 8-10-9z', '#ffe0cf', 'a') + P('M318 128l22 28-15-3-8 7-11-7z', '#ffe0cf', 'a') + P('M-10 270Q60 196 130 232T280 214 400 246V330H-10z', '#5d3a73')
    b += P('M-10 262Q90 220 200 244T400 232V570H-10z', '#3f9a8d') + tree(24, 254, .6) + tree(366, 252, .66)
    b += P('M-10 300Q100 276 210 290T400 276V570H-10z', '#34887f') + P('M-10 392Q90 366 200 384T400 372V570H-10z', '#2a766f') + P('M-10 482Q90 458 200 474T400 466V570H-10z', '#226660')
    p = '#ffdca6'
    b += P('M182 276Q170 318 206 340 254 366 232 420 212 470 236 570H292Q276 480 292 424 308 360 240 328 208 310 214 276z', p, 'a')
    b += tree(146, 338, .62) + tree(258, 316, .55) + tree(160, 432, .72) + tree(300, 500, .8) + tree(20, 528, .95) + tree(362, 524, 1.1) + tree(328, 540, .75)
    return b + P('M-10 550Q30 520 60 543 90 524 120 550 160 532 200 554 250 530 290 552 330 522 400 542V570H-10z', '#16474d')
def buehne():
    b = sky(390, 240, 195, 104) + cloud(22, 40, .8) + cloud(304, 54, .75) + P('M-10 190L50 96 96 140 150 90 240 146 300 82 400 170V250H-10z', '#8d4a78') + P('M-10 190Q100 146 200 172T400 160V250H-10z', '#3f9a8d')
    for a in ((34, 206, 1.2), (76, 196, .85), (356, 206, 1.25), (314, 196, .85)): b += tree(*a)
    return b + P('M-10 212Q100 190 200 204T400 196V250H-10z', '#2a766f')

LOOKS = [
 dict(c='#f2b63c', body='round', eyes=1, hat='bell'), dict(c='#7db04a', body='round', eyes=2, hat='ears'), dict(c='#e8904a', body='spike', eyes=3),
 dict(c='#f191a0', body='round', eyes=2, hat='ears', snout=1), dict(c='#6a5a9c', body='spike', eyes=2, beak=1), dict(c='#5fb0c4', body='hill', eyes=2, hat='sock'),
 dict(c='#3f9a8d', body='snake', eyes=2), dict(c='#b4589c', body='hill', eyes=2, hat='crown'), dict(c='#dcd6f0', body='ghost', eyes=2),
 dict(c='#9a92b0', body='round', eyes=1, hat='helm'), dict(c='#8a5fa8', body='ghost', eyes=2, beak=1, hat='ears'), None]
BODY = dict(round='M16 74Q12 26 60 24q48 2 44 50-2 38-44 38T16 74z', hill='M10 110Q18 70 34 60q4-30 26-34 24 4 28 34 18 12 22 50z', ghost='M20 108V62q2-38 40-38t40 38v46l-13-9-13 11-14-11-14 11-13-11z',
 spike='M60 16l10 14 16-8 2 18 18 2-8 16 14 12-16 8 4 18-18-2-6 16-16-10-16 10-6-16-18 2 4-18-16-8 14-12-8-16 18-2 2-18 16 8z', snake='M22 110q-14-22 14-28 34-4 26-18-8-8-24-8-14-32 24-36 36 2 34 38-2 24-24 30-8 4 20 4 20 2 14 18z')
BELLY = dict(round='M28 82q32 16 64 0-2 24-32 24T28 82z', hill='M30 88q30-12 60 0l8 18H22z', ghost='M34 84q26-10 52 0v12l-12-8-14 10-14-10-12 8z', spike='', snake='')
def mix(c, t, k): return '#' + ''.join(f'{round(int(c[i:i+2],16)*(1-k)+int(t[i:i+2],16)*k):02x}' for i in (1, 3, 5))
def gegner(l):
    if l is None:  # Drache
        d = '#c23a50'
        return P('M50 62Q18 10 2 26q12 6 8 20 12-4 14 10 12-4 22 14zM78 62q26-52 40-36-10 6-6 20-12-2-13 12-12-4-18 12z', '#f0914f') + P('M82 102q26 8 30-14l-9 2 5-13 10 9q0 32-38 26z', d) + P('M34 110q-8-46 24-56 34-2 34 30 0 20-14 26z', '#d8405c') + P('M44 108q-4-34 14-38 16 8 10 38z', '#ffd3a3', 'a') + line('M45 82h24M44 91h26M44 100h26', '#e0935f') + P('M36 20L28 0l19 14zM76 18L90 0l-2 24z', '#fff1e2', 'a') + P('M30 44Q28 14 58 14q32 0 30 28-2 16-26 18-30 2-32-16z', '#e8566c') + P('M30 40q-14 2-11 13 6 12 35 6l6-10z', '#f58796', 'a') + ''.join(f'<circle cx="{x}" cy="48" r="2" fill="#7a1029"/>' for x in (25, 34)) + ''.join(C(x, 32, 8, '#fff6b8') + f'<path d="M{x} 25v14" stroke="#3a1a40" stroke-width="4"/>' for x in (47, 71)) + P('M34 20l20 7-1 5-20-7zM84 20l-18 7 1 5 18-7z', INK, 'a') + P('M29 59l4 8 4-8zM42 60l4 8 4-9z', '#fff', 'a')
    c, body, n = l['c'], l['body'], l['eyes']; hat = l.get('hat'); dk = mix(c, '#5b1f45', .38); lt = mix(c, '#fff6e8', .32)
    ey = {'snake': 40, 'hill': 62}.get(body, 58); xs = {1: [60], 2: [45, 75], 3: [37, 60, 83]}[n]; r = {1: 15, 2: 11, 3: 9}[n]
    H = dict(ears=P('M24 48L16 6l30 26zM96 48l8-42-30 26z', c) + P('M27 36l-5-20 15 14zM93 36l5-20-15 14z', dk, 'a'), crown=P('M36 34L30 6l16 12L60 0l14 18L90 6l-6 28z', GOLD, 'a') + C(60, 24, 4, RED) + C(44, 26, 3, BLUE) + C(76, 26, 3, BLUE), bell=P('M22 28q0-20 22-20l6 14zM98 28q0-20-22-20l-6 14z', RED, 'a') + R(57, 8, 6, 18, DARK) + C(60, 8, 6, DARK), helm=P('M18 54Q20 12 60 12t42 42z', '#6a7090') + P('M24 54h72v7H24z', '#8b92b2', 'a') + P('M58 14Q60-6 86 2 72 6 66 16z', RED, 'a'), sock=P('M44 36q-8-28 10-32l24 4-4 13-13 0 2 15z', '#fff1e2', 'a') + line('M52 11l24 4M46 24h16', RED, 5)).get(hat, '')
    o = (H if hat in ('ears', 'bell') else '') + P(BODY[body], c) + (P(BELLY[body], lt, 'a') if BELLY[body] else '') + (H if hat not in ('ears', 'bell') else '')
    for i, x in enumerate(xs): o += C(x, ey, r, '#fff6e8') + f'<circle cx="{x+(60-x)*.12}" cy="{ey+2}" r="{r*.5}" fill="#3a1a40"/><circle cx="{x+(60-x)*.12+r*.18}" cy="{ey-r*.1}" r="{r*.15}" fill="#fff"/>'
    a, z = xs[0] - r - 2, xs[-1] + r + 2; y = ey - r - 4; w = r * 1.9
    o += P(f'M{a} {y-2}l{w} {r*.6} -1 6-{w} {-r*.6}z', INK, 'a') + P(f'M{z} {y-2}l{-w} {r*.6} 1 6 {w} {-r*.6}z', INK, 'a')
    if l.get('snout'): o += P('M42 88q18 10 36 0-2 18-18 18T42 88z', '#6b1f45', 'a') + P('M45 89l4 9 5-6zM75 89l-4 9-5-6z', '#fff6e8', 'a') + P('M41 78q0-12 19-12t19 12-19 12-19-12z', '#ffc4ca', 'a') + ''.join(f'<ellipse cx="{x}" cy="78" rx="3" ry="5" fill="#8f2f55"/>' for x in (53, 67))
    elif l.get('beak'): o += P(f'M48 {ey+11}h24l-12 20z', '#f0914f', 'a') + P(f'M53 {ey+11}h14l-7 9z', GOLD, 'a')
    else: o += P(f'M42 {ey+20}q18 12 36 0-2 18-18 18t-18-18z', '#6b1f45', 'a') + P(f'M47 {ey+23}l5 8 5-5zM73 {ey+23}l-5 8-5-5z', '#fff6e8', 'a')
    return o

HELDEN = dict(frida=('#d8405c', 'braid', '#8a3b2a'), bodo=('#e0935f', 'chef', '#5b2f45'), selma=('#3f86a8', 'wild', '#f0914f'), anton=('#3f9a8d', 'beard', '#5b2f45'), yara=('#8a4d92', 'hood', '#3a1a40'), theo=('#5a5f94', 'helm', '#c98a35'))
def held(c, kind, hair):
    skin = {'yara': '#b9764f'}.get(None, '#f5c7a0') if kind != 'hood' else '#b9764f'; dk = mix(c, '#3a1a40', .35)
    o = C(40, 40, 37, '#ffdca6') + (P('M20 34Q18 8 40 8t20 26l6 26H14z', c) if kind == 'hood' else '') + (P('M22 30Q12 58 18 66h12zM58 30q10 28 4 36H50z', hair, 'a') if kind in ('braid', 'wild') else '')
    o += P('M10 76q2-24 30-24t30 24q-14 3-30 3t-30-3z', c) + P('M30 53l10 12 10-12z', '#fff1e2', 'a') + C(40, 67, 3.500, GOLD) + C(40, 36, 16, skin)
    o += dict(braid=P('M23 36Q22 16 40 16t17 20Q50 26 40 25T23 36z', hair, 'a') + P('M25 19l3-11 7 7 5-9 5 9 7-7 3 11z', GOLD, 'a'), chef=P('M24 22q-9-3-5-12 4-6 10-3 3-7 11-7t11 7q6-3 10 3 4 9-5 12v6H24z', '#fff6e8', 'a') + P('M31 44q4-4 9-1 5-3 9 1-4 4-9 1-5 3-9-1z', hair, 'a'), wild=P('M20 40Q16 14 40 12t20 28l-7-13-6 5-7-8-7 8-6-5z', hair, 'a') + P('M22 26h36v4H22z', GOLD, 'a'), beard=P('M24 38q2 24 16 24t16-24q-4 6-8 4t-8 0-8 0-8-4z', hair, 'a') + P('M23 32Q22 15 40 15t17 17Q50 25 40 25t-17 7z', hair, 'a'), hood=P('M22 40Q20 14 40 14t18 26q-4-16-18-16T22 40z', dk, 'a') + C(40, 17, 3.500, GOLD), helm=P('M22 36Q20 12 40 12t18 24H45l-5-4-5 4z', '#c9cfe4', 'a') + P('M37 12Q36 0 52 2 44 6 43 13z', RED, 'a') + R(38, 14, 4, 20, GOLD))[kind]
    return o + ''.join(f'<circle cx="{x}" cy="38" r="2.200" fill="#3a1a40"/>' for x in (34, 46)) + ('' if kind == 'beard' else line('M35 45q5 4 10 0', '#8f2f55', 2))

ICONS = dict(
 gold=C(20, 20, 17, '#e89a2b') + C(20, 20, 14, GOLD) + P('M20 10l10 10-10 10L10 20z', '#e89a2b', 'a'),
 holz=logs([(11, 28), (30, 28), (20.5, 12)], 9.5),
 korn=line('M20 38V10', '#c98a35', 2.500) + ''.join(f'<g transform="translate(20 {y}) scale({s} 1)">' + P('M1 0Q3-10 13-12 13-2 1 4z', GOLD, 'a') + '</g>' for y in (30, 22, 14) for s in (-1, 1)) + P('M20 0q6 7 0 14-6-7 0-14z', GOLD, 'a'),
 siegel=P('M12 22L6 38l8-2 4 4 4-16z', '#a82850', 'a') + P('M28 22l6 16-8-2-4 4-4-16z', '#a82850', 'a') + C(20, 17, 15, RED) + C(20, 17, 11, '#b52c4c') + P('M20 8l2.700 6 6.300.6-4.800 4.200 1.500 6.200-5.700-3.300-5.700 3.300 1.500-6.200L11 14.600l6.300-.6z', '#ffe3da', 'a'),
 speer=line('M6 36L28 12', DARK, 4) + P('M37 2l-3 14-11-9z', '#9aa2c4', 'a') + P('M22 14l6 5-3 3-6-5z', RED, 'a'),
 bogen=line('M9 4Q36 6 35 32', WOOD, 5) + line('M9 4L35 32', INK, 1.5) + line('M6 34L28 12', DARK, 3) + P('M33 7l-3 10-7-7z', '#9aa2c4', 'a'),
 reiter=P('M9 38Q10 26 8 18L18 5l3 6Q34 14 33 38z', '#b56a45', 'a') + P('M20 8Q36 10 34 38H27Q30 18 18 12z', INK, 'a') + P('M9 17l-6 8 4 5 9-4z', '#cf8a62', 'a') + '<circle cx="15" cy="16" r="2" fill="#3a1a40"/>',
 bewegung=C(24, 7, 5, RED) + line('M22 15l-7 11 9 4-2 9M20 17l9 5 7-4M15 26L6 31', RED, 5),
 kontakt=P('M4 6h32v22H19l-9 9v-9H4z', BLUE, 'a') + P('M20 24c-7-5-7-11-3-11 2 0 3 2 3 2s1-2 3-2c4 0 4 6-3 11z', '#fff1e2', 'a'),
 haushalt=R(8, 18, 24, 19, '#f0914f') + P('M2 21L20 4l18 17z', RED, 'a') + R(16, 25, 8, 12, '#fff1e2'),
 draussen=R(18, 30, 4, 9, DARK) + P('M20 1Q34 18 34 28 28 33 20 33T6 28Q6 18 20 1z', '#2f8a7c', 'a') + P('M20 9q8 11 8 17-3 3-8 3t-8-3q0-6 8-17z', '#6bbd9c', 'a'),
 ruhe=P('M23 3a17 17 0 1014 23A15 15 0 0123 3z', '#8a4d92', 'a') + C(31, 9, 2.500, GOLD),
 taten=P('M20 36C4 24 2 17 4 11c3-7 12-7 16 0 4-7 13-7 16 0 2 6 0 13-16 25z', RED, 'a') + P('M20 29C10 21 9 17 10 13c2-4 7-4 10 1z', '#ee8292', 'a'),
 sanduhr=P('M10 7h20q0 9-8 13 8 4 8 13H10q0-9 8-13-8-4-8-13z', '#d3eef0', 'a') + P('M13 12h14q-2 5-7 7-5-2-7-7zM20 24q6 3 7 9H13q1-6 7-9z', GOLD, 'a') + R(7, 3, 26, 5, WOOD) + R(7, 32, 26, 5, WOOD))

def alles():
    yield 'szene', (0, 0, 390, 560), szene(), 2
    yield 'buehne', (0, 0, 390, 240), buehne(), 2
    for k, v in GEBAEUDE.items():
        for i, s in enumerate(v): yield f'{k}-{i+1}', (-100, -215, 200, 230) if k == 'burg' else (-75, -122, 150, 137), s, 2
    yield 'geruest', (-75, -122, 150, 137), GERUEST, 2
    for i, l in enumerate(LOOKS): yield f'gegner-{i+1}', (-6, -8, 134, 134), gegner(l), 2
    for k, v in HELDEN.items(): yield f'held-{k}', (0, 0, 80, 82), held(*v), 3
    for k, v in ICONS.items(): yield f'i-{k}', (-1, -1, 44, 44), v, 4
    yield 'app', (0, 0, 180, 180), sky(180, 180, 90, 62) + P('M-10 140Q60 112 200 136V200H-10z', '#2a766f') + g(90, 148, .82, BURG[2]), 3

if __name__ == '__main__':
    only = sys.argv[1:]; os.makedirs(OUT, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        jobs = [(n, k) for n, box, body, k in alles() if (not only or n in only) and not open(f'{tmp}/{n}.svg', 'w').write(doc(*box, body, k)) == 0]
        subprocess.run(['node', os.path.join(os.path.dirname(__file__), 'papier.cjs'), tmp] + [f'{n}:{k}' for n, k in jobs], check=True)
        for n, _ in jobs:
            im = Image.open(f'{tmp}/{n}.png')
            if n == 'app':
                for s in (180, 512): im.convert('RGB').resize((s, s), Image.LANCZOS).save(f'{OUT}/../icon-{s}.png')
            else: (im.convert('RGB') if n in ('szene', 'buehne') else im).save(f'{OUT}/{n}.webp', quality=86, method=6)
