# 발더스 게이트: 다크 얼라이언스 II (PS2 일본판) 한글 패치

Baldur's Gate: Dark Alliance II (Japan) PS2판의 한글 패치(v0.9)입니다. 배포 묶음(xdelta)은 릴리즈에 있습니다.

## 바뀌는 것

- 영어판 원문을 바탕으로 번역(음성은 영어 그대로), 용어·아이템·주문 이름은 1편 한글 패치와 통일
- 대사·선택지·퀘스트·아이템·특기·주문·메뉴·옵션·메모리 카드 안내·로딩 팁, 일본판 전용 동영상 자막
- 인물 이름과 «대화하기» 안내, 주인공 기본 이름
- 한글 글꼴: 본고딕 굵게 + 외곽선(인게임 글꼴의 짝·홀 필드 나눔 배치에 맞춤)

## 폴더

- `tools/` — 묶음(LMP·GOB)·`.uni` 읽기(`sbfs.py`), 추출(`extract.py`), 번역 병합·용어 통일(`merge_ko.py`·`apply_final.py`·`unify12.py`),
  글꼴(`fnt.py`·`gsmem.py`·`render2.py`), ISO 다시 쓰기(`iso9660.py`·`isopatch.py`), 빌드(`build.py`)·검산(`verify_build.py`), 배포(`make_dist.py`)
- `docs/` — 조사·작업 기록

원본 게임 데이터(ROM·그림·음성·영상·대사 원문)는 들어 있지 않습니다.
