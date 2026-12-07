# -*- coding: utf-8 -*-
"""Blog list covers: one drawn SVG per post, in the site's colours.

The motif follows the post's topic (taken from its title); the colour theme and
every measurement inside the motif are seeded by the post's slug, so no two
covers come out the same and a rebuild always gives the same picture.
"""
import math, random, re, zlib

W, H = 640, 360
THEMES = {
    'navy': {'bg': ('#011E41', '#073A6E'), 'ink': '#ffffff', 'hi': '#19B4E6', 'base': '#011E41'},
    'blue': {'bg': ('#10A9DB', '#0570A0'), 'ink': '#ffffff', 'hi': '#011E41', 'base': '#0793C3'},
    'ice': {'bg': ('#F1FAFD', '#CDEAF6'), 'ink': '#011E41', 'hi': '#0793C3', 'base': '#ffffff'},
    'dusk': {'bg': ('#011E41', '#0793C3'), 'ink': '#ffffff', 'hi': '#9BE4FB', 'base': '#04407A'},
}
ORDER = ['navy', 'ice', 'blue', 'dusk']
f = lambda v: ('%.1f' % v).rstrip('0').rstrip('.')


def pts(seq):
    return ' '.join('%s,%s' % (f(x), f(y)) for x, y in seq)


def check(cx, cy, s, col, w):
    return '<path d="M%s %s l%s %s l%s %s" fill="none" stroke="%s" stroke-width="%s" stroke-linecap="round" stroke-linejoin="round"/>' % (
        f(cx - s), f(cy), f(s * .7), f(s * .7), f(s * 1.3), f(-s * 1.4), col, f(w))


# ------------------------------------------------------------------ motifs
def matrix(r, t):  # risk: a heat map
    o, cell, gap, cols, rows = [], 70, 12, 6, 4
    x0, y0 = (W - cols * cell - (cols - 1) * gap) / 2.0, (H - rows * cell - (rows - 1) * gap) / 2.0
    fx, fy = r.random() < .5, r.random() < .5
    cells = []
    for i in range(cols):
        for j in range(rows):
            a, b = (i if fx else cols - 1 - i) / (cols - 1.0), (j if fy else rows - 1 - j) / (rows - 1.0)
            cells.append(((a + b) / 2 + r.uniform(-.12, .12), i, j))
    hot = set(c[1:] for c in sorted(cells, reverse=True)[:r.choice([2, 3, 3])])
    for heat, i, j in cells:
        x, y = x0 + i * (cell + gap), y0 + j * (cell + gap)
        if (i, j) in hot:
            o.append('<rect x="%s" y="%s" width="%d" height="%d" rx="14" fill="%s"/>' % (f(x), f(y), cell, cell, t['hi']))
        else:
            o.append('<rect x="%s" y="%s" width="%d" height="%d" rx="14" fill="%s" opacity="%.2f"/>' % (f(x), f(y), cell, cell, t['ink'], .07 + .5 * max(0, min(1, heat))))
    return ''.join(o)


