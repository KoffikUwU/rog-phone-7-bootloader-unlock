#!/usr/bin/env python3
"""ASUS ROG Phone 7 (AI2205) ABL 33.0820.0810.121 — 'Calculate hash' из nonce.

Цепочка реверса (AArch64, адреса = файловые офсеты mod_07.bin):
  0x9f92c  random_num_generator(nonce[0x329d3a])   -> 32 hex-символа + '\0'
  0x9f484  cmd_oem_gen_hash(key_select)             -> MD5(nonce+salt) -> hex32 -> 0x9f1e0
  0x9f1e0  post-mix(1, hex32, out64)                -> 64 hex-символа ('%02x'*32)
  0x9f0c8 / 0x9f154  ARX-миксеры над 4 x u16

Соли (key_select): 1 -> "12345678" (0x30fd64), 2 -> "28825252" (0x30fd6d).
Буфер MD5 = nonce(32 ASCII) + salt(8 ASCII) = 40 байт (strlen в 0x9f5d0 -> 0x20a8).

Использование:  python3 asus_hash.py <nonce32hex> [1|2] [out.bin]
По умолчанию пишет ровно 64 байта ASCII (без '\n') в hash.bin.
"""
import hashlib
import sys

M = 0xFFFF
SALTS = {"1": b"12345678", "2": b"28825252"}


def ror16(v, n):
    v &= M
    return ((v >> n) | (v << (16 - n))) & M


def bswap16(v):
    v &= M
    return ((v & 0xFF) << 8) | (v >> 8)


def mix1(a, b, c, d):
    """0x9f0c8: x0=a (pair0), x1=b (pair1), x2=c (pair2), x3=d (pair3)."""
    t0 = (d + a) & M
    t1 = (t0 + b) & M
    t2 = (d + c) & M
    t3 = (c + b) & M
    q = (ror16(t0, 14) + 6) & M
    r = (ror16(t1, 7) + 7) & M
    s = ror16(t3, 15)
    p = ror16(t2, 12)
    return ((r ^ q) & M, (r ^ s) & M, (p ^ s) & M, (r ^ q ^ p) & M)


def mix2(a, b, c, d):
    """0x9f154: тот же порядок аргументов."""
    t0 = (d + a) & M
    t2 = (d + c) & M
    t3 = (c + b) & M
    w = (b + t0 + 9) & M
    y = (bswap16(t3) + 2) & M
    p13 = (ror16(t2, 13) + 3) & M
    A = ((ror16(t0, 10) + 3) & M) ^ w
    B = w ^ y
    C = p13 ^ y
    D = A ^ p13
    return (A & M, B & M, C & M, D & M)


def _apply_block(buf, base, off, fn):
    p = bytes(buf[base + off: base + off + 8])
    a = p[0] | (p[1] << 8)
    b = p[2] | (p[3] << 8)
    c = p[4] | (p[5] << 8)
    d = p[6] | (p[7] << 8)
    o = fn(a, b, c, d)
    # write-back реверсом: pos0<-o3, pos2<-o2, pos4<-o1, pos6<-o0 (strh = little-endian)
    for k, v in zip((6, 4, 2, 0), o):          # v: o0->off+6, o1->off+4, o2->off+2, o3->off+0
        buf[base + off + k: base + off + k + 2] = v.to_bytes(2, "little")


def calc_hash(nonce_hex32: str, key_select: int = 1) -> str:
    n = nonce_hex32.strip().encode()
    if len(n) != 32:
        raise SystemExit("nonce must be exactly 32 hex chars")
    h = hashlib.md5(n + SALTS[str(key_select)]).hexdigest().encode()  # 32 ASCII hex
    buf = bytearray(h)
    for base in (0, 16):
        _apply_block(buf, base, 0, mix1)   # байты base+0..base+7
        _apply_block(buf, base, 8, mix2)   # байты base+8..base+15
    return buf.hex()                        # 64 ASCII hex-символа


def main():
    if len(sys.argv) < 2:
        raise SystemExit("usage: asus_hash.py <nonce32hex> [1|2] [out.bin]")
    nonce = sys.argv[1]
    key = int(sys.argv[2]) if len(sys.argv) > 2 else 1
    out = sys.argv[3] if len(sys.argv) > 3 else "hash.bin"
    h = calc_hash(nonce, key)
    data = h.encode()
    assert len(data) == 64 and b"\n" not in data
    with open(out, "wb") as f:
        f.write(data)
    print(h)
    print(f"[+] wrote {len(data)} bytes -> {out}", file=sys.stderr)


if __name__ == "__main__":
    main()
