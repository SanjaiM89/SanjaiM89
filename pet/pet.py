#!/usr/bin/env python3
"""The tiny pixel penguin at the top of my profile README.

It naps in the snow until a fish drops in, pops up and gulps the next one, then
talks: its beak opens on every syllable while "hi, i'm sanjai" fills a pixel
speech bubble word by word. A little crab pops up for "kernel in rust", the
penguin hops, blinks while you read, and ducks back down for a nap.

Beside it, the panel shows one number: my total contributions this month, read
from my public contribution graph (or the GraphQL API when GITHUB_TOKEN is set).

The SVGs use CSS animation only, with the art inlined as plain rects and no
scripts, so GitHub shows them as plain images. The story plays on a 12 second
loop. Anyone with reduced motion sees the finished picture, standing still.
Standard library only; run it to redraw pet-light.svg and pet-dark.svg.
"""
import datetime as dt, json, os, re, urllib.request

USER = "SanjaiM89"          # whose contribution graph feeds the number
HERE = os.path.dirname(os.path.abspath(__file__))

P = 6                       # one art pixel, in display pixels
AW, AH = 44, 40             # the penguin's canvas, in art pixels

# the penguin's own colours
CH = {
    "k": "#16213A",         # body
    "K": "#3C5C8C",         # body rim, so the penguin reads on the night sky too
    "w": "#F6FAFF",         # face and belly
    "W": "#DCEBFA",         # belly shade
    "o": "#F87014",         # beak and feet
    "O": "#C75207",         # beak shade
    "c": "#F7A8B8",         # cheeks
    "e": "#0A1B55",         # eyes
    "s": "#FFFFFF",         # eye sparkle
    "m": "#3A1203",         # open mouth
    "r": "#E5484D",         # crab
    "f": "#9BD9FF",         # fish
    "F": "#D9F0FF",         # fish belly
    "b": "#16305C",         # fish and crab ink
}


class Art:
    """A little pixel canvas: paint cells by character, then emit them as merged rects."""

    def __init__(self, w, h):
        self.w, self.h = w, h
        self.cells = {}

    def put(self, x, y, ch):
        if 0 <= x < self.w and 0 <= y < self.h:
            self.cells[(x, y)] = ch

    def ellipse(self, cx, cy, rx, ry, ch, under=None):
        for y in range(self.h):
            for x in range(self.w):
                if ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2 > 1:
                    continue
                if under is not None and (x, y) not in under:
                    continue
                self.put(x, y, ch)

    def rects(self, x0, y0, u):
        """Cells as rects merged along each row, each with its own fill."""
        rows = {}
        for (x, y), ch in self.cells.items():
            rows.setdefault(y, []).append((x, ch))
        out = []
        for y, cs in sorted(rows.items()):
            cs.sort()
            s, ch = cs[0]
            prev = s
            for x, c in cs[1:] + [(None, None)]:
                if x is not None and x == prev + 1 and c == ch:
                    prev = x
                    continue
                out.append(f'<rect x="{x0 + s * u}" y="{y0 + y * u}" width="{(prev - s + 1) * u}" '
                           f'height="{u}" fill="{CH[ch]}"/>')
                if x is not None:
                    s = prev = x
                    ch = c
        return "".join(out)