def shield(r, t):  # cyber security
    o = []
    for i in range(16):
        for j in range(9):
            if r.random() < .78:
                x, y = 20 + i * 40, 20 + j * 40
                if r.random() < .06:
                    o.append('<rect x="%d" y="%d" width="10" height="10" rx="2" fill="%s" opacity=".8"/>' % (x - 5, y - 5, t['hi']))
                else:
                    o.append('<circle cx="%d" cy="%d" r="2.6" fill="%s" opacity="%.2f"/>' % (x, y, t['ink'], r.uniform(.1, .38)))
    cx = r.choice([250, 320, 390])
    d = 'M0 -128 L104 -92 V-4 C104 70 54 110 0 132 C-54 110 -104 70 -104 -4 V-92 Z'
    o.append('<g transform="translate(%d 182)">' % cx)
    o.append('<path d="%s" transform="scale(1.3)" fill="none" stroke="%s" stroke-width="1.5" opacity=".3"/>' % (d, t['ink']))
    o.append('<path d="%s" transform="scale(1.15)" fill="%s" stroke="%s" stroke-width="2" stroke-opacity=".5"/>' % (d, t['base'], t['ink']))
    o.append('<path d="%s" fill="%s" fill-opacity=".14" stroke="%s" stroke-width="5" stroke-linejoin="round"/>' % (d, t['ink'], t['hi']))
    if r.random() < .5:
        o.append('<circle cy="-14" r="20" fill="%s"/><path d="M-9 -4 L-15 46 H15 L9 -4 Z" fill="%s"/>' % (t['hi'], t['hi']))
    else:
        o.append('<rect x="-34" y="-12" width="68" height="54" rx="10" fill="%s"/><path d="M-20 -12 V-30 a20 20 0 0 1 40 0 V-12" fill="none" stroke="%s" stroke-width="9"/>' % (t['hi'], t['hi']))
    o.append('</g>')
    return ''.join(o)


def leaf(r, t):  # ESG: three spheres and a leaf
    o, rot = [], r.uniform(0, 120)
    o.append('<circle cx="320" cy="182" r="%d" fill="none" stroke="%s" stroke-width="1.5" opacity=".28" stroke-dasharray="%d %d"/>' % (r.randint(200, 250), t['ink'], r.randint(3, 14), r.randint(8, 16)))
    for k, op in enumerate((.2, .12, .28)):
        a = math.radians(rot + k * 120)
        o.append('<circle cx="%s" cy="%s" r="98" fill="%s" fill-opacity="%.2f" stroke="%s" stroke-opacity=".55" stroke-width="2"/>' % (f(320 + 66 * math.cos(a)), f(182 + 66 * math.sin(a)), t['ink'], op, t['ink']))
    o.append('<g transform="translate(320 186) rotate(%d)">' % r.randint(-28, 28))
    o.append('<path d="M0 66 C-62 30 -50 -44 0 -72 C50 -44 62 30 0 66 Z" fill="%s"/>' % t['hi'])
    o.append('<path d="M0 84 V-36 M0 26 L-24 4 M0 0 L22 -20" fill="none" stroke="%s" stroke-width="5" stroke-linecap="round"/>' % t['base'])
    o.append('</g>')
    for _ in range(r.randint(5, 9)):
        a, d = r.uniform(0, 6.283), r.uniform(175, 235)
        o.append('<circle cx="%s" cy="%s" r="%s" fill="%s" opacity=".7"/>' % (f(320 + d * math.cos(a) * 1.25), f(182 + d * math.sin(a) * .7), f(r.uniform(3, 7)), t['hi']))
    return ''.join(o)


def sheets(r, t):  # document management: a stack of pages
    o, cx = [], r.choice([270, 320, 370])
    for k in range(r.randint(4, 7)):
        y = 50 + k * r.randint(38, 52)
        o.append('<rect x="-20" y="%d" width="700" height="2" fill="%s" opacity=".1"/>' % (y, t['ink']))
    a1, a2 = r.uniform(-20, -9), r.uniform(8, 19)
    for a, op in ((a1, .22), (a2, .38)):
        o.append('<rect x="-100" y="-128" width="200" height="256" rx="16" fill="%s" opacity="%.2f" transform="translate(%d 184) rotate(%s)"/>' % (t['ink'], op, cx, f(a)))
    o.append('<g transform="translate(%d 184) rotate(%s)">' % (cx, f(r.uniform(-4, 4))))
    o.append('<path d="M-100 -112 a16 16 0 0 1 16 -16 H56 L100 -84 V112 a16 16 0 0 1 -16 16 H-84 a16 16 0 0 1 -16 -16 Z" fill="#ffffff" stroke="#0793C3" stroke-opacity=".35" stroke-width="2"/>')
    o.append('<path d="M56 -128 V-100 a16 16 0 0 0 16 16 H100 Z" fill="#0793C3" opacity=".3"/>')
    o.append('<rect x="-74" y="-92" width="%d" height="14" rx="7" fill="#011E41"/>' % r.randint(70, 105))
    for k in range(5):
        o.append('<rect x="-74" y="%d" width="%d" height="10" rx="5" fill="#0793C3" opacity="%.2f"/>' % (-52 + k * 30, r.randint(70, 148), r.choice([.3, .45, .6])))
    o.append('</g>')
    tx, ty = cx + r.choice([-170, 170]), r.choice([96, 268])
    o.append('<circle cx="%d" cy="%d" r="30" fill="%s"/>' % (tx, ty, t['hi']) + check(tx - 3, ty + 2, 10, t['base'], 6))
    return ''.join(o)


