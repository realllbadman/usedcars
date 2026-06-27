#!/usr/bin/env python3
"""
Generate themed SVG placeholder artwork for the catalog.

Produces:
  • car-{body}-{color}.svg   (side-profile silhouette per body type & color)
  • interior.svg, dashboard.svg, wheel.svg  (shared gallery detail shots)
  • logo.svg, placeholder.svg

Run once:  python3 generate_placeholders.py
Re-run any time to regenerate. Output lands next to this script.
"""
import os

OUT = os.path.dirname(os.path.abspath(__file__))

W, H = 800, 460
BOTTOM = 330  # car body bottom edge

# Color palette: (body, shade, glass)
COLORS = {
    "white":  ("#eef0f2", "#d6dbe1", "#b3c4d6"),
    "silver": ("#c3c8d0", "#a3aab4", "#aebfd2"),
    "black":  ("#2c3038", "#1b1e23", "#54627a"),
    "gray":   ("#6c7480", "#545b66", "#9fb4cc"),
    "blue":   ("#2f5fae", "#234b8c", "#a9c2e6"),
    "red":    ("#c8102e", "#9f0d24", "#e7b6bf"),
}

# Geometry per body type:
#   outline: closed polygon points (top profile + bottom edge)
#   glass:   list of window polygons
#   wheels:  (rear_cx, front_cx, radius)
#   bed:     optional (x0,x1,y0,y1) inner bed rect for trucks
GEO = {
    "sedan": dict(
        outline=[(110,330),(110,300),(118,262),(180,250),(300,248),(345,172),
                 (515,170),(560,250),(688,258),(694,300),(694,330)],
        glass=[[(330,248),(352,184),(430,182),(430,248)],
               [(442,248),(442,182),(508,184),(548,248)]],
        wheels=(232,572,52),
    ),
    "coupe": dict(
        outline=[(112,330),(112,302),(124,266),(190,252),(320,250),(372,178),
                 (500,178),(560,252),(690,260),(694,302),(694,330)],
        glass=[[(356,250),(384,192),(486,192),(540,250)]],
        wheels=(238,576,54),
    ),
    "suv": dict(
        outline=[(108,330),(108,300),(114,246),(170,234),(300,230),(326,152),
                 (588,152),(606,232),(690,240),(694,300),(694,330)],
        glass=[[(322,230),(346,166),(452,164),(452,230)],
               [(462,230),(462,164),(578,166),(596,230)]],
        wheels=(222,590,56),
    ),
    "truck": dict(
        outline=[(110,330),(110,302),(116,252),(168,240),(256,236),(282,160),
                 (400,160),(426,236),(694,236),(694,330)],
        glass=[[(300,234),(322,172),(392,172),(410,234)]],
        wheels=(230,600,54),
        bed=(434,690,236,252),
    ),
    "hatchback": dict(
        outline=[(140,330),(140,300),(148,260),(200,248),(316,246),(352,168),
                 (498,170),(536,250),(660,256),(664,300),(664,330)],
        glass=[[(338,246),(360,182),(430,180),(430,246)],
               [(442,246),(442,180),(500,182),(528,246)]],
        wheels=(250,558,50),
    ),
    "van": dict(
        outline=[(110,330),(110,300),(114,250),(150,244),(196,152),(232,142),
                 (640,142),(660,250),(694,256),(694,300),(694,330)],
        glass=[[(206,212),(220,158),(254,156),(254,212)],
               [(264,212),(264,156),(420,156),(420,212)],
               [(430,212),(430,156),(560,158),(566,212)]],
        wheels=(218,592,54),
    ),
}


def pts(points):
    return " ".join(f"{x},{y}" for x, y in points)


