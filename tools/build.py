# -*- coding: utf-8 -*-
r"""발더스 게이트 다크 얼라이언스 II(PS2 일본판) 한글 빌드 (2026-12-18~)
  원본 = D:\hospi\My Documents\한글패치\PS2\ps2\Baldur's Gate - Dark Alliance II (Japan).iso (읽기만)
  글: data/ko/final_ko.tsv(하스피 번역 병합·1·2편 용어 통일) + ja_only_ko + dups + fix_system_ko(마지막 덮어쓰기)
      · 2편 엔진은 대사를 스스로 접고 쪽을 나눔(일본어 원문에 줄바꿈 거의 없음) → 줄 배치 안 함, 부호 뒤 공백만 삭제
  글꼴: 1편 확정 모양(본고딕 700 + 1px 외곽선) — 덜 쓰는 한자 칸(작은 ≥17×16·큰 ≥21×20)에 한글, 코드 그대로·상자/f5/f6 만
      · 인게임 JFONT(짝·홀 필드 나눔)·메뉴 FRONTP 모두 · 부호 . , ! ? : ; … 전진 폭 + 띄어쓰기 폭
  묶음: 커진 _ja.uni → LMP 를 원래 순서·0x80 정렬로 다시 쌓음 → GOB 0x800 정렬로 다시 쌓음 → ISO 자리 넘치면 끝으로 옮김(tools/isopatch.py)
  python tools/build.py <출력 ISO>"""
import os, sys, re, struct, shutil, collections, json
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); sys.path.insert(0, HERE)
import sbfs, fnt, extract, render2, isopatch, apply_final
SRC = r"D:\hospi\My Documents\한글패치\PS2\ps2\Baldur's Gate - Dark Alliance II (Japan).iso"
PUNCT = '.,!?…:;；·\'"()-'
GAP_PUNCT = set('.,!?:;…；')
PUNCT_SPACE = re.compile(r'([,.!?…:;；])[ 　]+')
SMALL = dict(w=17, h=16, size=13, f5=2, gap=5, space=5)
BIG = dict(w=21, h=20, size=17, f5=2, gap=7, space=7)


def unesc(s): return s.replace('\\n', '\n').replace('\\t', '\t').replace('\\r', '\r').replace('\\\\', '\\')


def load_ko():
    ko = {}
    for l in open(os.path.join(ROOT, 'data', 'ko', 'final_ko.tsv'), encoding='utf-8').read().split('\n')[1:]:
        if l.strip(): p = l.split('\t'); ko[p[0]] = unesc(p[2])
    for l in open(os.path.join(ROOT, 'data', 'ko', 'ja_only_ko.tsv'), encoding='utf-8').read().split('\n')[1:]:
        if l.strip() and not l.startswith('#'): p = l.split('\t'); ko[unesc(p[0])] = unesc(p[1])
    for l in open(os.path.join(ROOT, 'data', 'ko', 'fix_system_ko.tsv'), encoding='utf-8').read().split('\n')[1:]:
        if l.strip(): p = l.split('\t'); ko[p[0]] = unesc(p[1])
    for k in list(ko):
        v = ko[k]
        for old, new in apply_final.TERMS: v = apply_final.replace_term2(v, old, new)
        ko[k] = v
    for l in open(os.path.join(ROOT, 'data', 'dups.tsv'), encoding='utf-8').read().split('\n')[1:]:
        if l.strip() and not l.startswith('#'):
            a, b = l.split('\t')[:2]
            if b in ko and a not in ko: ko[a] = ko[b]
    return ko


# 주인공 기본 이름(실행 파일, 클래스별 init 이 고정 길이 복사 0x28ff08~, 12-19) — (가상 주소, 영어, 한글, 복사 바이트)
ELF_NAMES = [(0x36b100, 'Vahn', '반', 5), (0x3508e8, 'Kromlech', '크롬레크', 9), (0x3508f8, 'Adrianna', '아드리아나', 9),
             (0x36b108, 'Dorn', '도른', 5), (0x36b110, 'Vhaidra', '바이드라', 8), (0x36b118, 'Ysuran', '이수란', 7),
             (0x36b120, 'Borador', '보라도르', 8), (0x350908, 'Allessia', '알레시아', 9),
             (0x350918, "Drizzt Do'Urden", '드리즈트 도어덴', 16), (0x350928, 'Artemis Entreri', '아르테미스 엔트레리', 16)]