def checklist(r, t):  # audit: a checklist under the glass
    o = ['<rect x="84" y="36" width="400" height="288" rx="22" fill="%s" fill-opacity=".08" stroke="%s" stroke-opacity=".3" stroke-width="2"/>' % (t['ink'], t['ink'])]
    done = set(r.sample(range(4), r.choice([2, 3])))
    for k in range(4):
        y = 82 + k * 65
        if k in done:
            o.append('<circle cx="134" cy="%d" r="19" fill="%s"/>' % (y, t['hi']) + check(132, y + 1, 7, t['base'], 5))
        else:
            o.append('<circle cx="134" cy="%d" r="17.5" fill="none" stroke="%s" stroke-opacity=".55" stroke-width="3"/>' % (y, t['ink']))
        o.append('<rect x="172" y="%d" width="%d" height="14" rx="7" fill="%s" opacity=".6"/>' % (y - 16, r.randint(150, 270), t['ink']))
        o.append('<rect x="172" y="%d" width="%d" height="10" rx="5" fill="%s" opacity=".25"/>' % (y + 6, r.randint(90, 200), t['ink']))
    mx, my = r.randint(480, 520), r.randint(190, 240)
    o.append('<path d="M%d %d l52 52" stroke="%s" stroke-width="18" stroke-linecap="round"/>' % (mx + 40, my + 40, t['hi']))
    o.append('<circle cx="%d" cy="%d" r="56" fill="%s" stroke="%s" stroke-width="12"/>' % (mx, my, t['base'], t['hi']))
    o.append('<path d="M%d %d a34 34 0 0 1 34 -34" fill="none" stroke="%s" stroke-opacity=".5" stroke-width="5" stroke-linecap="round"/>' % (mx - 34, my, t['ink']))
    return ''.join(o)


def dial(r, t):  # compliance: a gauge
    o, cx, cy, R = [], 320, 262, 176
    fr = r.uniform(.58, .93)
    for k in range(25):
        a = math.radians(180 - k * 7.5)
        r1, r2 = R + 30, R + (48 if k % 4 == 0 else 39)
        o.append('<line x1="%s" y1="%s" x2="%s" y2="%s" stroke="%s" stroke-opacity="%s" stroke-width="3" stroke-linecap="round"/>' % (
            f(cx + r1 * math.cos(a)), f(cy - r1 * math.sin(a)), f(cx + r2 * math.cos(a)), f(cy - r2 * math.sin(a)), t['ink'], '.6' if k % 4 == 0 else '.25'))
    o.append('<path d="M%d %d A%d %d 0 0 1 %d %d" fill="none" stroke="%s" stroke-opacity=".18" stroke-width="30" stroke-linecap="round"/>' % (cx - R, cy, R, R, cx + R, cy, t['ink']))
    a = math.radians(180 - 180 * fr)
    ex, ey = cx + R * math.cos(a), cy - R * math.sin(a)
    o.append('<path d="M%d %d A%d %d 0 0 1 %s %s" fill="none" stroke="%s" stroke-width="30" stroke-linecap="round"/>' % (cx - R, cy, R, R, f(ex), f(ey), t['hi']))
    o.append('<circle cx="%s" cy="%s" r="9" fill="%s"/>' % (f(ex), f(ey), t['base']))
    o.append('<circle cx="%d" cy="%d" r="%d" fill="none" stroke="%s" stroke-opacity=".25" stroke-width="2" stroke-dasharray="4 9"/>' % (cx, cy, R - 44, t['ink']))
    o.append('<circle cx="%d" cy="%d" r="62" fill="%s" fill-opacity=".14" stroke="%s" stroke-opacity=".4" stroke-width="2"/>' % (cx, cy - 48, t['ink'], t['ink']))
    o.append(check(cx - 6, cy - 44, 20, t['hi'], 11))
    return ''.join(o)


