#!/usr/bin/env python3
"""Writes LightKey's logo files from one drawing of the mark.

The mark is a lit doorway: a round stone arch with a copper keystone (its keyhole cut
through), a ledge where the arch springs, a base under each pier, warm light inside
and a teal threshold. The gaps between the stones and the keyhole are real gaps, so the
mark sits on any ground. Below about 48px the simple version is used: the same outline,
without joints or keyhole.

Writes:
  new-logos/lightkey-mark.svg         full mark, light colours
  new-logos/lightkey-mark-dark.svg    full mark, for dark grounds
  new-logos/lightkey-mark-small.svg   simple version, light colours
  new-logos/lk_icon_48.svg, lk_icon_64.svg, lk_circle_300.svg, lk_full_text_300.svg
  favicon.svg                         simple version on a parchment tile
Then run: node scripts/build-brand-images.js  (the PNG favicons and og-image.png)

Needs fontTools and brotli (pip install fonttools brotli) for the wordmark outlines.
The site pages carry their own copies of these drawings: when the mark changes, change
them too (index.html, 404.html, position/, js/components.js, the pathways' printed
header, and GlassCase's index.html and js/components.js)."""
import math, os
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VIEWBOX = '6 5 88 88'
LIGHT = dict(stone='#8B7355', dark='#5C4D3A', key='#9A5530', teal='#3D7A8A', glow='#F1D4AE', reveal='#6F5B44')
DARK = dict(stone='#C2AE92', dark='#8E7A60', key='#DCA47C', teal='#8FC6D3', glow='#F0C98F', reveal='#A8916F')
CX, CY, RI, RE, GAP = 50, 46, 21, 32, 1.6

def P(deg, r):
    a = math.radians(deg)
    return CX + r * math.cos(a), CY - r * math.sin(a)
def f(x): return f'{x:.2f}'.rstrip('0').rstrip('.')
def pt(p): return f'{f(p[0])} {f(p[1])}'
def sector(hi, lo, ri=RI, re=RE):
    di, do = math.degrees(GAP / 2 / ri), math.degrees(GAP / 2 / re)
    return f'M{pt(P(hi - do, re))} A{re} {re} 0 0 1 {pt(P(lo + do, re))} L{pt(P(lo + di, ri))} A{ri} {ri} 0 0 0 {pt(P(hi - di, ri))}Z'
def keyhole(cx, cy, r=2.6, w=2.1, bottom=None):
    bottom = bottom or cy + 6.5
    hw = w / 2; dy = math.sqrt(r * r - hw * hw)
    return f'M{f(cx - hw)} {f(cy + dy)} A{r} {r} 0 1 1 {f(cx + hw)} {f(cy + dy)} V{f(bottom - hw)} A{hw} {hw} 0 0 1 {f(cx - hw)} {f(bottom - hw)}Z'

def parts(small=False):
    out = []
    if small:
        ri, re = 19, 33
        out.append(('glow', f'M{CX - ri} 85V{CY}A{ri} {ri} 0 0 1 {CX + ri} {CY}V85Z'))
        out.append(('stone', f'M{CX - re} 83V{CY}A{re} {re} 0 0 1 {CX + re} {CY}V83H{CX + ri}V{CY}A{ri} {ri} 0 0 0 {CX - ri} {CY}V83Z'))
        out.append(('dark', 'M14.5 83a2 2 0 0 1 2-2h13a2 2 0 0 1 2 2v4a2 2 0 0 1-2 2h-13a2 2 0 0 1-2-2zM68.5 83a2 2 0 0 1 2-2h13a2 2 0 0 1 2 2v4a2 2 0 0 1-2 2h-13a2 2 0 0 1-2-2z'))
        out.append(('teal', 'M37.5 84h25a2.5 2.5 0 0 1 0 5h-25a2.5 2.5 0 0 1 0-5z'))
        a, rin, rout = 15, 15, 37
        out.append(('key', 'M' + ' L'.join(pt(P(d, r)) for d, r in ((90 + a, rin), (90 + a, rout), (90 - a, rout), (90 - a, rin))) + 'Z'))
        return out
    out.append(('glow', f'M{CX - RI} 85V{CY}A{RI} {RI} 0 0 1 {CX + RI} {CY}V85Z'))
    r2 = RI - 3
    out.append(('reveal', f'M{CX - RI} 82V{CY}A{RI} {RI} 0 0 1 {CX + RI} {CY}V82H{CX + r2}V{CY}A{r2} {r2} 0 0 0 {CX - r2} {CY}V82Z'))
    stones = [sector(hi, lo) for hi, lo in ((180, 154), (154, 128), (128, 103.5), (76.5, 52), (52, 26), (26, 0))]
    g = GAP / 2
    for x0, x1 in ((CX - RE, CX - RI), (CX + RI, CX + RE)):
        for y0, y1 in ((49.5, 59 - g), (59 + g, 71 - g), (71 + g, 83)):
            stones.append(f'M{f(x0)} {f(y0)}H{f(x1)}V{f(y1)}H{f(x0)}Z')
    out.append(('stone', ''.join(stones)))
    out.append(('dark', 'M16.5 45h14a1 1 0 0 1 1 1v2.5a1 1 0 0 1-1 1h-14a1 1 0 0 1-1-1v-2.5a1 1 0 0 1 1-1z'
                        'M69.5 45h14a1 1 0 0 1 1 1v2.5a1 1 0 0 1-1 1h-14a1 1 0 0 1-1-1v-2.5a1 1 0 0 1 1-1z'
                        'M17 82h13a1.5 1.5 0 0 1 1.5 1.5v4a1.5 1.5 0 0 1-1.5 1.5h-13a1.5 1.5 0 0 1-1.5-1.5v-4a1.5 1.5 0 0 1 1.5-1.5z'
                        'M70 82h13a1.5 1.5 0 0 1 1.5 1.5v4a1.5 1.5 0 0 1-1.5 1.5h-13a1.5 1.5 0 0 1-1.5-1.5v-4a1.5 1.5 0 0 1 1.5-1.5z'))
    out.append(('teal', 'M34 85h32a2 2 0 0 1 0 4h-32a2 2 0 0 1 0-4z'))
    a, rin, rout = 12.5, 17.5, 37
    stone = 'M' + ' L'.join(pt(P(d, r)) for d, r in ((90 + a, rin), (90 + a, rout), (90 - a, rout), (90 - a, rin))) + 'Z'
    out.append(('key', stone + keyhole(CX, CY - 29.5, bottom=CY - 23)))
    return out

