# -*- coding: utf-8 -*-
"""1편·2편 이름 통일(12-19 하스피 «처음에 통일성 찾으라고 했잖아») — 2편을 «이미 공개된 1편» 표기에 맞춤
 ① 영어 원문이 같은 짧은 줄(40자 이하·문장 아님) → 1편 번역 그대로: data/ko/unify12_ko.tsv (EXCLUDE = 줄 나눔·뜻·토큰이 다른 것)
 ② 긴 문장 속 이름 → PHRASES (apply_final 이 2편에만 적용)"""
import os, re, sys, collections
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); B1 = os.path.join(os.path.dirname(ROOT), 'baldur1-kr-patch')
EXCLUDE = {'%cequip/unequip', '1', '2', ':  %s', ':  1 (%s)', ':  2 (%s and %s)', 'an error occured while accessing', 'available',
           'basic weapons/armor only unless they are', 'do not turn power off or remove', 'energy: %f per second', 'no save games available',
           'original request may not have been', 'recent save game data please ensure that', '%d missiles', '1 missile'}
PHRASES = [('불타는 손', '버닝 핸즈'), ('마법 화살', '매직 미사일'), ('번개 줄기', '번개 화살'), ('유성우', '유성 폭풍'), ('화살 비', '화살 폭풍'),
           ('미늘창', '할버드'), ('단궁', '쇼트보우'), ('다크우드', '암흑목'), ('플레임 텅', '불꽃의 혀'), ('프로스트 브랜드', '서리 낙인'),
           ('징 박은', '징박이'), ('그레이트 소드', '그레이트소드'), ('전쟁 망치', '전쟁망치'), ('가벼운 망치', '경량 해머'), ('가벼운 철퇴', '경량 메이스'),
           ('경상 치유', '경상 치료'), ('투사체 쳐내기', '투사체 튕겨내기'), ('강화된 방어', '방어 강화'), ('강화된 치명타', '치명타 강화'),
           ('인간 비전 궁수', '인간 아케인 아처'), ('천 팔 보호대', '천 팔보호대'), ('철 방패', '철제 방패'),
           ('드워프 전사', '드워프 파이터'), ('인간 궁수', '인간 아처'), ('비전 궁수', '아케인 아처'), ('크롬렉', '크롬레크'),
           # 12-19 2편 안 고유명사 갈림(«담즙이빨» 격노 → tools/term_audit12.py 전수) — 이름만 있는 줄(기준) 표기로
           ('담즙이빨의 보물고', '바일투스의 보물 창고'), ('담즙이빨', '바일투스'), ('영원의 불꽃 화로', '영원한 불꽃의 화로'), ('힐스 에지', '힐스 엣지'),
           ('해양의 항아리', '대양의 항아리'), ('셀랜미어', '셀란미어'), ('보랏빛 비룡 여관', '퍼플 와이름 여관'), ('비룡의 숲', '와이름의 숲'),
           ('망토 숲 상부 절벽', '클로크 우드 위쪽 절벽'), ('망토 숲 하부 절벽', '클로크 우드 아래쪽 절벽'), ('망토 숲', '클로크 우드'),
           ('화염풍 지하실', '파이어윈드 지하실'), ('모르독의 관문', '모르독의 문'), ('도려내는 아르게시', '도려내는 자 아르게시'),
           ('드레이젠', '드레젠'), ('날카로운 이빨의 숲', '날카로운 이빨 숲'),
           ('"돈"이라는 분', '"도른"이라는 분'), ('부족의 돈이여', '부족의 도른이여'), ('기다리고 있습니다, 돈.', '기다리고 있습니다, 도른.'),
           ('흐르고 있으니까요, 돈.', '흐르고 있으니까요, 도른.'), ('보랏빛 비룡이 가깝고', '퍼플 와이름이 가깝고')]
PLATE = (re.compile(r'(?<!전신 )(?<!반)판금 (갑옷|장화|장갑|투구)'), r'전신 판금 \1')


def short(e): return 0 < len(e) <= 40 and '\\n' not in e and not re.search(r'[.!?]$', e)


def main():
    one = collections.defaultdict(set)
    for l in open(os.path.join(B1, 'data', 'ko', 'final_ko.tsv'), encoding='utf-8').read().split('\n')[1:]:
        if l: i, en, ko = l.split('\t')[:3]; e = en.strip()
        if l and short(e): one[e.lower()].add(ko.strip())
    out = []
    for l in open(os.path.join(ROOT, 'data', 'ko', 'btn_ko.tsv'), encoding='utf-8').read().split('\n')[1:]:
        if not l: continue
        i, en, ko = l.split('\t')[:3]; e = en.strip().lower()
        if short(en.strip()) and e in one and e not in EXCLUDE and len(one[e]) == 1:
            k1 = next(iter(one[e]))
            if k1 != ko.strip(): out.append((i, k1, en, ko))
    open(os.path.join(ROOT, 'data', 'ko', 'unify12_ko.tsv'), 'w', encoding='utf-8', newline='\n').write(
        'id\tKO(1편)\t# EN\t2편 예전\n' + ''.join('\t'.join(r) + '\n' for r in out))
    print('짧은 줄 1편 표기로', len(out))


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8'); main()