def trio(r, t):  # GRC: three linked rings
    o, rot = [], r.uniform(-90, 30)
    o.append('<circle cx="320" cy="180" r="205" fill="none" stroke="%s" stroke-opacity=".22" stroke-width="1.5"/>' % t['ink'])
    o.append('<circle cx="320" cy="180" r="258" fill="none" stroke="%s" stroke-opacity=".14" stroke-width="1.5" stroke-dasharray="3 10"/>' % t['ink'])
    cols = [(t['ink'], '.9'), (t['hi'], '1'), (t['ink'], '.45')]
    r.shuffle(cols)
    for k, (c, op) in enumerate(cols):
        a = math.radians(rot + k * 120)
        o.append('<circle cx="%s" cy="%s" r="82" fill="%s" fill-opacity=".06" stroke="%s" stroke-opacity="%s" stroke-width="16"/>' % (f(320 + 62 * math.cos(a)), f(180 + 62 * math.sin(a)), t['ink'], c, op))
    for k in range(r.randint(3, 6)):
        a, rad = r.uniform(0, 6.283), r.choice([205, 258])
        o.append('<circle cx="%s" cy="%s" r="%d" fill="%s"/>' % (f(320 + rad * math.cos(a)), f(180 + rad * math.sin(a)), r.randint(5, 9), t['hi']))
    return ''.join(o)


def honeycomb(r, t):  # health, safety, environment
    o, s = [], 46
    hexp = lambda cx, cy, k=1.0: pts((cx + s * k * math.cos(math.radians(60 * i - 30)), cy + s * k * math.sin(math.radians(60 * i - 30))) for i in range(6))
    w, grid = math.sqrt(3) * s, []
    for row in range(-1, 7):
        for col in range(-1, 10):
            grid.append((col * w + (w / 2 if row % 2 else 0) + 10, row * 1.5 * s + 14, row, col))
    centre = min(grid, key=lambda g: abs(g[0] - r.choice([230, 320, 410])) + abs(g[1] - 180))
    for cx, cy, row, col in grid:
        if (cx, cy) == centre[:2]:
            continue
        fill = r.random() < .2
        o.append('<polygon points="%s" fill="%s" fill-opacity="%.2f" stroke="%s" stroke-opacity=".28" stroke-width="2"/>' % (hexp(cx, cy, .92), t['ink'], r.uniform(.12, .4) if fill else 0, t['ink']))
    cx, cy = centre[:2]
    o.append('<polygon points="%s" fill="%s"/>' % (hexp(cx, cy, 1.6), t['base']))
    o.append('<polygon points="%s" fill="%s" stroke="%s" stroke-width="8" stroke-linejoin="round"/>' % (hexp(cx, cy, 1.38), t['hi'], t['hi']))
    o.append('<path d="M%s %s h28 v-20 h20 v20 h28 v20 h-28 v20 h-20 v-20 h-28 z" fill="%s" transform="translate(-38 -10)"/>' % (f(cx), f(cy), t['base']))
    return ''.join(o)


