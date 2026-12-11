import math
from PIL import Image, ImageDraw
GOLD, RED, GREEN, BLACK, BEIGE = (255,199,41), (171,61,62), (30,107,58), (35,31,32), (253,248,236)

# ---- kente band: alternating warp blocks (horizontal stripes) and weft blocks (vertical bars)
W, H, S = 4000, 160, 4           # 13.33in x 0.53in band
img = Image.new("RGB", (W, H), GOLD); d = ImageDraw.Draw(img)
bw = 160
for i, x in enumerate(range(0, W, bw)):
    if i % 2 == 0:   # horizontal stripes block
        pal = [GOLD, BLACK, GREEN, GOLD, RED, GOLD, BLACK, GREEN] if i % 4 == 0 else [RED, GOLD, BLACK, RED, GREEN, RED, GOLD, BLACK]
        sh = H / len(pal)
        for j, c in enumerate(pal):
            d.rectangle([x, j*sh, x+bw, (j+1)*sh], fill=c)
    else:            # checker of small vertical bars
        cols = [GREEN, GOLD, RED, GOLD] if i % 4 == 1 else [BLACK, GOLD, GREEN, GOLD]
        cw = bw / 8
        for k in range(8):
            for r in range(4):
                c = cols[(k + r) % 4]
                d.rectangle([x + k*cw, r*H/4, x + (k+1)*cw, (r+1)*H/4], fill=c)
    d.line([x, 0, x, H], fill=BLACK, width=S)
d.rectangle([0, 0, W, 10], fill=BLACK); d.rectangle([0, H-10, W, H], fill=BLACK)
img.save("kente.png")

# ---- Sankofa heart (Adinkra): heart outline whose top lobes curl into spirals, two curls at the tip
N = 1200; im = Image.new("RGBA", (N, N), (0,0,0,0)); g = ImageDraw.Draw(im)
def stroke(pts, w):
    dense = []
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        n = max(1, int(math.hypot(x1-x0, y1-y0) / 2))
        dense += [(x0 + (x1-x0)*k/n, y0 + (y1-y0)*k/n) for k in range(n)]
    for p in dense + [pts[-1]]:
        g.ellipse([p[0]-w/2, p[1]-w/2, p[0]+w/2, p[1]+w/2], fill=RED)
cx = N/2; w = 70
# outer heart: from top centre dip, round each lobe, down to the tip
def heart(t):  # classic heart curve, t in [0, 2pi]
    x = 16*math.sin(t)**3
    y = 13*math.cos(t) - 5*math.cos(2*t) - 2*math.cos(3*t) - math.cos(4*t)
    return cx + x*30, 560 - y*30
for side in (1, -1):
    ts = [i/200*math.pi for i in range(0, 201)]
    pts = [heart(side*t) for t in ts]          # top dip -> lobe -> tip
    stroke(pts, w)
    # inner spiral curling from the top dip into the lobe
    sx, sy = cx + side*175, 430
    sp = []
    for i in range(0, 260):
        a = math.pi + side*(-i/40)              # turn inward
        r = 150 * (1 - i/300)
        sp.append((sx + side*r*math.cos(a)*-1, sy + r*math.sin(a)*-1))
    stroke(sp, 52)
    # small curl at the tip
    tx, ty = heart(math.pi)
    cp = [(tx + side*(70 + 60*math.cos(a)), ty + 90 + 60*math.sin(a)) for a in [math.pi - side*0 + side*k/30 for k in range(0, 150)]]
    cp = [(tx + side*(80 - 80*math.cos(k/30)), ty + 10 + 80*math.sin(k/30)) for k in range(0, 140)]
    stroke(cp, 44)
im.crop(im.getbbox()).resize((600, int(600*im.crop(im.getbbox()).height/im.crop(im.getbbox()).width)), Image.LANCZOS).save("sankofa.png")
