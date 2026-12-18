# -*- coding: utf-8 -*-
"""2편 글꼴용 한글 렌더 — 글자마다 꽉 맞춘 상자(가변 칸)·2편 팔레트 · 본고딕 700 + 8방향 1px 외곽선(1편 PoC11 확정 모양)
   render(ch, w, h, size, clut) → (색인 그림 h×w, 잉크 오른쪽 끝)"""
import numpy as np
from PIL import Image, ImageDraw, ImageFont
FONT = r'C:\Windows\Fonts\NotoSansKR-VF.ttf'
_f = {}
def font(size):
    if size not in _f:
        f = ImageFont.truetype(FONT, size * 4)
        try: f.set_variation_by_axes([700])
        except Exception: pass
        _f[size] = f
    return _f[size]
def render(ch, w, h, size, clut):
    big = 4; f = font(size)
    m = Image.new('L', ((w + 8) * big, (h + 8) * big)); d = ImageDraw.Draw(m)
    bb = d.textbbox((0, 0), ch, font=f)
    base = 1 + round(size * 0.86)                                   # 모든 글자 같은 기준선
    d.text((big - bb[0], base * big), ch, font=f, fill=255, anchor='ls')
    v = np.asarray(m.resize((w + 8, h + 8), Image.BOX), np.float32) / 255
    ys = np.where((v > 0.12).any(1))[0]
    if len(ys) and ys[-1] > h - 2: v = np.roll(v, -(ys[-1] - (h - 2)), 0)   # 꼬리 넘치는 부호는 위로
    ink = v > 0.12; o = np.zeros_like(ink)
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1): o |= np.roll(np.roll(ink, dy, 0), dx, 1)
    assert not o[h:].any() and not o[:, w:].any(), ('칸 넘침', ch, w, h)
    lum = clut[:, 0].astype(float); opaque = [i for i in range(16) if clut[i][3] >= 120]
    dark = min(opaque, key=lambda i: (lum[i], -int(clut[i][3]))); light = [i for i in opaque if lum[i] >= 40]
    idx = np.zeros(v.shape, np.uint8); idx[o] = dark
    tgt = v * 254; k = np.array(light)[np.abs(tgt[..., None] - lum[light][None, None, :]).argmin(-1)]
    idx[ink] = k[ink]; idx = idx[:h, :w]
    cols = np.where((idx != 0).any(0))[0]
    return idx, (int(cols[-1]) + 1 if len(cols) else 0)
