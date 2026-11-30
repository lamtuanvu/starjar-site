"""Builds the site's fonts and images from the app repository (lamtuanvu/starjar).
The output is committed, so GitHub Pages serves it as is; run this only when
the fonts, brand or screenshots change.

    python3 -m venv /tmp/sj && /tmp/sj/bin/pip install fonttools brotli pillow
    /tmp/sj/bin/python tools/build.py <starjar-checkout> <screenshots-dir>

<screenshots-dir> holds the raw App Store screenshots from the app's
tool/screenshots.sh: iphone-6.9/*.png and, optionally, ipad-13/*.png.

Writes:
  assets/fonts/baloo2-800.woff2, assets/fonts/nunito.woff2  (Latin subset)
  assets/img/<shot>-<width>.{avif,webp,png}
  assets/brand/*, favicon.ico, apple-touch-icon.png, social-card.png
"""
import io
import os
import shutil
import sys

from fontTools import subset
from fontTools.ttLib import TTFont
from fontTools.varLib import instancer
from PIL import Image

SITE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ASSETS = os.path.join(SITE, 'assets')

# Latin, Latin-1 and the punctuation the copy uses (curly quotes, dashes,
# middle dot, bullet, ellipsis, arrows).
UNICODES = 'U+0000-00FF,U+0131,U+0152-0153,U+02C6,U+02DA,U+02DC,U+2013-2014,U+2018-201E,U+2022,U+2026,U+2032-2033,U+2039-203A,U+20AC,U+2190-2193,U+2212'

# name -> widths to publish. Phones show at most ~300 CSS px; 2x for retina.
IPHONE = ['01-parent-today', '02-kid-home', '03-kid-shop', '04-kid-done', '05-gifts', '06-new-chore']
IPHONE_WIDTHS = [300, 600]
IPAD = ['01-parent-today']
IPAD_WIDTHS = [480, 960]


def build_font(src, dst, axes):
    """Subset the variable font to Latin first, then pin or narrow its
    weight axis, then write WOFF2."""
    font = TTFont(src)
    opts = subset.Options()
    opts.layout_features = ['kern', 'liga', 'calt', 'ccmp', 'locl', 'mark', 'mkmk']
    opts.name_IDs = ['*']
    opts.notdef_outline = True
    sub = subset.Subsetter(opts)
    sub.populate(unicodes=subset.parse_unicodes(UNICODES))
    sub.subset(font)
    buf = io.BytesIO()
    font.save(buf)
    buf.seek(0)
    font = instancer.instantiateVariableFont(TTFont(buf), axes)
    font.flavor = 'woff2'
    font.save(dst)
    print(f'{os.path.relpath(dst, SITE)}  {os.path.getsize(dst) // 1024} KB')


def build_images(src_dir, names, widths, prefix):
    out = os.path.join(ASSETS, 'img')
    os.makedirs(out, exist_ok=True)
    for name in names:
        path = os.path.join(src_dir, f'{name}.png')
        if not os.path.exists(path):
            sys.exit(f'missing screenshot {path}')
        raw = Image.open(path).convert('RGB')
        for w in widths:
            h = round(raw.height * w / raw.width)
            img = raw.resize((w, h), Image.LANCZOS)
            base = os.path.join(out, f'{prefix}{name}-{w}')
            img.save(base + '.avif', quality=60, speed=4)
            img.save(base + '.webp', quality=80, method=6)
            img.quantize(colors=256, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE).save(base + '.png', optimize=True)
        print(f'img/{prefix}{name}  {raw.width}x{raw.height} -> {widths}')


def copy_brand(repo):
    brand = os.path.join(repo, 'brand')
    dst = os.path.join(ASSETS, 'brand')
    os.makedirs(dst, exist_ok=True)
    shutil.copyfile(os.path.join(brand, 'svg', 'mark.svg'), os.path.join(dst, 'mark.svg'))
    # 192px app icon for the closing card (2x of 96 CSS px).
    icon = Image.open(os.path.join(brand, 'app-icon-1024.png')).convert('RGB').resize((192, 192), Image.LANCZOS)
    icon.save(os.path.join(dst, 'app-icon-192.png'), optimize=True)
    icon.save(os.path.join(dst, 'app-icon-192.webp'), quality=85)
    for rel, name in [('web/favicon.ico', 'favicon.ico'), ('web/apple-touch-icon.png', 'apple-touch-icon.png'),
                      ('web/social-card.png', 'social-card.png'), ('web/favicon-32.png', 'favicon-32.png')]:
        shutil.copyfile(os.path.join(brand, rel), os.path.join(SITE, name))


def main():
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    repo, shots = sys.argv[1], sys.argv[2]
    fonts = os.path.join(repo, 'packages', 'starjar_app', 'assets', 'fonts')
    out = os.path.join(ASSETS, 'fonts')
    os.makedirs(out, exist_ok=True)
    build_font(os.path.join(fonts, 'Baloo2-Variable.ttf'), os.path.join(out, 'baloo2-800.woff2'), {'wght': 800})
    build_font(os.path.join(fonts, 'Nunito-Variable.ttf'), os.path.join(out, 'nunito.woff2'), {'wght': (600, 800)})
    for lic in ('Baloo2-OFL.txt', 'Nunito-OFL.txt'):
        shutil.copyfile(os.path.join(fonts, lic), os.path.join(out, lic))
    build_images(os.path.join(shots, 'iphone-6.9'), IPHONE, IPHONE_WIDTHS, '')
    if os.path.isdir(os.path.join(shots, 'ipad-13')):
        build_images(os.path.join(shots, 'ipad-13'), IPAD, IPAD_WIDTHS, 'ipad-')
    copy_brand(repo)


if __name__ == '__main__':
    main()