# ------------------------------------------------------------------ the penguin
def penguin_body():
    a = Art(AW, AH)
    head, body, belly, face = (22, 11, 12, 10), (22, 26.5, 14, 11.5), (22, 27, 10, 10), (22, 11, 7.5, 6.5)
    fl, fr = (9.5, 21, 2.8, 7), (34.5, 21, 2.8, 7)
    sil = set()
    for y in range(AH):
        for x in range(AW):
            if (any(((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2 <= 1 for cx, cy, rx, ry in (head, body, fl, fr))):
                sil.add((x, y))
    rim = {(x + dx, y + dy) for x, y in sil for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))} - sil
    for x, y in rim:
        a.put(x, y, "K")
    for x, y in sil:
        a.put(x, y, "k")
    a.ellipse(*face, "w", under=sil)
    a.ellipse(*belly, "w", under=sil)
    bell = {(x, y) for y in range(AH) for x in range(AW) if ((x - 22) / 10) ** 2 + ((y - 27) / 10) ** 2 <= 1}
    a.ellipse(22, 33, 9, 4.5, "W", under=bell)        # a little shade at the bottom of the belly
    # the closed beak
    for dy, half in ((0, 1), (1, 1), (2, 0)):
        for dx in range(-half, half + 1):
            a.put(22 + dx, 13 + dy, "o")
    a.put(22, 15, "O")
    # cheeks
    for cx in (15, 29):
        a.put(cx, 12, "c")
        a.put(cx, 13, "c")
    # feet: two little webbed slabs
    for fx in (15, 26):
        for dy in range(2):
            for dx in range(6):
                if dy == 0 or 1 <= dx <= 4:
                    a.put(fx + dx, 38 + dy, "o")
        a.put(fx + 5, 39, "O")
    return a


def eyes(shape):
    """The face layer: open eyes, a blink, or happy ^ ^."""
    a = Art(AW, AH)
    for ex in (17, 26):
        if shape == "open":
            for dy in range(3):
                a.put(ex, 9 + dy, "e")
                a.put(ex + 1, 9 + dy, "e")
            a.put(ex, 9, "s")
        elif shape == "blink":
            a.put(ex, 10, "e")
            a.put(ex + 1, 10, "e")
        else:                                   # happy
            a.put(ex - 1, 10, "e")
            a.put(ex, 9, "e")
            a.put(ex + 1, 10, "e")
            a.put(ex + 2, 10, "e")
    return a


def talk():
    """The open beak, drawn over the closed one on each syllable."""
    a = Art(AW, AH)
    rows = [".ooo.", "ommmo", "ommmo", ".ooo."]
    for dy, row in enumerate(rows):
        for dx, ch in enumerate(row):
            if ch != ".":
                a.put(20 + dx, 12 + dy, ch)
    return a


def crab():
    a = Art(18, 14)
    rows = [
        "..kkk..........kkk..",
        ".krrrk........krrrk.",
        ".krr.rk......kr.rrk.",
        ".krr.rk......kr.rrk.",
        "..krrrk......krrrk..",
        "...kkrkk....kkrkk...",
        "....krrkkkkkkrrk....",
        ".....kkrrrrrrkk.....",
        "....kkrrrrrrrrkk....",
        "...krrrrrrrrrrrrk...",
        "...krssrrrrrrssrk...",
        "...kresrrrrrrserk...",
        "....kkrrrrrrrrkk....",
        "......kk.kk.kk......",
    ]
    for y, row in enumerate(rows):
        for x, ch in enumerate(row):
            if ch != ".":
                a.put(x, y, ch)
    return a


def fish():
    a = Art(14, 7)
    rows = [
        ".....kkkkkk...",
        "kkkk.kffffffk.",
        "kkkkkfffFfffFk",
        "kkkk.kffffffk.",
        ".....kkkkkk...",
    ]
    for y, row in enumerate(rows):
        for x, ch in enumerate(row):
            if ch != ".":
                a.put(x, y, ch)
    a.put(10, 2, "b")
    return a


BODY, EYES, BLINK, HAPPY, TALK, CRAB, FISH = (penguin_body(), eyes("open"), eyes("blink"), eyes("happy"),
                                             talk(), crab(), fish())