ELF = '/SLPM_658.45;1'; ELF_DELTA = 0xff000                       # 파일 위치 = 가상 주소 − 0xff000
# 이름은 1바이트 글자(0xA1~) — 글꼴 머리 0x14 «ASCII 바로 찾기 표»가 그 바이트를 같은 음절 한글 칸으로 가리킴(1편과 같은 방식)


def is_ko(s): return any('가' <= c <= '힣' for c in s)


def kenc(s, kmap, space):
    ko = is_ko(s); out = []
    for c in s:
        if c in kmap and ('가' <= c <= '힣' or ko): out.append(chr(kmap[c]))
        elif c == ' ' and ko: out.append(chr(space))
        else: out.append(c)
    return ''.join(out)


def uni_write(kv):
    out = bytearray()
    for k, v in kv:
        out += k.encode('latin1') + b'\0'
        if len(out) & 1: out += b'\0'
        out += v.encode('utf-16-le') + b'\0\0'
    return bytes(out)


def repack_lmp(L, newdata, align=0x80):
    """LMP 다시 쌓기 — 항목 순서(위치 순)·별칭(같은 위치 공유) 유지, 정렬 0x80 · newdata = {항목 이름: 새 바이트}"""
    ents = sbfs.lmp(L); n = len(ents)
    first = min(o for _, o, _ in ents)
    blocks = {}                                        # (옛 위치, 옛 크기) → 새 데이터
    for nm, o, s in ents: blocks.setdefault((o, s), newdata.get(nm, L[o:o + s]))
    spans = sorted(blocks)
    for (a0, s0), (a1, s1) in zip(spans, spans[1:]): assert a0 + s0 <= a1 or (a0, s0) == (a1, s1), ('LMP 항목이 부분 겹침', a0, s0, a1, s1)
    out = bytearray(L[:first]); pos = first; where = {}
    for o, s in spans:
        pos = (pos + align - 1) // align * align
        out += b'\0' * (pos - len(out)); where[(o, s)] = (pos, len(blocks[(o, s)])); out += blocks[(o, s)]; pos = len(out)
    tail = len(L) - (spans[-1][0] + spans[-1][1])      # 원래 끝 채움
    out += b'\0' * max(0, (-len(out)) % align if tail > 0 else 0)
    for i, (nm, o, s) in enumerate(ents):
        no, ns = where[(o, s)]; struct.pack_into('<II', out, 4 + 64 * i + 56, no, ns)
    return bytes(out)


def repack_gob(d, newlmp, align=0x800):
    ents = sbfs.gob(d); out = bytearray(d[:min(o for _, o, _ in ents)]); pos = len(out)
    order = sorted(range(len(ents)), key=lambda i: ents[i][1]); newpos = {}
    for i in order:
        nm, o, s = ents[i]; data = newlmp.get(nm, d[o:o + s])
        pos = (pos + align - 1) // align * align; out += b'\0' * (pos - len(out)); newpos[i] = (pos, len(data)); out += data; pos = len(out)
    out += b'\0' * ((-len(out)) % align)
    for i, (nm, o, s) in enumerate(ents):
        struct.pack_into('<II', out, 40 * i + 32, *newpos[i])
    return bytes(out)