def rosette(r, t):  # quality / ISO: a seal
    o, n, cx, cy = [], r.choice([14, 16, 18, 20]), 320, 160
    for rad in (150, 205, 262):
        o.append('<circle cx="%d" cy="%d" r="%d" fill="none" stroke="%s" stroke-opacity=".2" stroke-width="1.5" stroke-dasharray="%d %d"/>' % (cx, cy, rad, t['ink'], r.randint(2, 30), r.randint(6, 14)))
    lean = r.randint(-8, 8)
    o.append('<path d="M-52 60 L-78 186 L-40 162 L-14 196 L4 70 Z M52 60 L78 186 L40 162 L14 196 L-4 70 Z" fill="%s" opacity=".85" transform="translate(%d %d) rotate(%d)"/>' % (t['hi'], cx, cy, lean))
    star = [(cx + (112 if i % 2 == 0 else 98) * math.cos(math.pi * i / n), cy + (112 if i % 2 == 0 else 98) * math.sin(math.pi * i / n)) for i in range(2 * n)]
    o.append('<polygon points="%s" fill="%s" stroke="%s" stroke-opacity=".55" stroke-width="2" stroke-linejoin="round"/>' % (pts(star), t['base'], t['ink']))
    o.append('<circle cx="%d" cy="%d" r="80" fill="%s" fill-opacity=".1" stroke="%s" stroke-width="5"/>' % (cx, cy, t['ink'], t['hi']))
    o.append('<circle cx="%d" cy="%d" r="66" fill="none" stroke="%s" stroke-opacity=".4" stroke-width="1.5" stroke-dasharray="2 7"/>' % (cx, cy, t['ink']))
    o.append(check(cx - 6, cy + 4, 24, t['ink'], 13))
    return ''.join(o)


def rays(r, t):  # awards: a star with rays
    o, cx, cy, n = [], 320, 186, r.randint(18, 28)
    off = r.uniform(0, 1)
    for k in range(n):
        a = (k + off) * 2 * math.pi / n
        r2 = r.uniform(170, 380)
        o.append('<line x1="%s" y1="%s" x2="%s" y2="%s" stroke="%s" stroke-opacity="%.2f" stroke-width="%d" stroke-linecap="round"/>' % (
            f(cx + 118 * math.cos(a)), f(cy + 118 * math.sin(a)), f(cx + r2 * math.cos(a)), f(cy + r2 * math.sin(a)), t['ink'], r.uniform(.12, .45), r.choice([4, 6, 8])))
    o.append('<circle cx="%d" cy="%d" r="96" fill="%s" fill-opacity=".1" stroke="%s" stroke-opacity=".5" stroke-width="2"/>' % (cx, cy, t['ink'], t['ink']))
    rot = r.uniform(-14, 14)
    star = [(74 if i % 2 == 0 else 31) for i in range(10)]
    o.append('<polygon points="%s" fill="%s" stroke="%s" stroke-width="8" stroke-linejoin="round" transform="translate(%d %d) rotate(%s)"/>' % (
        pts((rad * math.sin(math.pi * i / 5), -rad * math.cos(math.pi * i / 5)) for i, rad in enumerate(star)), t['hi'], t['hi'], cx, cy + 4, f(rot)))
    for _ in range(r.randint(8, 14)):
        x, y = r.uniform(30, 610), r.uniform(24, 336)
        if abs(x - cx) < 130 and abs(y - cy) < 120:
            continue
        o.append('<rect x="%s" y="%s" width="12" height="12" rx="3" fill="%s" opacity=".75" transform="rotate(%d %s %s)"/>' % (f(x), f(y), t['hi'], r.randint(0, 80), f(x), f(y)))
    return ''.join(o)