def car_svg(body, color):
    g = GEO[body]
    body_c, shade_c, glass_c = COLORS[color]
    rear_cx, front_cx, R = g["wheels"]
    wheel_cy = BOTTOM - 4
    stroke = "#000000" if color != "black" else "#0d0f12"

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" role="img" aria-label="{body} vehicle">',
        '<defs>',
        '  <linearGradient id="bg" x1="0" y1="0" x2="0" y2="1">',
        '    <stop offset="0" stop-color="#f7f8fa"/><stop offset="1" stop-color="#e7eaf0"/>',
        '  </linearGradient>',
        f'  <linearGradient id="body" x1="0" y1="0" x2="0" y2="1">',
        f'    <stop offset="0" stop-color="{body_c}"/><stop offset="1" stop-color="{shade_c}"/>',
        '  </linearGradient>',
        '</defs>',
        f'<rect width="{W}" height="{H}" fill="url(#bg)"/>',
        f'<ellipse cx="400" cy="392" rx="312" ry="20" fill="rgba(20,24,30,0.16)"/>',
        # body
        f'<polygon points="{pts(g["outline"])}" fill="url(#body)" stroke="{stroke}" '
        f'stroke-opacity="0.18" stroke-width="2" stroke-linejoin="round"/>',
        # rocker shade
        f'<rect x="{g["outline"][0][0]+6}" y="312" width="{g["outline"][-2][0]-g["outline"][0][0]-10}" '
        f'height="18" fill="{shade_c}" opacity="0.5"/>',
    ]

    # truck bed inner
    if g.get("bed"):
        x0, x1, y0, y1 = g["bed"]
        parts.append(f'<rect x="{x0}" y="{y0}" width="{x1-x0}" height="{y1-y0+14}" '
                     f'fill="{shade_c}" opacity="0.6"/>')

    # glass
    for win in g["glass"]:
        parts.append(f'<polygon points="{pts(win)}" fill="{glass_c}" opacity="0.9"/>')

    # door seam + handle
    mid = (rear_cx + front_cx) // 2
    parts.append(f'<line x1="{mid}" y1="252" x2="{mid}" y2="320" stroke="{shade_c}" stroke-width="2" opacity="0.7"/>')
    parts.append(f'<rect x="{mid-22}" y="262" width="18" height="5" rx="2.5" fill="{shade_c}" opacity="0.8"/>')

    # lights
    parts.append(f'<rect x="{g["outline"][1][0]+2}" y="276" width="16" height="14" rx="3" fill="#fff4d6" opacity="0.95"/>')
    parts.append(f'<rect x="{g["outline"][-3][0]-18}" y="276" width="16" height="14" rx="3" fill="#e23" opacity="0.85"/>')

    # wheels
    for cx in (rear_cx, front_cx):
        parts.append(
            f'<circle cx="{cx}" cy="{wheel_cy}" r="{R}" fill="#15181c"/>'
            f'<circle cx="{cx}" cy="{wheel_cy}" r="{R-12}" fill="#23272e"/>'
            f'<circle cx="{cx}" cy="{wheel_cy}" r="{R-22}" fill="#c9ced6"/>'
            f'<circle cx="{cx}" cy="{wheel_cy}" r="6" fill="#8b9099"/>'
        )
        # simple spokes
        for ang in range(0, 360, 72):
            import math
            rad = math.radians(ang)
            x2 = cx + (R-24) * math.cos(rad)
            y2 = wheel_cy + (R-24) * math.sin(rad)
            parts.append(f'<line x1="{cx}" y1="{wheel_cy}" x2="{x2:.0f}" y2="{y2:.0f}" stroke="#aab0ba" stroke-width="4"/>')

    parts.append('</svg>')
    return "\n".join(parts)


def interior_svg():
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" role="img" aria-label="Interior">
<rect width="{W}" height="{H}" fill="#20232a"/>
<rect y="300" width="{W}" height="160" fill="#171a20"/>
<!-- seats -->
<g fill="#2c3138" stroke="#3a414b" stroke-width="2">
  <rect x="120" y="170" width="200" height="210" rx="26"/>
  <rect x="140" y="120" width="160" height="120" rx="26"/>
  <rect x="470" y="170" width="200" height="210" rx="26"/>
  <rect x="490" y="120" width="160" height="120" rx="26"/>
</g>
<g fill="#3a414b">
  <rect x="150" y="150" width="140" height="14" rx="7"/>
  <rect x="500" y="150" width="140" height="14" rx="7"/>
</g>
<!-- center console -->
<rect x="350" y="210" width="90" height="180" rx="16" fill="#262b32"/>
<rect x="372" y="236" width="46" height="64" rx="8" fill="#11151b"/>
<circle cx="395" cy="340" r="14" fill="#c8102e"/>
<text x="400" y="430" font-family="Oswald, Arial" font-size="22" fill="#5b626d" text-anchor="middle" letter-spacing="3">INTERIOR</text>
</svg>'''


def dashboard_svg():
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" role="img" aria-label="Dashboard">
<rect width="{W}" height="{H}" fill="#1c1f25"/>
<rect y="250" width="{W}" height="210" fill="#15181d"/>
<!-- dash top -->
<path d="M0 250 Q 400 200 800 250 L 800 300 L 0 300 Z" fill="#262b32"/>
<!-- steering wheel -->
<g transform="translate(220,300)">
  <circle r="92" fill="none" stroke="#2c3138" stroke-width="26"/>
  <circle r="34" fill="#22262d"/>
  <rect x="-78" y="-10" width="156" height="20" rx="10" fill="#2c3138"/>
  <rect x="-10" y="-78" width="20" height="78" rx="10" fill="#2c3138"/>
  <circle r="10" fill="#c8102e"/>
</g>
<!-- gauges -->
<g transform="translate(220,300)" fill="none" stroke="#3a414b" stroke-width="4">
  <circle r="60" stroke="#11151b" stroke-width="2"/>
</g>
<!-- infotainment -->
<rect x="440" y="236" width="220" height="128" rx="12" fill="#0e1216" stroke="#2c3138" stroke-width="3"/>
<rect x="460" y="256" width="180" height="64" rx="6" fill="#16324d"/>
<circle cx="500" cy="338" r="9" fill="#c8102e"/>
<circle cx="540" cy="338" r="9" fill="#3a414b"/>
<circle cx="580" cy="338" r="9" fill="#3a414b"/>
<text x="400" y="438" font-family="Oswald, Arial" font-size="22" fill="#5b626d" text-anchor="middle" letter-spacing="3">DASHBOARD</text>
</svg>'''


