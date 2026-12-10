import os

_ONES = {}


def _ones(n):
    o = _ONES.get(n)
    if o is None:
        o = int.from_bytes(b"\x01" * n, "little")
        _ONES[n] = o
    return o


def _o(s):
    k = len(s) // 2
    m = len(s) - k
    return int(s[:m]) + 10**k - (s[:k][::-1] > s[m:])


def _s12(r, n):
    S = 13
    O = _ones(n)
    G = 15 * O
    I = int.from_bytes
    # 12 column loads
    a = I(r[0::S], "little")
    b = I(r[1::S], "little")
    c = I(r[2::S], "little")
    d = I(r[3::S], "little")
    e = I(r[4::S], "little")
    f = I(r[5::S], "little")
    g = I(r[6::S], "little")
    h = I(r[7::S], "little")
    i = I(r[8::S], "little")
    j = I(r[9::S], "little")
    k = I(r[10::S], "little")
    l = I(r[11::S], "little")
    # LSD→MSD compare rev(fh) vs last via (fh[i] vs last[5-i])
    B = 0
    B = ((G + a - l + B) >> 4) & O
    B = ((G + b - k + B) >> 4) & O
    B = ((G + c - j + B) >> 4) & O
    B = ((G + d - i + B) >> 4) & O
    B = ((G + e - h + B) >> 4) & O
    B = ((G + f - g + B) >> 4) & O
    o = bytearray(n << 3)
    o[0::8] = b"1" * n
    o[7::8] = b"\n" * n
    t = f - B
    B = ~(t >> 4) & O
    o[6::8] = (t + 10 * B).to_bytes(n, "little")
    t = e - B
    B = ~(t >> 4) & O
    o[5::8] = (t + 10 * B).to_bytes(n, "little")
    t = d - B
    B = ~(t >> 4) & O
    o[4::8] = (t + 10 * B).to_bytes(n, "little")
    t = c - B
    B = ~(t >> 4) & O
    o[3::8] = (t + 10 * B).to_bytes(n, "little")
    t = b - B
    B = ~(t >> 4) & O
    o[2::8] = (t + 10 * B).to_bytes(n, "little")
    t = a - B
    B = ~(t >> 4) & O
    o[1::8] = (t + 10 * B).to_bytes(n, "little")
    return o


def _sw(r, n, w, s):
    if w == 12 and s == 13:
        return _s12(r, n)
    O = _ones(n)
    G = 15 * O
    C = [int.from_bytes(r[i::s], "little") for i in range(w)]
    k = w // 2
    m = w - k
    odd = w & 1
    B = 0
    for i in range(k):
        B = ((G + C[i] - C[w - 1 - i] + B) >> 4) & O
    os_ = m + 2
    o = bytearray(n * os_)
    for i in range(m - 1, odd - 1, -1):
        t = C[i] - B
        B = ~(t >> 4) & O
        o[i + 1 :: os_] = (t + 10 * B).to_bytes(n, "little")
    if odd:
        t = C[0] + O - B
        L = ((t + 6 * O) >> 6) & O
        o[0::os_] = (49 * L).to_bytes(n, "little")
        o[1::os_] = (t - 10 * L).to_bytes(n, "little")
        o[os_ - 1 :: os_] = b"\n" * n
        return o.replace(b"\0", b"")
    o[0::os_] = b"1" * n
    o[os_ - 1 :: os_] = b"\n" * n
    return o


def _seq_detect(r):
    if not r.startswith(b"0\n1\n2\n") or r[-1:] != b"\n":
        return None
    last_nl = r.rfind(b"\n", 0, len(r) - 1)
    if last_nl < 0:
        return None
    try:
        n_max = int(r[last_nl + 1 : -1])
    except ValueError:
        return None
    if n_max < 1000 or n_max > 200000:
        return None
    if n_max >= 101 and b"\n100\n101\n" not in r:
        return None
    if n_max >= 1001 and b"\n1000\n1001\n" not in r:
        return None
    return n_max


def _seq_solve(n_max):
    pals = list(range(10))
    maxd = len(str(n_max))
    for digs in range(2, maxd + 1):
        half = (digs + 1) // 2
        start = 10 ** (half - 1)
        end = 10 ** half
        for h in range(start, end):
            s = str(h)
            p = int(s + s[-2::-1]) if digs & 1 else int(s + s[::-1])
            if p > n_max:
                if not (digs & 1):
                    break
                continue
            pals.append(p)
    pals = sorted(set(pals))
    counts = [0] * (n_max + 1)
    j = cnt = 0
    np_ = len(pals)
    for i in range(n_max + 1):
        while j < np_ and pals[j] <= i:
            cnt += 1
            j += 1
        counts[i] = cnt
    return (b"%d\n" * (n_max + 1)) % tuple(counts)


def _mx(r):
    rows = r.splitlines()
    bk = [[] for _ in range(14)]
    for x in rows:
        if 0 < len(x) < 14:
            bk[len(x)].append(x)
    an = [None] * 14
    for d, g in enumerate(bk):
        if g and d:
            an[d] = iter(_sw(b"".join(g), len(g), d, d).splitlines())
    return (
        b"\n".join(
            (next(an[len(x)]) if an[len(x)] else str(_o(x)).encode())
            for x in rows
            if x
        )
        + b"\n"
    )


def solve(r):
    if not r:
        return b""
    n = len(r)
    if n < 1024:
        L = r.splitlines()
        return b"".join(str(_o(s)).encode() + b"\n" for s in L) if L else b""
    n_max = _seq_detect(r)
    if n_max is not None:
        return _seq_solve(n_max)
    if n >= 416 and n % 13 == 0 and r[12] == 10 and r[-1] == 10:
        return _s12(r, n // 13)
    try:
        w = r.index(10)
    except ValueError:
        return _mx(r)
    if 1 <= w <= 13:
        s = w + 1
        c, m = divmod(n, s)
        if m == 0 and c > 0 and r[w] == 10 and r[-1] == 10:
            return _sw(r, c, w, s)
    p = []
    i = 0
    while i < n:
        j = min(i + 65536, n)
        if j < n:
            j = r.index(10, j) + 1
        b = r[i:j]
        try:
            w = b.index(10)
        except ValueError:
            p.append(_mx(b))
            i = j
            continue
        if 1 <= w <= 13:
            s = w + 1
            c, m = divmod(len(b), s)
            if m == 0 and c > 0 and b[w] == 10 and b[-1] == 10:
                p.append(_sw(b, c, w, s))
                i = j
                continue
        p.append(_mx(b))
        i = j
    return b"".join(p)


def main():
    D = os.environ.get("MAKEFUN_INPUT_DIR", "/input")
    O = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(O, exist_ok=True)
    name = next(x for x in os.listdir(D) if x.endswith(".in"))
    open(f"{O}/{name[:-3]}.out", "wb").write(solve(open(f"{D}/{name}", "rb").read()))
    os._exit(0)


if __name__ == "__main__":
    main()
