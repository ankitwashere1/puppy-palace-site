"""Puppy Palace photo enhancer.
usage: python3 edit.py IN_IMAGE OUT_DIR [--focus x,y] [--headline "text"]
Makes: <name>_feed.jpg (1080x1350, 4:5), <name>_gbp.jpg (1200x900, 4:3), <name>_story.jpg (1080x1920),
and, with --headline, <name>_branded.jpg (4:5 with a brand band).
"""
import sys, os, argparse
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageOps

FONTS = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fonts')
INK = (20, 37, 64); CARPET = (184, 35, 43); SUN = (242, 193, 78); PAPER = (245, 248, 249)

def load(path):
    try:
        import pillow_heif; pillow_heif.register_heif_opener()
    except Exception:
        pass
    im = Image.open(path); im = ImageOps.exif_transpose(im)
    return im.convert('RGB')

def enhance(im):
    a = np.asarray(im).astype(np.float32) / 255.0
    # 1. chroma denoise (phone noise in flat walls becomes blotchy when boosted)
    ycc = cv2.cvtColor((a * 255).astype(np.uint8), cv2.COLOR_RGB2YCrCb)
    Y, Cr, Cb = cv2.split(ycc)
    Cr = cv2.bilateralFilter(Cr, 9, 20, 9); Cb = cv2.bilateralFilter(Cb, 9, 20, 9)
    a = cv2.cvtColor(cv2.merge([Y, Cr, Cb]), cv2.COLOR_YCrCb2RGB).astype(np.float32) / 255.0
    # 2. levels from luminance percentiles (no per-channel shifts)
    lum = a @ np.array([.299, .587, .114], np.float32)
    lo, hi = np.percentile(lum, 0.7), np.percentile(lum, 99.3)
    a = np.clip((a - lo) / max(hi - lo, 1e-3), 0, 1)
    # 3. gentle S-curve for contrast + small shadow lift
    a = a + 0.10 * np.sin(np.pi * a) * (a - 0.5) * 2 * -1 * -1
    a = np.clip(a + 0.06 * (1 - a) ** 3, 0, 1)
    # 4. vibrance only on already-colourful pixels; neutral areas get cleaner (slightly desaturated)
    hsv = cv2.cvtColor((a * 255).astype(np.uint8), cv2.COLOR_RGB2HSV).astype(np.float32)
    s = hsv[..., 1] / 255.0
    boost = np.where(s > 0.18, 0.18 * (1 - s), -0.35 * s)
    hsv[..., 1] = np.clip((s + boost * 1.0) * 255, 0, 255)
    a = cv2.cvtColor(hsv.astype(np.uint8), cv2.COLOR_HSV2RGB).astype(np.float32)
    # 5. a touch of warmth
    a[..., 0] *= 1.02; a[..., 2] *= 0.98
    out = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
    return out.filter(ImageFilter.UnsharpMask(radius=1.8, percent=60, threshold=4))

def subject_center(im):
    """Rough subject finder: spectral-residual saliency, weighted to the middle."""
    small = np.asarray(im.resize((256, int(256 * im.height / im.width))).convert('L')).astype(np.float32)
    f = np.fft.fft2(small); logamp = np.log(np.abs(f) + 1e-6); phase = np.angle(f)
    sr = logamp - cv2.blur(logamp, (3, 3))
    sal = np.abs(np.fft.ifft2(np.exp(sr + 1j * phase))) ** 2
    sal = cv2.GaussianBlur(sal, (0, 0), 8)
    h, w = sal.shape; yy, xx = np.mgrid[0:h, 0:w]
    sal *= np.exp(-(((xx - w / 2) / (w * .55)) ** 2 + ((yy - h / 2) / (h * .55)) ** 2))
    y, x = np.unravel_index(sal.argmax(), sal.shape)
    return x / w, y / h

def crop_to(im, ratio, focus):
    W, H = im.size
    if W / H > ratio: cw, ch = int(H * ratio), H
    else: cw, ch = W, int(W / ratio)
    fx, fy = focus
    x = min(max(int(fx * W - cw / 2), 0), W - cw); y = min(max(int(fy * H - ch / 2), 0), H - ch)
    return im.crop((x, y, x + cw, y + ch))

def vignette(im, k=0.18):
    w, h = im.size; yy, xx = np.mgrid[0:h, 0:w]
    d = np.sqrt(((xx - w / 2) / (w / 2)) ** 2 + ((yy - h / 2) / (h / 2)) ** 2) / np.sqrt(2)
    m = (1 - k * d ** 2)[..., None]
    return Image.fromarray(np.clip(np.asarray(im) * m, 0, 255).astype(np.uint8))

def branded(im, headline):
    im = im.copy(); W, H = im.size; band = int(H * 0.17)
    d = ImageDraw.Draw(im, 'RGBA')
    d.rectangle([0, H - band, W, H], fill=INK + (240,))
    d.rectangle([0, H - band, W, H - band + 8], fill=CARPET)
    f1 = ImageFont.truetype(os.path.join(FONTS, 'YoungSerif.ttf'), int(band * 0.30))
    f2 = ImageFont.truetype(os.path.join(FONTS, 'Figtree-Bold.ttf'), int(band * 0.16))
    size = int(band * 0.30)
    while d.textlength(headline, font=f1) > W * 0.9 and size > 20:
        size -= 2; f1 = ImageFont.truetype(os.path.join(FONTS, 'YoungSerif.ttf'), size)
    d.text((W * 0.05, H - band + band * 0.22), headline, font=f1, fill=PAPER)
    sub = 'PUPPY PALACE DOG WASH  |  WOODLAWN  |  (443) 348-3964'; s2 = int(band * 0.16)
    while d.textlength(sub, font=f2) > W * 0.9 and s2 > 12:
        s2 -= 1; f2 = ImageFont.truetype(os.path.join(FONTS, 'Figtree-Bold.ttf'), s2)
    d.text((W * 0.05, H - band + band * 0.62), sub, font=f2, fill=SUN)
    return im

def run(src, outdir, focus=None, headline=None):
    os.makedirs(outdir, exist_ok=True)
    name = os.path.splitext(os.path.basename(src))[0]
    im = enhance(load(src))
    focus = focus or subject_center(im)
    outs = {}
    for tag, ratio, size in [('feed', 4 / 5, (1080, 1350)), ('gbp', 4 / 3, (1200, 900)), ('story', 9 / 16, (1080, 1920))]:
        c = vignette(crop_to(im, ratio, focus).resize(size, Image.LANCZOS), 0.14)
        p = os.path.join(outdir, f'{name}_{tag}.jpg'); c.save(p, quality=90, optimize=True, progressive=True); outs[tag] = p
        if tag == 'feed' and headline:
            p2 = os.path.join(outdir, f'{name}_branded.jpg'); branded(c, headline).save(p2, quality=90, optimize=True); outs['branded'] = p2
    return outs, focus

if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('src'); ap.add_argument('outdir')
    ap.add_argument('--focus'); ap.add_argument('--headline')
    a = ap.parse_args()
    fc = tuple(map(float, a.focus.split(','))) if a.focus else None
    o, f = run(a.src, a.outdir, fc, a.headline)
    print(f'focus={f[0]:.2f},{f[1]:.2f}'); [print(k, v) for k, v in o.items()]
