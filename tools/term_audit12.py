# -*- coding: utf-8 -*-
"""1·2편 용어 전수 대조(12-19 «담즙이빨» 격노): 이름만 있는 짧은 줄 = 기준 표기 → 그 영어 이름이 든 모든 문장에 기준 표기가 있는지
출력: work/term_audit12.txt (빠짐 = 문장에 기준 표기 없음, 충돌 = 같은 영어 이름 기준 표기가 둘 이상)"""
import os, re, sys, collections
P = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
def rows(g):
    for l in open(os.path.join(P, 'baldur%d-kr-patch' % g, 'data', 'ko', 'final_ko.tsv'), encoding='utf-8').read().split('\n')[1:]:
        if l: i, en, ko = l.split('\t')[:3]; yield g, i, en.strip(), ko.strip()
R = list(rows(1)) + list(rows(2))
STOP = {'yes', 'no', 'ok', 'back', 'none', 'exit', 'continue', 'cancel', 'gold', 'level', 'the', 'a', 'and', 'of', 'experience'}
def is_name(en):
    w = en.split()
    return 1 <= len(w) <= 4 and en[0].isupper() and not re.search(r'[.!?:%\\]|\d', en) and all(x[0].isupper() or x.lower() in ('of', 'the', 'and', 'de') for x in w) and en.lower() not in STOP
gl = collections.defaultdict(collections.Counter); case = {}
for g, i, en, ko in R:
    if is_name(en) and re.search('[가-힣]', ko): gl[en.lower()][ko] += 1; case[en.lower()] = en
out = []; conf = []
for t, c in sorted(gl.items()):
    if len(c) > 1: conf.append((t, dict(c)))
miss = collections.defaultdict(list)
for t, c in gl.items():
    if len(t) < 4: continue
    ko = c.most_common(1)[0][0]; stem = re.sub(r'\s+', ' ', ko)
    pat = re.compile(r'(?<![A-Za-z])' + re.escape(case[t]) + r"(?:'s)?(?![A-Za-z])")
    for g, i, en, k in R:
        if en.lower() == t or not pat.search(en): continue
        if stem not in k and stem.replace(' ', '') not in k.replace(' ', ''): miss[t].append((g, i, k[:90]))
with open(os.path.join(P, 'baldur2-kr-patch', 'work', 'term_audit12.txt'), 'w', encoding='utf-8') as f:
    f.write('■ 충돌(같은 영어 이름, 기준 표기 둘 이상) %d\n' % len(conf))
    for t, c in conf: f.write('  %s  %s\n' % (t, c))
    f.write('\n■ 빠짐(문장에 기준 표기 없음) 용어 %d · 줄 %d\n' % (len(miss), sum(map(len, miss.values()))))
    for t in sorted(miss, key=lambda t: -len(miss[t])):
        f.write('  [%s → %s] %d줄\n' % (t, gl[t].most_common(1)[0][0], len(miss[t])))
        for x in miss[t]: f.write('     %d %s | %s\n' % x)
print('충돌', len(conf), '· 빠짐 용어', len(miss), '줄', sum(map(len, miss.values())))