# ------------------------------------------------------------------ pixel font
GLYPHS = {
    "a": ["....", "....", ".##.", "...#", ".###", "#..#", ".###", "....", "...."],
    "e": ["....", "....", ".##.", "#..#", "####", "#...", ".###", "....", "...."],
    "g": ["....", "....", ".###", "#..#", "#..#", "#..#", ".###", "...#", ".##."],
    "h": ["#...", "#...", "###.", "#..#", "#..#", "#..#", "#..#", "....", "...."],
    "i": ["#", ".", "#", "#", "#", "#", "#", ".", "."],
    "j": [".#", "..", ".#", ".#", ".#", ".#", ".#", ".#", "#."],
    "k": ["#...", "#...", "#..#", "#.#.", "##..", "#.#.", "#..#", "....", "...."],
    "l": ["#", "#", "#", "#", "#", "#", "#", ".", "."],
    "m": [".....", ".....", "##.#.", "#.#.#", "#.#.#", "#.#.#", "#.#.#", ".....", "....."],
    "n": ["....", "....", "###.", "#..#", "#..#", "#..#", "#..#", "....", "...."],
    "o": ["....", "....", ".##.", "#..#", "#..#", "#..#", ".##.", "....", "...."],
    "p": ["....", "....", "###.", "#..#", "#..#", "#..#", "###.", "#...", "#..."],
    "r": ["....", "....", "#.##", "##..", "#...", "#...", "#...", "....", "...."],
    "s": ["....", "....", ".###", "#...", ".##.", "...#", "###.", "....", "...."],
    "t": ["...", ".#.", "###", ".#.", ".#.", ".#.", ".##", "...", "..."],
    "u": ["....", "....", "#..#", "#..#", "#..#", "#..#", ".###", "....", "...."],
    "y": ["....", "....", "#..#", "#..#", "#..#", "#..#", ".###", "...#", "###."],
    "z": ["....", "....", "####", "...#", "..#.", ".#..", "####", "....", "...."],
    "+": [".....", ".....", "..#..", "..#..", "#####", "..#..", "..#..", ".....", "....."],
    "1": [".#.", "##.", ".#.", ".#.", ".#.", ".#.", "###", "...", "..."],
    ",": [".", ".", ".", ".", ".", ".", "#", "#", "."],
    "'": ["#", "#", ".", ".", ".", ".", ".", ".", "."],
}
U, SPACE, PITCH = 3, 3, 11


def wordw(w):
    return sum(len(GLYPHS[c][0]) for c in w) + len(w) - 1


def pixword(w, x0, y0, u=U):
    out, col = [], 0
    for ch in w:
        gl = GLYPHS[ch]
        gw = len(gl[0])
        for r, row in enumerate(gl):
            c = 0
            while c < gw:
                if row[c] != "#":
                    c += 1
                    continue
                s = c
                while c < gw and row[c] == "#":
                    c += 1
                out.append(f'<rect x="{x0 + (col + s) * u}" y="{y0 + r * u}" width="{(c - s) * u}" height="{u}"/>')
        col += gw + 1
    return "".join(out)


def bubble(fw, fh, tail=4):
    L = tail + 1
    fill = {(c, r) for r in range(1, fh + 1) for c in range(L, L + fw)}
    fill -= {(L, 1), (L + fw - 1, 1), (L, fh), (L + fw - 1, fh)}
    rt = fh - 5
    for i in range(tail):
        fill |= {(c, rt + i) for c in range(L - 1 - i, L)}
    edge = {(c + dc, r + dr) for (c, r) in fill for dc, dr in ((1, 0), (-1, 0), (0, 1), (0, -1))} - fill
    return fill, edge, L, rt + tail - 1


def rects(cellset, x0, y0, col=None, u=U):
    rows = {}
    for (c, r) in cellset:
        rows.setdefault(r, []).append(c)
    fill = f' fill="{col}"' if col else ""
    out = []
    for r, cs in sorted(rows.items()):
        cs.sort()
        s = prev = cs[0]
        for c in cs[1:] + [None]:
            if c is not None and c == prev + 1:
                prev = c
                continue
            out.append(f'<rect x="{x0 + s * u}" y="{y0 + r * u}" width="{(prev - s + 1) * u}" height="{u}"{fill}/>')
            if c is not None:
                s = prev = c
    return "".join(out)


# ------------------------------------------------------------------ data
def from_api(token):
    """Inside the GitHub Action: the GraphQL API, which doesn't change shape."""
    query = ("query($login:String!){user(login:$login){contributionsCollection{contributionCalendar"
             "{weeks{contributionDays{date contributionCount}}}}}}")
    req = urllib.request.Request("https://api.github.com/graphql",
                                 data=json.dumps({"query": query, "variables": {"login": USER}}).encode(),
                                 headers={"Authorization": f"bearer {token}", "User-Agent": "profile-pet/1.0"})
    weeks = json.load(urllib.request.urlopen(req, timeout=30))["data"]["user"]["contributionsCollection"]["contributionCalendar"]["weeks"]
    return {d["date"]: d["contributionCount"] for w in weeks for d in w["contributionDays"]}