def paths(small=False, palette=LIGHT, indent='  '):
    return '\n'.join(f'{indent}<path d="{d}" fill="{palette[role]}"' + (' fill-rule="evenodd"' if role == 'key' and not small else '') + '/>'
                     for role, d in parts(small))

def wordmark(text_parts, size, tracking=-0.03):
    """Outlines of the wordmark in Bricolage Grotesque Bold: [(text, colour)] -> (svg, width)."""
    from fontTools.ttLib import TTFont
    from fontTools.varLib.instancer import instantiateVariableFont
    from fontTools.pens.svgPathPen import SVGPathPen
    from fontTools.pens.transformPen import TransformPen
    font = instantiateVariableFont(TTFont(os.path.join(ROOT, 'fonts/bricolage-grotesque-latin-opsz-normal.woff2')), {'opsz': 96, 'wght': 700})
    cmap, glyphs, hmtx = font.getBestCmap(), font.getGlyphSet(), font['hmtx']
    s = size / font['head'].unitsPerEm
    x, out = 0, []
    for text, colour in text_parts:
        d = ''
        for ch in text:
            name = cmap[ord(ch)]
            pen = SVGPathPen(glyphs)
            glyphs[name].draw(TransformPen(pen, (s, 0, 0, -s, x, 0)))
            d += pen.getCommands()
            x += hmtx[name][0] * s + tracking * size
        out.append(f'<path d="{d}" fill="{colour}"/>')
    return ''.join(out), x - tracking * size

def write(rel, text):
    with open(os.path.join(ROOT, rel), 'w') as fh: fh.write(text)

TITLE = '<title>LightKey</title>'
def mark_file(small, palette, desc):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{VIEWBOX}" width="512" height="512" role="img" aria-label="LightKey">\n'
            f'  {TITLE}\n  <desc>{desc}</desc>\n{paths(small, palette)}\n</svg>\n')

if __name__ == '__main__':
    DESC = 'A stone archway with a copper keystone and keyhole, warm light inside, and a teal threshold to step over'
    write('new-logos/lightkey-mark.svg', mark_file(False, LIGHT, DESC))
    write('new-logos/lightkey-mark-dark.svg', mark_file(False, DARK, DESC + ', in the colours for dark grounds'))
    write('new-logos/lightkey-mark-small.svg', mark_file(True, LIGHT, DESC + ', drawn simply for small sizes'))
    nested = lambda x, y, w, small: f'  <svg x="{x}" y="{y}" width="{w}" height="{w}" viewBox="{VIEWBOX}">\n{paths(small, LIGHT, "    ")}\n  </svg>'
    write('favicon.svg', f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512" width="512" height="512">\n'
                         f'  <rect width="512" height="512" rx="96" fill="#F5F0E8"/>\n{nested(36, 36, 440, True)}\n</svg>\n')
    for size, small in ((48, True), (64, True)):
        pad = size * 0.06
        write(f'new-logos/lk_icon_{size}.svg', f'<svg xmlns="http://www.w3.org/2000/svg" width="{size}" height="{size}" viewBox="0 0 {size} {size}" role="img" aria-label="LightKey">\n'
                                              f'  {TITLE}\n  <rect width="{size}" height="{size}" fill="#F5F0E8"/>\n{nested(f(pad), f(pad), f(size - 2 * pad), small)}\n</svg>\n')
    write('new-logos/lk_circle_300.svg', '<svg xmlns="http://www.w3.org/2000/svg" width="300" height="300" viewBox="0 0 300 300" role="img" aria-label="LightKey">\n'
                                         f'  {TITLE}\n  <circle cx="150" cy="150" r="150" fill="#F5F0E8"/>\n{nested(45, 42, 210, False)}\n</svg>\n')
    wm, w = wordmark([('Light', '#2A2118'), ('Key', '#9A5530')], 62)
    write('new-logos/lk_full_text_300.svg', '<svg xmlns="http://www.w3.org/2000/svg" width="300" height="300" viewBox="0 0 300 300" role="img" aria-label="LightKey">\n'
                                            f'  {TITLE}\n  <circle cx="150" cy="150" r="150" fill="#F5F0E8"/>\n{nested(95, 38, 110, False)}\n'
                                            f'  <g transform="translate({f(150 - w / 2)} 214)">{wm}</g>\n</svg>\n')
    print('Wrote the mark files, favicon.svg and new-logos/.')