def network(r, t):  # fraud detection / AI: a network with one flagged node
    o, nodes = [], []
    for i in range(5):
        for j in range(3):
            if r.random() < .9:
                nodes.append((64 + i * 128 + r.uniform(-36, 36), 60 + j * 120 + r.uniform(-30, 30)))
    seen = set()
    for a, p in enumerate(nodes):
        near = sorted(range(len(nodes)), key=lambda b: (nodes[b][0] - p[0]) ** 2 + (nodes[b][1] - p[1]) ** 2)[1:r.choice([3, 3, 4])]
        for b in near:
            if (min(a, b), max(a, b)) not in seen:
                seen.add((min(a, b), max(a, b)))
                o.append('<line x1="%s" y1="%s" x2="%s" y2="%s" stroke="%s" stroke-opacity=".3" stroke-width="2"/>' % (f(p[0]), f(p[1]), f(nodes[b][0]), f(nodes[b][1]), t['ink']))
    flag = min(range(len(nodes)), key=lambda a: abs(nodes[a][0] - r.choice([220, 320, 420])) + abs(nodes[a][1] - 180))
    for a, (x, y) in enumerate(nodes):
        if a == flag:
            for rad, op in ((64, .22), (44, .45)):
                o.append('<circle cx="%s" cy="%s" r="%d" fill="none" stroke="%s" stroke-opacity="%s" stroke-width="3"/>' % (f(x), f(y), rad, t['hi'], op))
            o.append('<circle cx="%s" cy="%s" r="24" fill="%s"/>' % (f(x), f(y), t['hi']))
            o.append('<path d="M%s %s v14 M%s %s v.1" stroke="%s" stroke-width="6" stroke-linecap="round"/>' % (f(x), f(y - 11), f(x), f(y + 12), t['base']))
        else:
            rad = r.choice([7, 9, 12])
            o.append('<circle cx="%s" cy="%s" r="%d" fill="%s" stroke="%s" stroke-opacity=".8" stroke-width="3"/>' % (f(x), f(y), rad, t['base'], t['ink']))
    return ''.join(o)


def loop(r, t):  # continuity / resilience: an endless loop
    o = []
    for k in range(r.randint(2, 4)):
        y, amp, ph, wl = r.uniform(40, 320), r.uniform(10, 34), r.uniform(0, 6.283), r.uniform(120, 260)
        o.append('<polyline points="%s" fill="none" stroke="%s" stroke-opacity=".16" stroke-width="2"/>' % (pts((x, y + amp * math.sin(x / wl * 6.283 + ph)) for x in range(-10, 660, 12)), t['ink']))
    def lem(scale):
        out = []
        for i in range(121):
            a = i / 120.0 * 2 * math.pi
            d = 1 + math.sin(a) ** 2
            out.append((320 + 236 * scale * math.cos(a) / d, 180 + 300 * scale * math.sin(a) * math.cos(a) / d))
        return out
    main = r.choice([0, 1])
    for k, sc in enumerate((1.0, .8, .6)):
        col, op, w = (t['hi'], '1', 16) if k == main else (t['ink'], '.35', 6)
        o.append('<polygon points="%s" fill="none" stroke="%s" stroke-opacity="%s" stroke-width="%d" stroke-linejoin="round"/>' % (pts(lem(sc)), col, op, w))
    p = lem((1.0, .8)[main])[r.choice([8, 22, 52, 68, 98, 112])]
    o.append('<circle cx="%s" cy="%s" r="20" fill="%s" stroke="%s" stroke-width="7"/>' % (f(p[0]), f(p[1]), t['base'], t['ink']))
    return ''.join(o)