def main(out):
    report = collections.defaultdict(list)
    ko = load_ko()
    files, get = sbfs.iso_files(SRC)
    T = extract.table(SRC)
    mains = {b: c[0][0] for (b, l), c in T.items() if l == 'ja'}; mainkv = {b: c[0][1] for (b, l), c in T.items() if l == 'ja'}
    # 1) 글
    plan = []
    for f in files:
        fl = f.lower()
        if not (fl.endswith('.gob;1') or fl.endswith('gtext.lmp;1')): continue
        d = get(f); src = f.split('/')[-1].split(';')[0].rsplit('.', 1)[0].upper()
        lmps = [('', d)] if fl.endswith('.lmp;1') else [(gn, d[go:go + gs]) for gn, go, gs in sbfs.gob(d) if gn.endswith('.lmp')]
        for gn, L in lmps:
            for nm, off, sz in sbfs.lmp(L):
                if not nm.endswith('_ja.uni'): continue
                base = nm[:-7].lower(); rows = []
                for k, v in sbfs.uni(L[off:off + sz]):
                    i1 = '%s:%s' % (base, k); i2 = '%s@%s:%s' % (base, src, k)
                    t = ko.get(i1 if (mains.get(base) == src or mainkv.get(base, {}).get(k) == v) else i2) or ko.get(i1)
                    if t is None:
                        if v.strip() and 'NOT USE' not in v and 'NOT IN USE' not in v: report['번역 없음'].append((base, k, v[:40]))
                        rows.append((k, None, v)); continue
                    t = PUNCT_SPACE.sub(r'\1', t) if is_ko(t) else t
                    if v.endswith('\n') and not t.endswith('\n'): t += '\n'
                    rows.append((k, t, v))
                plan.append((f, gn, nm, rows))
    # 2) 글꼴
    jf = get('/BG/DATA/JFONT.LMP;1'); fe = {n: (o, s) for n, o, s in sbfs.lmp(jf)}
    S0 = fnt.Fnt(jf[fe['japfontsmall.fnt'][0]:sum(fe['japfontsmall.fnt'])]); B0 = fnt.Fnt(jf[fe['japfontbig.fnt'][0]:sum(fe['japfontbig.fnt'])])
    gs = {g[0]: g for g in S0.glyphs}; gb = {g[0]: g for g in B0.glyphs}
    need = sorted({c for *_, rows in plan for k, t, v in rows if t for c in t if ('가' <= c <= '힣') or (c in PUNCT and is_ko(t))})
    keep_ja = collections.Counter(c for *_, rows in plan for k, t, v in rows if t is None for c in v)
    used_ja = collections.Counter(c for *_, rows in plan for k, t, v in rows for c in v)
    cand = [c for c in gs if 0x4E00 <= c <= 0x9FFF and chr(c) not in keep_ja and gs[c][2] - gs[c][1] >= SMALL['w'] and gs[c][4] - gs[c][3] >= SMALL['h']
            and gb[c][2] - gb[c][1] >= BIG['w'] and gb[c][4] - gb[c][3] >= BIG['h']]
    cand.sort(key=lambda c: (used_ja[chr(c)], c))
    assert len(cand) >= len(need) + 1, ('희생 한자 부족', len(cand), len(need))
    namesyl = sorted({c for *_, k, _n in ELF_NAMES for c in k if c != ' '})
    need = sorted(set(need) | set(namesyl))
    assert len(cand) >= len(need) + 1, ('희생 한자 부족', len(cand), len(need))
    kmap = dict(zip(need, cand)); space = cand[len(need)]
    lowused = {ord(c) for *_, rows in plan for k, t, v in rows for x in (t or '', v) for c in x if 0x80 <= ord(c) < 0x100}
    nbyte = dict(zip(namesyl, [b for b in range(0xA1, 0xE0) if b not in lowused]))
    assert len(nbyte) == len(namesyl), '이름 바이트 부족'
    print('한글·부호', len(need), '자 · 희생 한자', len(need) + 1, '/', len(cand))
    newfiles = {}
    for lmpn, tag in (('/BG/DATA/JFONT.LMP;1', 'JFONT'), ('/BG/DATA/FRONTP.LMP;1', 'FRONTP')):
        buf = bytearray(get(lmpn)); fe2 = {n: (o, s) for n, o, s in sbfs.lmp(bytes(buf))}
        for nm, P in (('japfontsmall.fnt', SMALL), ('japfontbig.fnt', BIG)):
            fo, fsz = fe2[nm]; F = fnt.Fnt(bytes(buf[fo:fo + fsz])); tex = F.texture()
            fh = (max(g[4] for g in F.glyphs) + 1) // 2 if tag == 'JFONT' else 0
            if fh: full = tex.copy(); full[0:2 * fh:2] = tex[:fh]; full[1:2 * fh:2] = tex[fh:2 * fh]; field_tex, tex = tex, full
            gi = {g[0]: i for i, g in enumerate(F.glyphs)}
            for ch in need:
                g = list(F.glyphs[gi[kmap[ch]]]); x0, x1, y0, y1 = g[1:5]
                img, ink = render2.render(ch, x1 - x0, P['h'], P['size'], F.clut)
                tex[y0:y1, x0:x1] = 0; tex[y0:y0 + P['h'], x0:x1] = img
                if ch in GAP_PUNCT: ink += P['gap']
                g[4] = y0 + P['h']; g[5] = P['f5']; g[6] = min(x1 - x0, ink) if ch not in GAP_PUNCT else ink; F.set_glyph(gi[kmap[ch]], g)
            g = list(F.glyphs[gi[space]]); tex[g[3]:g[4], g[1]:g[2]] = 0; g[6] = P['space']; F.set_glyph(gi[space], g)
            tab = list(struct.unpack_from('<256H', F.b, 0x14))
            for ch, by in nbyte.items(): tab[by] = gi[kmap[ch]]
            struct.pack_into('<256H', F.b, 0x14, *tab)
            if fh: ft = field_tex.copy(); ft[:fh] = tex[0:2 * fh:2]; ft[fh:2 * fh] = tex[1:2 * fh:2]; tex = ft
            F.set_texture(tex); nb = F.bytes(); assert len(nb) == fsz; buf[fo:fo + fsz] = nb
        newfiles[lmpn] = bytes(buf)
    eb = bytearray(get(ELF))
    for va, en, k, n in ELF_NAMES:
        o = va - ELF_DELTA; assert bytes(eb[o:o + len(en) + 1]) == en.encode() + b'\0', ('기본 이름 자리 다름', en)
        enc = bytes(nbyte[c] if c != ' ' else 0x20 for c in k); assert len(enc) + 1 <= n, ('이름 길이', k)
        eb[o:o + len(en) + 1] = enc + b'\0' * (len(en) + 1 - len(enc))
    newfiles[ELF] = bytes(eb)
    # 3) 글 쓰기 — LMP·GOB 다시 쌓기
    byfile = collections.defaultdict(list)
    for f, gn, nm, rows in plan: byfile[f].append((gn, nm, rows))
    for f, items in byfile.items():
        d = get(f)
        def newuni(L, nm, rows):
            o, s = {n: (a, b) for n, a, b in sbfs.lmp(L)}[nm]
            old = L[o:o + s]; kv0 = sbfs.uni(old); w0 = uni_write(kv0); tail = old[len(w0):]
            assert old[:len(w0)] == w0 and tail.strip(b'\0') == b'', ('uni 왕복', f, nm)
            return uni_write([(k, kenc(t, kmap, space) if t is not None else v) for k, t, v in rows]) + tail, s
        if f.lower().endswith('.lmp;1'):
            nd = {}; grow = False
            for gn, nm, rows in items:
                nb, s = newuni(d, nm, rows); nd[nm] = nb
            newfiles[f] = repack_lmp(d, nd)
        else:
            g = {gn: (go, gs_) for gn, go, gs_ in sbfs.gob(d)}; nl = {}
            for gn in {x[0] for x in items}:
                go, gs_ = g[gn]; L = d[go:go + gs_]; nd = {}
                for gn2, nm, rows in items:
                    if gn2 == gn: nd[nm] = newuni(L, nm, rows)[0]
                nl[gn] = repack_lmp(L, nd)
            newfiles[f] = repack_gob(d, nl)
    # 4) ISO
    shutil.copyfile(SRC, out)
    res = isopatch.replace(out, newfiles)
    for r in res:
        if r[1] == '옮김' or r[4] != r[5]: report['ISO ' + r[1]].append(r)
    with open(os.path.join(ROOT, 'work', 'build_report.txt'), 'w', encoding='utf-8') as fo:
        for k, v in report.items():
            fo.write('■ %s %d\n' % (k, len(v)))
            for x in v: fo.write('   %r\n' % (x,))
    json.dump({'kmap': kmap, 'space': space}, open(os.path.join(ROOT, 'work', 'kmap.json'), 'w', encoding='utf-8'), ensure_ascii=False)
    print('ISO', out, '· 바뀐 파일', len(newfiles), '·', ' · '.join('%s %d' % (k, len(v)) for k, v in report.items()))


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8'); main(sys.argv[1])