def wheel_svg():
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" role="img" aria-label="Wheel">
<defs><linearGradient id="bg" x1="0" y1="0" x2="0" y2="1">
<stop offset="0" stop-color="#f7f8fa"/><stop offset="1" stop-color="#e7eaf0"/></linearGradient></defs>
<rect width="{W}" height="{H}" fill="url(#bg)"/>
<g transform="translate(400,230)">
  <circle r="190" fill="#15181c"/>
  <circle r="150" fill="#22262d"/>
  <circle r="120" fill="#c9ced6"/>
  <circle r="34" fill="#8b9099"/>
  <circle r="14" fill="#5b626d"/>
  {''.join(f'<g transform="rotate({a})"><path d="M0 -26 L 22 -110 L -22 -110 Z" fill="#aab0ba"/></g>' for a in range(0,360,36))}
  <g fill="#6b7280">{''.join(f'<circle cx="{int(46*__import__("math").cos(__import__("math").radians(a)))}" cy="{int(46*__import__("math").sin(__import__("math").radians(a)))}" r="6"/>' for a in range(0,360,72))}</g>
</g>
<text x="400" y="430" font-family="Oswald, Arial" font-size="22" fill="#8a909b" text-anchor="middle" letter-spacing="3">ALLOY WHEEL</text>
</svg>'''


def placeholder_svg():
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" role="img" aria-label="No image">
<rect width="{W}" height="{H}" fill="#e7eaf0"/>
<g transform="translate(400,210)" fill="none" stroke="#aab0ba" stroke-width="10" stroke-linejoin="round" stroke-linecap="round">
  <path d="M-150 40 L -120 -30 Q -110 -55 -80 -58 L 80 -58 Q 110 -55 130 -25 L 150 40 L 150 70 L -150 70 Z"/>
  <circle cx="-92" cy="70" r="34" fill="#e7eaf0"/>
  <circle cx="96" cy="70" r="34" fill="#e7eaf0"/>
</g>
<text x="400" y="350" font-family="Oswald, Arial" font-size="30" fill="#9aa0ab" text-anchor="middle" letter-spacing="4">IMAGE COMING SOON</text>
</svg>'''


def logo_svg():
    return '''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64" role="img" aria-label="Logo">
<rect x="4" y="4" width="56" height="56" rx="14" fill="#16181d"/>
<rect x="4" y="4" width="56" height="56" rx="14" fill="none" stroke="#c8102e" stroke-width="3"/>
<g transform="translate(32,33)" fill="none" stroke="#ffffff" stroke-width="3.4" stroke-linejoin="round" stroke-linecap="round">
  <path d="M-18 6 L -13 -6 Q -11 -10 -6 -10 L 8 -10 Q 13 -10 16 -4 L 19 6 L 19 12 L -18 12 Z"/>
</g>
<circle cx="22" cy="45" r="5.4" fill="#c8102e"/>
<circle cx="42" cy="45" r="5.4" fill="#c8102e"/>
</svg>'''


def write(name, content):
    with open(os.path.join(OUT, name), "w") as f:
        f.write(content)


def main():
    n = 0
    for body in GEO:
        for color in COLORS:
            write(f"car-{body}-{color}.svg", car_svg(body, color))
            n += 1
    write("interior.svg", interior_svg())
    write("dashboard.svg", dashboard_svg())
    write("wheel.svg", wheel_svg())
    write("placeholder.svg", placeholder_svg())
    write("logo.svg", logo_svg())
    n += 5
    print(f"Generated {n} SVG assets in {OUT}")


if __name__ == "__main__":
    main()
