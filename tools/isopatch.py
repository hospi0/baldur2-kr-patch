# -*- coding: utf-8 -*-
"""ISO9660 파일 바꿔 넣기(크기 변해도) — 원래 자리(다음 파일 시작 전까지)에 들어가면 제자리, 넘치면 ISO 끝(2048 정렬)으로 옮김
   디렉터리 기록의 위치(LBA)·크기(LE/BE 둘 다)와 PVD 볼륨 크기를 고침 · UDF 는 건드리지 않음(PS2 는 ISO9660 으로 읽음)
   replace(out_iso, {경로: 새 바이트}) → [(경로, '제자리'|'옮김', 옛 LBA, 새 LBA, 옛 크기, 새 크기)]"""
import struct, os


def records(f):
    """{경로: (기록 바이트 위치, LBA, 크기)}"""
    def rd(lba, n): f.seek(lba * 2048); return f.read(n)
    pvd = rd(16, 2048); root = pvd[156:156 + 34]; out = {}
    def walk(lba, size, pre):
        d = rd(lba, size); i = 0
        while i < len(d):
            L = d[i]
            if L == 0: i = (i // 2048 + 1) * 2048; continue
            ext, sz = struct.unpack_from('<I', d, i + 2)[0], struct.unpack_from('<I', d, i + 10)[0]
            fl = d[i + 25]; nl = d[i + 32]; nm = d[i + 33:i + 33 + nl]
            if nm not in (b'\0', b'\1'):
                p = pre + '/' + nm.decode('latin1')
                if fl & 2: walk(ext, sz, p)
                else: out[p] = (lba * 2048 + i, ext, sz)
            i += L
    walk(struct.unpack_from('<I', root, 2)[0], struct.unpack_from('<I', root, 10)[0], '')
    return out


def replace(path, new):
    res = []
    with open(path, 'r+b') as f:
        R = records(f)
        ends = sorted(set(l for _, l, _ in R.values()))
        f.seek(0, 2); end = f.tell()
        vol_end = -(-end // 2048)
        for p, data in new.items():
            pos, lba, sz = R[p]
            later = [x for x in ends if x > lba]
            room = ((later[0] if later else vol_end) - lba) * 2048
            if len(data) <= room:
                f.seek(lba * 2048); f.write(data + b'\0' * ((-len(data)) % 2048 if len(data) < room else 0)); nl = lba; how = '제자리'
            else:
                nl = vol_end; f.seek(nl * 2048); f.write(data + b'\0' * ((-len(data)) % 2048)); vol_end = nl + (-(-len(data) // 2048)); how = '옮김'
            f.seek(pos + 2); f.write(struct.pack('<I', nl) + struct.pack('>I', nl) + struct.pack('<I', len(data)) + struct.pack('>I', len(data)))
            res.append((p, how, lba, nl, sz, len(data)))
        f.seek(0, 2); total = -(-f.tell() // 2048)
        if f.tell() % 2048: f.write(b'\0' * (total * 2048 - f.tell()))
        f.seek(16 * 2048 + 80); f.write(struct.pack('<I', total) + struct.pack('>I', total))
    return res
