"""ISO9660 디렉터리만 직접 읽기(UDF 깨진 재빌드 ISO 용). files(path) -> {경로: (LBA, 크기)}"""
import struct
def files(path):
    f = open(path, 'rb'); out = {}
    def rd(lba, n): f.seek(lba * 2048); return f.read(n)
    pvd = rd(16, 2048); root = pvd[156:156 + 34]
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
                else: out[p] = (ext, sz)
            i += L
    walk(struct.unpack_from('<I', root, 2)[0], struct.unpack_from('<I', root, 10)[0], '')
    return out