def from_page():
    """Anywhere else: the public contribution graph on the profile page."""
    req = urllib.request.Request(f"https://github.com/users/{USER}/contributions",
                                 headers={"User-Agent": "profile-pet/1.0"})
    html = urllib.request.urlopen(req, timeout=30).read().decode()
    ids = {i: d for d, i in re.findall(r'data-date="(\d{4}-\d\d-\d\d)" id="(contribution-day-component-[\d-]+)"', html)}
    days = {}
    for i, text in re.findall(r'<tool-tip[^>]*for="(contribution-day-component-[\d-]+)"[^>]*>([^<]*)</tool-tip>', html):
        if i in ids:
            m = re.match(r"\s*(\d[\d,]*)", text)
            days[ids[i]] = int(m.group(1).replace(",", "")) if m else 0
    return days


def month_total():
    token = os.environ.get("GITHUB_TOKEN")
    days = from_api(token) if token else from_page()
    if len(days) < 300:   # something changed shape: keep the last pet rather than draw a wrong one
        raise SystemExit(f"read only {len(days)} days from the contribution graph, so the pet stays as it is")
    month = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m")
    return sum(c for d, c in days.items() if d.startswith(month))


# ------------------------------------------------------------------ scene
THEMES = {
    "light": {"card": "#F5F8FD", "edge": "#DBE6F5", "accent": "#0562EF", "text": "#0A182F", "soft": "#5B6B86",
              "empty": "#9FBFF5", "bezel": "#0A182F", "sky": "#CFE6FA", "dot": "#A9CDEF", "cloud": "#EAF4FE",
              "snow": "#FFFFFF", "snowEdge": "#D6E9FA", "shadow": "#D6E9FA", "star": "#FFFFFF"},
    "dark": {"card": "#0A182F", "edge": "#1F2E4A", "accent": "#6D9EF2", "text": "#DBE6F5", "soft": "#8C9DBA",
             "empty": "#2C3D5E", "bezel": "#2C3D5E", "sky": "#14294F", "dot": "#1E3A6E", "cloud": "#1B3560",
             "snow": "#35578C", "snowEdge": "#4A6FA5", "shadow": "#24406F", "star": "#FFFFFF"},
}
SKY_INK = "#0A1B55"
FIELD, WHITE = "#0562EF", "#FFFFFF"
CLOUDS = ["...##...", ".#####..", "########"]
CYCLE = 12.0

CSS = """
.k{font:500 10.5px ui-monospace,Menlo,monospace;letter-spacing:.1em;fill:@ACCENT}
.num{font:700 46px ui-monospace,Menlo,monospace;letter-spacing:-.02em;fill:@TEXT}
.u{font:400 11px ui-monospace,Menlo,monospace;letter-spacing:.14em;fill:@SOFT}
.cap{font:400 14px ui-sans-serif,system-ui,sans-serif;fill:@SOFT}
@keyframes breathe{0%,100%{transform:translateY(0)}50%{transform:translateY(-@PIXpx)}}
.br{animation:breathe 1.6s steps(1,end) infinite}
.z{opacity:0;animation:z 1.5s ease-out infinite}
@keyframes z{0%{opacity:0;transform:translate(0,0)}25%{opacity:1}100%{opacity:0;transform:translate(12px,-30px)}}
@keyframes drift{from{transform:translateX(-12px)}to{transform:translateX(12px)}}
.cl{animation:drift 6s ease-in-out infinite alternate}
@keyframes twinkle{0%,100%{opacity:.35}50%{opacity:1}}
.tw{animation:twinkle 3.2s ease-in-out infinite}
@media (prefers-reduced-motion:reduce){*{animation:none!important}.still{opacity:1!important;transform:none!important}}
"""
POP = "animation-timing-function:cubic-bezier(.3,1.5,.5,1)"
SPRING = "animation-timing-function:cubic-bezier(.3,1.6,.5,1)"
BOUNCE = "animation-timing-function:cubic-bezier(.3,0,.4,1)"
SWAY = "animation-timing-function:cubic-bezier(.45,0,.55,1)"
FALL = "animation-timing-function:cubic-bezier(.5,0,.9,.6)"
DUCK = "animation-timing-function:cubic-bezier(.5,0,.85,.4)"
OUT = "animation-timing-function:ease-out"
AWAY = "animation-timing-function:cubic-bezier(.55,0,1,.45)"


