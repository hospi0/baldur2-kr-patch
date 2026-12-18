# -*- coding: utf-8 -*-
"""이름표 한글(12-18 하스피 «사람 이름 한글로»·A 방식): 맵 objects.ob 의 dialogName= 을 1바이트 코드로, 영문 글꼴(FONT.LMP gamefont*)의
   안 쓰는 악센트 글자 칸에 한글 음절을 그려 ASCII 직접 표에서 그 바이트 → 그 칸 · ⛔종류 이름(Garik·Bartley·Branoch 등 = 모델 파일 이름)은 안 건드림"""
import os, sys, struct, re
import numpy as np
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import afont
FONT = r'C:\Windows\Fonts\NotoSansKR-VF.ttf'
NAMES = {   # dialogName → 한글(기존 번역 표기, 번역에 없는 셋은 영어 발음)
    'Alyth': '알리스', 'Brogan': '브로건', 'Ethon': '에톤', 'Fayed': '파예드', 'Ilivarra': '일리바라', 'Ipswitch': '입스위치',
    'Jherek': '제레크', 'Kaeira': '카에이라', 'Kolgrim': '콜그림', 'Lortimer': '로티머', 'Nebbish': '네비시', 'Osala': '오살라',
    'Torrgeir': '토르게이르', 'branoch': '브라노크', 'bartley': '바틀리',
}
REPURPOSE_MIN = 0x80
def syllables(): return sorted({c for v in NAMES.values() for c in v})
def plan(F):
    """음절 → (바이트, 글자 칸 번호) — 칸 = 일본판에서 안 쓰는 악센트·기호(0xA1 이상, 버튼 0x80~0x86 제외)"""
    asc = list(struct.unpack_from('<256H', F.b, 0x14))
    cand = [i for i, g in enumerate(F.glyphs) if g[0] >= 0xA1]
    syl = syllables(); assert len(cand) >= len(syl), ('이름 칸 부족', len(cand), len(syl))
    used_bytes = {b for b in range(256) if asc[b] and asc[b] < F.n and F.glyphs[asc[b]][0] < 0xA1}
    free_bytes = [b for b in range(0xA1, 0x100) if b not in used_bytes]
    out = {}
    for s, gi, b in zip(syl, cand, free_bytes): out[s] = (b, gi)
    return out
def render(ch, w, h, clut):
    big = 4; size = h - 2
    f = ImageFont.truetype(FONT, size * big)
    try: f.set_variation_by_axes([700])
    except Exception: pass
    m = Image.new('L', ((w + 4) * big, (h + 4) * big)); d = ImageDraw.Draw(m)
    bb = d.textbbox((0, 0), ch, font=f); d.text((big - bb[0], (h - 2) * big), ch, font=f, fill=255, anchor='ls')
    v = np.asarray(m.resize((w + 4, h + 4), Image.BOX), np.float32)[:h, :w] / 255
    ink = v > 0.12; o = np.zeros_like(ink)
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1): o |= np.roll(np.roll(ink, dy, 0), dx, 1)
    lum = clut[:, 0].astype(float); opaque = [i for i in range(16) if clut[i][3] >= 120]
    dark = min(opaque, key=lambda i: lum[i]); light = [i for i in opaque if lum[i] >= 40]
    idx = np.zeros((h, w), np.uint8); idx[o] = dark
    tgt = v * 250; k = np.array(light)[np.abs(tgt[..., None] - lum[light][None, None, :]).argmin(-1)]
    idx[ink] = k[ink]
    cols = np.where((idx != 0).any(0))[0]
    return idx, (int(cols[-1]) + 1 if len(cols) else w)
def patch_font(b):
    F = afont.AFont(b); P = plan(F); asc = list(struct.unpack_from('<256H', F.b, 0x14))
    A = F.glyphs[asc[ord('A')]]; h = A[4] - A[3]; y_top_ref = A[3]
    rep = {gi for _, gi in P.values()}
    keep = np.zeros(F.img.shape, bool)
    for i, g in enumerate(F.glyphs):
        if i not in rep: keep[g[3]:g[4], g[1]:g[2]] = True
    for gi in rep:
        g = F.glyphs[gi]; blk = F.img[g[3]:g[4], g[1]:g[2]]; blk[~keep[g[3]:g[4], g[1]:g[2]]] = 0
    occ = keep.copy(); W = h - 2
    for s, (byte, gi) in sorted(P.items(), key=lambda x: x[1][0]):
        spot = None
        for y in range(F.H - h, -1, -1):              # 아래 줄부터 빈자리
            for x in range(0, F.W - W):
                if not occ[y:y + h, x:x + W].any(): spot = (x, y); break
            if spot: break
        assert spot, ('이름 글자 둘 빈자리 없음', s)
        x, y = spot; img, ink = render(s, W, h, F.clut)
        F.img[y:y + h, x:x + W] = img; occ[y:y + h, x:x + W] = True
        g = list(F.glyphs[gi]); g[1], g[2], g[3], g[4] = x, x + W, y, y + h; g[5] = A[5]; g[6] = ink + 1; g[7] = 0xFFFF
        F.set_glyph(gi, g); asc[byte] = gi
    struct.pack_into('<256H', F.b, 0x14, *asc)
    return F.bytes(), P
def encode(name, P): return bytes(P[c][0] for c in NAMES[name])
def patch_ob(ob, P):
    """objects.ob 의 dialogName=<영어>(·브라노크 오타 키 dialogNameu=branoch) → dialogName=<바이트>"""
    out = ob
    for en in NAMES:
        enc = encode(en, P)
        out = out.replace(b'dialogName=' + en.encode() + b'\0', b'dialogName=' + enc + b'\0')
        out = out.replace(b'dialogNameu=' + en.encode() + b'\0', b'dialogName=' + enc + b'\0')
    return out
