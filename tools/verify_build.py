# -*- coding: utf-8 -*-
"""2편 빌드 검산: ① _ja.uni 한글 → 희생 코드(평문 한글 0), 키 순서 같음 ② 다시 쌓은 LMP·GOB 의 «다른 항목» 바이트 = 원본 ③ 그 밖 ISO 파일 = 원본(ISO9660 판독)"""
import os, sys, json, collections
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); sys.path.insert(0, HERE)
import sbfs, iso9660, build
def rd(p, rec):
    f = open(p, 'rb'); f.seek(rec[0] * 2048); return f.read(rec[1])
def main(out):
    A = iso9660.files(build.SRC); B = iso9660.files(out); bad = collections.Counter(); ex = []
    assert set(A) == set(B)
    for p in A:
        a = rd(build.SRC, A[p]); b = rd(out, B[p])
        if a == b: continue
        bad['바뀐 파일'] += 1
        pl = p.lower()
        if pl.endswith('.gob;1'):
            ga = {n: a[o:o + s] for n, o, s in sbfs.gob(a)}; gb = {n: b[o:o + s] for n, o, s in sbfs.gob(b)}
            assert list(ga) == list(gb), ('GOB 항목 목록', p)
            pairs = [(n, ga[n], gb[n]) for n in ga]
        elif pl.endswith('.lmp;1'): pairs = [('', a, b)]
        elif p == build.ELF:
            okr = set()
            for va, en, k, n in build.ELF_NAMES: okr |= set(range(va - build.ELF_DELTA, va - build.ELF_DELTA + len(en) + 1))
            out_ = [i for i in range(len(a)) if a[i] != b[i] and i not in okr]
            if len(a) != len(b) or out_: bad['실행 파일 이름 밖 바뀜'] += 1; ex.append((p, out_[:5]))
            else: bad['실행 파일 기본 이름'] += 1
            continue
        else: bad['예상 밖 파일'] += 1; ex.append(p); continue
        for gn, la, lb in pairs:
            if not gn.endswith('.lmp') and gn:
                if la != lb: bad['GOB 안 LMP 아닌 항목 바뀜'] += 1; ex.append((p, gn))
                continue
            ea = {n: la[o:o + s] for n, o, s in sbfs.lmp(la)}; eb = {n: lb[o:o + s] for n, o, s in sbfs.lmp(lb)}
            assert list(ea) == list(eb), ('LMP 항목 목록', p, gn)
            for n in ea:
                if ea[n] == eb[n]: continue
                if n.endswith('_ja.uni'):
                    ka = sbfs.uni(ea[n]); kb = sbfs.uni(eb[n])
                    if [k for k, _ in ka] != [k for k, _ in kb]: bad['키 순서'] += 1; ex.append((p, n))
                    if any('가' <= c <= '힣' for _, v in kb for c in v): bad['평문 한글 남음'] += 1; ex.append((p, n))
                    bad['_ja 확인'] += 1
                elif n.endswith('.fnt'): bad['글꼴'] += 1
                else: bad['예상 밖 항목'] += 1; ex.append((p, gn, n))
    print(dict(bad)); [print('  ', e) for e in ex[:20]]
    print('ISO 크기', os.path.getsize(build.SRC), os.path.getsize(out))
if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8'); main(sys.argv[1])