def bars(r, t):  # trends and numbers: a chart
    o, n = [], r.choice([8, 9, 10])
    bw = 36
    gap = (520 - n * bw) / (n - 1.0)
    for k in range(5):
        o.append('<line x1="50" y1="%d" x2="590" y2="%d" stroke="%s" stroke-opacity=".12" stroke-width="1.5"/>' % (62 + k * 62, 62 + k * 62, t['ink']))
    down = r.random() < .2
    hs = [max(40, min(230, 60 + (n - 1 - i if down else i) * (150.0 / n) + r.uniform(-34, 40))) for i in range(n)]
    top = hs.index(max(hs))
    line = []
    for i, h in enumerate(hs):
        x = 60 + i * (bw + gap)
        o.append('<rect x="%s" y="%s" width="%d" height="%s" rx="8" fill="%s" opacity="%s"/>' % (f(x), f(310 - h), bw, f(h), t['hi'] if i == top else t['ink'], '1' if i == top else '%.2f' % r.uniform(.2, .45)))
        line.append((x + bw / 2.0, 310 - h - r.uniform(24, 44)))
    o.append('<polyline points="%s" fill="none" stroke="%s" stroke-width="4" stroke-linejoin="round" stroke-linecap="round"/>' % (pts(line), t['ink']))
    for x, y in line:
        o.append('<circle cx="%s" cy="%s" r="6" fill="%s" stroke="%s" stroke-width="3"/>' % (f(x), f(y), t['base'], t['ink']))
    o.append('<line x1="50" y1="311" x2="590" y2="311" stroke="%s" stroke-opacity=".5" stroke-width="2"/>' % t['ink'])
    return ''.join(o)


MOTIFS = {'matrix': matrix, 'shield': shield, 'leaf': leaf, 'sheets': sheets, 'checklist': checklist, 'dial': dial, 'trio': trio,
          'honeycomb': honeycomb, 'rosette': rosette, 'rays': rays, 'network': network, 'loop': loop, 'bars': bars}
# first match wins
TOPICS = [(r'fraud', 'network'), (r'award', 'rays'), (r'\besg\b', 'leaf'), (r'document', 'sheets'), (r'iso 9001|quality', 'rosette'),
          (r'\bq?hse\b', 'honeycomb'), (r'audit', 'checklist'), (r'cyber|information security|sama', 'shield'),
          (r'continuity|resilience', 'loop'), (r'\bgrc\b|governance', 'trio'), (r'compliance|ethics', 'dial'),
          (r'risk|\berm\b', 'matrix'), (r'', 'bars')]
# once a motif has been drawn in all four colour themes, the topic moves on to a second motif
SECOND = {'shield': 'network', 'checklist': 'bars', 'matrix': 'dial', 'trio': 'loop', 'sheets': 'rosette'}


def assign(posts):
    """Gives every post a (motif, theme) pair that no other post has, avoiding the previous card's theme."""
    used, prev, out = set(), None, []
    for p in posts:
        title = p['title'].lower()
        motif = next(m for rx, m in TOPICS if re.search(rx, title))
        if all((motif, th) in used for th in ORDER):
            motif = SECOND.get(motif, 'bars')
        start = zlib.crc32(p['slug'].encode('utf-8')) % 4
        ring = ORDER[start:] + ORDER[:start]
        free = [th for th in ring if (motif, th) not in used] or ring
        theme = next((th for th in free if th != prev), free[0])
        used.add((motif, theme))
        prev = theme
        out.append((motif, theme))
    return out


def svg(slug, motif, theme):
    t = THEMES[theme]
    r = random.Random(zlib.crc32(slug.encode('utf-8')))
    x1, y1, x2, y2 = r.choice([(0, 0, 1, 1), (1, 0, 0, 1), (0, 0, 0, 1)])
    return ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %d %d" role="img" aria-hidden="true">'
            '<defs><linearGradient id="g" x1="%d" y1="%d" x2="%d" y2="%d"><stop offset="0" stop-color="%s"/><stop offset="1" stop-color="%s"/></linearGradient>'
            '<clipPath id="c"><rect width="%d" height="%d"/></clipPath></defs>'
            '<rect width="%d" height="%d" fill="url(#g)"/><g clip-path="url(#c)">%s</g></svg>') % (
        W, H, x1, y1, x2, y2, t['bg'][0], t['bg'][1], W, H, W, H, MOTIFS[motif](r, t))