def draw(theme, st):
    W, H = 830, 330
    sx, sy, sw, sh = 28, 54, 470, 250
    ground = sy + sh
    hx, hy = sx + 14, ground - AH * P - 3
    mouth = (hx + 22 * P, hy + 14 * P)
    crown = hx + 22 * P
    pivot = f"transform-origin:{crown:g}px {ground}px"
    DOWN = AH * P - 4 * P

    T_WAKE, T_BUB, T_CRAB, T_HOP, T_OUT, T_SLEEP = 1.4, 2.35, 5.35, 6.6, 10.9, 11.3
    T_DOWN = T_SLEEP + .45
    FALLS = [(0.85, -36), (1.55, 44)]
    LINES = [[("hi,", 2.55, 1), ("i'm", 2.9, 1), ("sanjai", 3.25, 2)],
             [("kernel", 4.7, 2), ("in", 5.05, 1), ("rust", 5.45, 2)]]
    chatter = [(1.8, 2.04)] + [(t + .04 + j * .12, t + .04 + j * .12 + .085)
                               for line in LINES for _, t, n in line for j in range(n)]
    blinks = [(0, 1.62), (4.0, 4.12), (8.4, 8.52), (9.9, 10.02), (11.2, CYCLE)]
    happy = [(2.06, 2.5), (3.25, 3.75), (T_HOP, T_HOP + .7)]

    kf = {}

    def track(*stops):
        body = "".join(f"{t / CYCLE * 100:.3f}%{{{css}}}" for t, css in stops)
        return f"animation:{kf.setdefault(body, f'k{len(kf)}')} {CYCLE:g}s linear infinite"

    def shown(*spans):
        cuts = {0: 0}
        for a, b_ in spans:
            cuts[a] = 1
            if b_ < CYCLE:
                cuts[b_] = 0
        pts = sorted(cuts.items())
        pts.append((CYCLE, pts[-1][1]))
        return track(*[(t, f"opacity:{v};animation-timing-function:step-end") for t, v in pts])

    def between(spans):
        out, t = [], 0
        for a, b_ in sorted(spans):
            if a > t:
                out.append((t, a))
            t = max(t, b_)
        return out + ([(t, CYCLE)] if t < CYCLE else [])

    def ty(px, ease=""):
        return f"transform:translateY({px}px)" + (f";{ease}" if ease else "")

    def rot(deg, ease=""):
        return f"transform:rotate({deg}deg)" + (f";{ease}" if ease else "")

    css = CSS
    for k in ("accent", "text", "soft"):
        css = css.replace("@" + k.upper(), theme[k])
    css = css.replace("@PIX", str(P)).replace("\n", "")

    # the screen
    notch = 6
    frame = (f'M{sx + notch} {sy}H{sx + sw - notch}V{sy + notch}H{sx + sw}V{sy + sh - notch}H{sx + sw - notch}V{sy + sh}'
             f'H{sx + notch}V{sy + sh - notch}H{sx}V{sy + notch}H{sx + notch}Z')
    b = [f'<rect x=".5" y=".5" width="{W - 1}" height="{H - 1}" rx="16" fill="{theme["card"]}" stroke="{theme["edge"]}"/>',
         f'<defs><pattern id="sd" width="16" height="16" patternUnits="userSpaceOnUse" x="{sx + 7}" y="{sy + 7}">'
         f'<rect width="2" height="2" fill="{theme["dot"]}"/></pattern>'
         f'<clipPath id="scr"><path d="{frame}"/></clipPath></defs>',
         f'<path d="{frame}" fill="{theme["sky"]}"/>',
         f'<g clip-path="url(#scr)"><rect x="{sx}" y="{sy}" width="{sw}" height="{sh}" fill="url(#sd)"/>']
    cloud = {(i, j) for j, row in enumerate(CLOUDS) for i, ch in enumerate(row) if ch == "#"}
    for cx, cy, dl in [(sx + 22, sy + 14, 0), (sx + 330, sy + 10, -3)]:
        b.append(f'<g class="cl" style="animation-delay:{dl}s" shape-rendering="crispEdges">{rects(cloud, cx, cy, theme["cloud"], 6)}</g>')
    # a couple of bright stars that twinkle
    for i, (tx, tyy) in enumerate([(sx + 90, sy + 40), (sx + 250, sy + 26), (sx + 420, sy + 52)]):
        b.append(f'<g class="tw" style="animation-delay:{i * .8}s" fill="{theme["star"]}" shape-rendering="crispEdges">'
                 f'<rect x="{tx - 4}" y="{tyy - 1}" width="10" height="2"/><rect x="{tx - 1}" y="{tyy - 4}" width="2" height="10"/></g>')
    # the snow
    b.append(f'<rect x="{sx}" y="{ground - 14}" width="{sw}" height="14" fill="{theme["snow"]}"/>')
    b.append(f'<rect x="{sx}" y="{ground - 14}" width="{sw}" height="2" fill="{theme["snowEdge"]}"/>')
    for mx in (sx + 34, sx + 138, sx + 252, sx + 380):
        b.append(f'<g fill="{theme["snow"]}" shape-rendering="crispEdges">'
                 f'<rect x="{mx}" y="{ground - 20}" width="36" height="6"/>'
                 f'<rect x="{mx + 6}" y="{ground - 26}" width="24" height="6"/>'
                 f'<rect x="{mx + 12}" y="{ground - 32}" width="12" height="6"/></g>')

    def falling(t, dx, art):
        fall = track((0, f"opacity:0;transform:translate({dx}px,-150px)"),
                     (t, f"opacity:0;transform:translate({dx}px,-150px);{FALL}"),
                     (t + .033, f"opacity:1;{FALL}"),
                     (t + .4675, f"opacity:1;transform:translate(0,0);{FALL}"),
                     (t + .55, "opacity:0;transform:translate(0,4px)"),
                     (CYCLE, "opacity:0;transform:translate(0,4px)"))
        return f'<g style="opacity:0;{fall}" shape-rendering="crispEdges">{art}</g>'

    def plus(t, x, y):
        s = t + .47
        rise = track((0, "opacity:0;transform:translateY(4px)"),
                     (s, f"opacity:0;transform:translateY(4px);{OUT}"),
                     (s + .18, f"opacity:1;{OUT}"),
                     (s + .9, "opacity:0;transform:translateY(-22px)"),
                     (CYCLE, "opacity:0;transform:translateY(-22px)"))
        return f'<g fill="{FIELD}" shape-rendering="crispEdges" style="opacity:0;{rise}">{pixword("+1", round(x), round(y) - 14, 2)}</g>'

    # asleep: pixel z's float up off the top of its head
    zx, zy = round(crown + 16), ground - 30
    zs = "".join(f'<g class="z" style="animation-delay:{k * 0.5:.1f}s" fill="{WHITE}" shape-rendering="crispEdges">'
                 f'{pixword("z", zx + k * 3, zy - k * 4, 2)}</g>' for k in range(3))
    b.append(f'<g style="opacity:0;{shown((0, T_WAKE - .3), (T_DOWN, CYCLE))}">{zs}</g>')

    # the penguin
    b.append(f'<g fill="{theme["shadow"]}" shape-rendering="crispEdges">'
             f'<rect x="{crown - 76}" y="{ground - 4}" width="152" height="4"/>'
             f'<rect x="{crown - 60}" y="{ground - 7}" width="120" height="3"/>'
             f'<rect x="{crown - 40}" y="{ground - 9}" width="80" height="2"/></g>')

    def bumps(*ts):
        return [s for t in ts for s in ((t, ty(0, BOUNCE)), (t + .1, ty(-P, BOUNCE)), (t + .22, ty(0)))]

    moves = track((0, ty(DOWN)), (T_WAKE, ty(DOWN, POP)), (T_WAKE + .5, ty(0)),
                  (2.02, ty(0, BOUNCE)), (2.14, ty(-2 * P, BOUNCE)), (2.32, ty(0)),
                  *bumps(2.55, 2.9, 3.25),
                  *bumps(4.7, 5.05, 5.45),
                  (T_HOP, ty(0, BOUNCE)), (T_HOP + .24, ty(-5 * P, BOUNCE)), (T_HOP + .6, ty(0, BOUNCE)),
                  (T_HOP + .74, ty(-2 * P, BOUNCE)), (T_HOP + .95, ty(0)),
                  (T_SLEEP, ty(0, DUCK)), (T_DOWN, ty(DOWN)), (CYCLE, ty(DOWN)))
    sway = track((0, rot(0)), (2.45, rot(0, SWAY)), (2.74, rot(-3, SWAY)), (3.03, rot(3, SWAY)), (3.32, rot(-3, SWAY)),
                 (3.61, rot(3, SWAY)), (3.9, rot(0)),
                 (T_CRAB, rot(0, SWAY)), (T_CRAB + .3, rot(-4, SWAY)), (T_CRAB + .6, rot(4, SWAY)),
                 (T_CRAB + .9, rot(-4, SWAY)), (T_CRAB + 1.2, rot(0)),
                 (7.8, rot(0, SWAY)), (8.5, rot(-2, SWAY)), (9.2, rot(2, SWAY)), (9.9, rot(-2, SWAY)), (10.6, rot(0)),
                 (CYCLE, rot(0)))

    def art(a, x0=0, y0=0):
        return a.rects(x0, y0, P)

    # the second fish falls behind the penguin, so it vanishes into the open beak instead of over its eyes
    t1, dx1 = FALLS[0]
    t2, dx2 = FALLS[1]
    b.append(falling(t2, dx2, art(FISH, mouth[0] - 7 * P, mouth[1] - 4 * P)))

    b.append(f'<g style="{moves}"><g style="{pivot};{sway}"><g class="br">'
             + art(BODY, hx, hy)
             + f'<g style="opacity:0;{shown(*chatter)}">{art(TALK, hx, hy)}</g>'
             + f'<g class="still" style="opacity:0;{shown(*between(blinks + happy))}">{art(EYES, hx, hy)}</g>'
             + f'<g style="opacity:0;{shown(*happy)}">{art(HAPPY, hx, hy)}</g>'
             + f'<g style="opacity:0;{shown(*blinks)}">{art(BLINK, hx, hy)}</g>'
             + "</g></g></g>")

    # the crab pops up for "rust" and waves
    cbx, cby = sx + 330, ground - 14 * P - 3
    crab_in = track((0, "opacity:0;transform:translateY(16px) scale(.4)"),
                    (T_CRAB, f"opacity:0;transform:translateY(16px) scale(.4);{SPRING}"),
                    (T_CRAB + .3, "opacity:1;transform:translateY(0) scale(1)"),
                    (T_SLEEP, f"opacity:1;transform:translateY(0) scale(1);{DUCK}"),
                    (T_SLEEP + .4, "opacity:0;transform:translateY(16px) scale(.4)"),
                    (CYCLE, "opacity:0;transform:translateY(16px) scale(.4)"))
    crab_wave = track((0, rot(0)), (T_CRAB + .3, rot(0, SWAY)), (T_CRAB + .55, rot(-8, SWAY)),
                      (T_CRAB + .8, rot(8, SWAY)), (T_CRAB + 1.05, rot(-8, SWAY)), (T_CRAB + 1.3, rot(0)), (CYCLE, rot(0)))
    b.append(f'<g style="{crab_in}"><g style="transform-origin:{cbx + 9 * P}px {cby + 11 * P}px;{crab_wave}">'
             f'{art(CRAB, cbx, cby)}</g></g>')

    # the first fish lands beside it while it naps and wakes it up
    b.append(falling(t1, dx1, art(FISH, crown + 122, ground - 7 * P)))
    b.append(plus(t1, crown + 132, ground - 22))
    b.append(plus(t2, mouth[0] + 34, mouth[1] - 12))
    b.append("</g>")

    # the pixel speech bubble, one word at a time, with a hard pixel shadow
    widths = [sum(wordw(w) for w, _, _ in line) + SPACE * (len(line) - 1) for line in LINES]
    padx, padt, padb = 4, 4, 2
    fw, fh = max(widths) + 2 * padx, padt + PITCH * (len(LINES) - 1) + 9 + padb
    fill, edge, L, tip_row = bubble(fw, fh)
    bw = (L + fw + 1) * U
    bx, by = sx + sw - 8 - bw, sy + 34
    wx, wy = bx + (L + padx) * U, by + (1 + padt) * U
    words = []
    for k, line in enumerate(LINES):
        col = 0
        for w, t, _ in line:
            pop = track((0, "opacity:0;transform:translateY(6px)"),
                        (t, f"opacity:0;transform:translateY(6px);{SPRING}"),
                        (t + .24, "opacity:1;transform:translateY(0)"),
                        (CYCLE, "opacity:1;transform:translateY(0)"))
            words.append(f'<g class="still" fill="{FIELD if w == "sanjai" else SKY_INK}" style="{pop}">'
                         f'{pixword(w, wx + col * U, wy + k * PITCH * U)}</g>')
            col += wordw(w) + SPACE
    bub = track((0, "opacity:0;transform:scale(.25)"),
                (T_BUB, f"opacity:0;transform:scale(.25);{POP}"),
                (T_BUB + .36, "opacity:1;transform:scale(1)"),
                (T_OUT, f"opacity:1;transform:scale(1);{AWAY}"),
                (T_OUT + .22, "opacity:0;transform:scale(.25)"),
                (CYCLE, "opacity:0;transform:scale(.25)"))
    b.append(f'<g style="transform-origin:{bx + 2 * U}px {by + tip_row * U}px;{bub}" shape-rendering="crispEdges">'
             f'<g fill="{SKY_INK}" fill-opacity=".45">{rects(fill | edge, bx, by + U)}</g>'
             f'{rects(fill, bx, by, WHITE)}{rects(edge, bx, by, SKY_INK)}{"".join(words)}</g>')
    b.append(f'<path d="{frame}" fill="none" stroke="{theme["bezel"]}" stroke-width="3" shape-rendering="crispEdges"/>')

    # the panel: one number, this month's contributions, and nothing else
    rx = sx + sw + 34
    b.append(f'<text class="k" x="{rx}" y="104">CONTRIBUTIONS</text>')
    b.append(f'<text class="num" x="{rx}" y="160">{st["month"]:,}</text>')
    b.append(f'<text class="u" x="{rx}" y="182">THIS MONTH</text>')
    b.append(f'<text class="cap" x="{rx}" y="{sy + sh - 34}">it fishes for bugs</text>')
    b.append(f'<text class="cap" x="{rx}" y="{sy + sh - 12}">no bugs, it naps</text>')

    title = (f"a tiny pixel penguin naps in the snow until a fish drops in, pops up and gulps the next one, says hi, "
             f"i'm sanjai, then flaps while a little crab waves for kernel in rust. it hops, blinks and ducks back "
             f"for a nap, next to my contribution count for this month")
    keyframes = "".join(f"@keyframes {name}{{{body}}}" for body, name in kf.items())
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" '
            f'viewBox="0 0 {W} {H}" role="img" aria-label="{title}"><title>{title}</title>'
            f'<style>{css}{keyframes}</style>{"".join(b)}</svg>')


if __name__ == "__main__":
    st = {"month": month_total()}
    for name, theme in THEMES.items():
        with open(os.path.join(HERE, f"pet-{name}.svg"), "w", encoding="utf-8") as f:
            f.write(draw(theme, st))
    print(f"drew pet-light.svg and pet-dark.svg: {st['month']:,} contributions this month")
