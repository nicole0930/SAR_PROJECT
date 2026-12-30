"""Figures use the same image palette and plotting dependencies as the starter."""
import numpy as np
from PIL import Image, ImageDraw
from gnss_lab import color, font, TARGETS

NAVY, TEAL, RUST, MUTED = "#15354c", "#007976", "#be5021", "#435f76"
WIDTH = 1320


def label(pen, x, y, value, size=20, fill=NAVY, bold=False, anchor="mm"):
    pen.text((x, y), str(value), font=font(size, bold), fill=fill, anchor=anchor)


def chart(pen, left, top, title, ticks, values, series, xlabel="X (m)", threshold=None):
    w, h = 534, 244
    label(pen, left, top-37, title, 25, bold=True, anchor="lm")
    xmin, xmax = ticks[0], ticks[-1]

    def xy(u, v):
        return (round(left + w*(u-xmin)/(xmax-xmin)), round(top+h*(1-v)))

    for v in [0, .25, .5, .75, 1]:
        a, b = xy(xmin, v)
        pen.line((a, b, a+w, b), fill="#c4d2dc", width=1)
        label(pen, a-12, b, f"{v:g}", 19, MUTED, anchor="rm")
    for u in ticks:
        a, b = xy(u, 0)
        label(pen, a, b+21, u, 19, MUTED)
    label(pen, left+w/2, top+h+54, xlabel, 20, bold=True)
    if threshold is not None:
        b = xy(0, threshold)[1]
        for k in range(left, left+w, 17):
            pen.line((k, b, k+9, b), fill=MUTED, width=2)
    for data, shade, style in series:
        pts = [xy(u, v) for u, v in zip(values, data)]
        if style == "rings":
            for a, b in pts[::4]:
                pen.ellipse((a-5, b-5, a+5, b+5), fill="white", outline=shade, width=3)
        else:
            pen.line(pts, fill=shade, width=2 if style == "fine" else 4, joint="curve")
    return xy


def plot_correlations(out, lag, auto, cross):
    page = Image.new("RGB", (WIDTH, 470), "white")
    pen = ImageDraw.Draw(page)
    label(pen, 34, 32, "Correlation magnitude relative to the PRN 1 autocorrelation peak",
          24, bold=True, anchor="lm")
    for i, (curve, title, shade) in enumerate([
            (auto, "PRN 1  /  PRN 1", TEAL), (cross, "PRN 1  /  PRN 2", RUST)]):
        pos = chart(pen, 91 + i*656, 134, title, [-1022, -500, 0, 500, 1022],
                    lag, [(abs(curve), shade, "fine")], xlabel="Lag (chips)")
        j = np.argmax(abs(curve))
        a, b = pos(lag[j], abs(curve[j]))
        pen.ellipse((a-5, b-5, a+5, b+5), fill=shade)
        v = b+49 if i == 0 else b-65
        pen.line((a, b, a+22, v), fill=shade, width=2)
        label(pen, a+30, v, f"{lag[j]:d}   /   {abs(curve[j]):.4f}", 20, shade, True, "lm")
    page.save(out/"correlations.png")


def plot_profiles(out, x, ref, p4, p2):
    page = Image.new("RGB", (WIDTH, 485), "white")
    pen = ImageDraw.Draw(page)
    label(pen, 36, 31, "Airborne backward  |  Y = 0 m  |  Unit peak per profile",
          24, bold=True, anchor="lm")
    for i, (title, other, style) in enumerate([
            ("4 s  /  stored samples (rings)", ref, "rings"),
            ("4 s  /  2 s aperture", p2, "line")]):
        left = 91 + 656*i
        chart(pen, left, 145, title, [-500, -250, 0, 250, 500], x,
              [(p4, TEAL, "line"), (other, RUST, style)])
        label(pen, left+465, 106, "4 s", 21, TEAL, True, "rm")
        label(pen, left+534, 106, "Ref" if not i else "2 s", 21, RUST, True, "rm")
    page.save(out/"aperture.png")


def plot_geometry(out, ground, u, horizontal, diagonal, threshold):
    page = Image.new("RGB", (WIDTH, 1190), "white")
    pen = ImageDraw.Draw(page)
    label(pen, 36, 28, "Ground receiver    /    circles mark the five true positions",
          25, bold=True, anchor="lm")
    stripe = np.linspace(0, 1, 262)[None, :].repeat(19, axis=0)
    page.paste(Image.fromarray(color(stripe)), (970, 19))
    label(pen, 952, 28, "0", 18)
    label(pen, 1250, 28, "1", 18)
    for i, (values, title, shade) in enumerate([
            (ground[0], "Backward", TEAL), (ground[1], "Forward", RUST)]):
        left, top, size = 91 + i*656, 109, 534
        label(pen, left, 79, title, 26, shade, True, "lm")
        # Matrix Y increases with row number; the display puts positive Y at the top.
        panel = Image.fromarray(color(values[::-1])).resize((size, size), Image.Resampling.NEAREST)
        page.paste(panel, (left, top))
        def point(x, y):
            return left+round((x+500)*(size-1)/1000), top+round((500-y)*(size-1)/1000)
        for tick in (-500, -250, 0, 250, 500):
            a, b = point(tick, tick)
            label(pen, a, top+size+19, tick, 18, MUTED)
            label(pen, left-9, b, tick, 18, MUTED, anchor="rm")
        label(pen, left+size-1, 79, "Y (m) up", 18, MUTED, anchor="rm")
        label(pen, left+size/2, top+size+48, "X (m)", 19, bold=True)
        for tx, ty in TARGETS:
            a, b = point(tx, ty)
            for r, c in [(15, NAVY), (13, "white")]:
                pen.ellipse((a-r, b-r, a+r, b+r), outline=c, width=2)
    label(pen, 36, 742, "Amplitude relative to each map peak", 22, NAVY, True, "lm")
    for offset, text, shade in [(585, "Backward", TEAL), (832, "Forward", RUST), (1064, "-3 dB", MUTED)]:
        if shade == MUTED:
            for start in range(offset, offset+55, 17):
                pen.line((start,742,start+9,742), fill=shade, width=2)
        else:
            pen.line((offset,742,offset+60,742), fill=shade, width=4)
        label(pen, offset+75, 742, text, 21, shade, True, "lm")
    for i, (label_text, traces) in enumerate([
            ("Horizontal cut   /   Y = 0", horizontal), ("Diagonal cut   /   Y = -X", diagonal)]):
        chart(pen, 91+i*656, 854, label_text, [-100,-50,0,50,100], u,
              [(traces[0],TEAL,"line"),(traces[1],RUST,"line")], threshold=threshold)
    page.save(out/"ground.png")
