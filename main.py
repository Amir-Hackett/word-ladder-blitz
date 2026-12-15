import gc
import os

gc.disable()  # no reference cycles are made; skip collector passes

# Words are read as bytes and handled as big-endian ints, one byte per letter.
# For a position p, (w & inv) blanks that letter and (w & inv) | (c << sh)
# puts letter c there, so a word's candidates at p come from one C-level map.

FB = int.from_bytes


def masks(L, cols=None):
    full = (1 << (8 * L)) - 1
    out = []
    for p in range(L):
        sh = 8 * (L - 1 - p)
        cs = range(97, 123) if cols is None else cols[p]
        out.append((full ^ (0xFF << sh), [c << sh for c in cs]))
    return out


FULL = [None, None, None] + [masks(L) for L in range(3, 9)]


def solve(L, s, g, words):
    """Exact shortest chain length by search from both ends.

    The smaller frontier is grown a whole level at a time. d holds every word
    not yet expanded by either side, so it holds both current frontiers and
    every unvisited word. Growing side A from depth da: a neighbour of A's
    frontier that lies in B's frontier (depth db) gives da + 1 + db. No
    shorter chain can exist, since every pair of words at A-depth <= da and
    B-depth <= db that are adjacent or equal would have been seen at an
    earlier level, and every meeting within this level has the same total,
    so stopping at the first one is exact.
    """
    if s == g:
        return 0
    n = len(words)
    d = set(map(FB, words))
    if n <= 5000:
        # letters that appear in each column only
        M = masks(L, [set(c) for c in zip(*words)])
    else:
        M = FULL[L]
    fa = {FB(s)}
    fb = {FB(g)}
    da = db = 0
    budget = n * L // 1024 + 16
    expanded = found = 0
    CI = None
    while True:
        if len(fa) > len(fb):
            fa, fb = fb, fa
            da, db = db, da
        d -= fa
        nx = set()
        upd = nx.update
        has = d.__contains__
        meet = fb.isdisjoint
        if CI is None:
            for w in fa:
                r = set()
                u = r.update
                for inv, dl in M:
                    u(filter(has, map((w & inv).__or__, dl)))
                if r:
                    if not meet(r):
                        return da + 1 + db
                    upd(r)
            expanded += len(fa)
            found += len(nx)
            if expanded > budget and found < 3 * expanded:
                # sparse graph searched widely: count each position's keys
                # over the words not yet expanded (d), then only try
                # positions where another such word shares the key. Each
                # word expanded from here on is in d now, so it is counted
                # once and taken off its keys' counts as it is expanded; a
                # count never falls below the number of words of d with
                # that key, so no neighbour is skipped. (Imported here:
                # most batches never need it.)
                from collections import Counter
                CI = []
                for inv, dl in M:
                    c = Counter(map(inv.__and__, d))
                    CI.append((c.__getitem__, c.__setitem__, inv, dl))
        else:
            for w in fa:
                r = set()
                u = r.update
                for get, put, inv, dl in CI:
                    k = w & inv
                    c = get(k) - 1
                    if c > 0:
                        put(k, c)
                        u(filter(has, map(k.__or__, dl)))
                if r:
                    if not meet(r):
                        return da + 1 + db
                    upd(r)
        if not nx:
            return -1
        fa = nx
        da += 1


def main():
    in_dir = os.environ.get("MAKEFUN_INPUT_DIR") or "/input"
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    name = [f for f in os.listdir(in_dir) if f.endswith(".in")][0]
    with open(os.path.join(in_dir, name), "rb") as f:
        tok = f.read().split()
    t = int(tok[0])
    i = 1
    out = []
    for _ in range(t):
        L = int(tok[i])
        n = int(tok[i + 1])
        s = tok[i + 2]
        g = tok[i + 3]
        i += 4 + n
        if s == g:
            out.append("0")
        elif n <= 2:
            # start and target are both in the dictionary, so it is exactly
            # them: one step when they differ in one letter, else no chain
            out.append("1" if sum(a != b for a, b in zip(s, g)) == 1 else "-1")
        else:
            out.append(str(solve(L, s, g, tok[i - n:i])))
    with open(os.path.join(out_dir, name[:-3] + ".out"), "w") as f:
        f.write("\n".join(out) + "\n")
    # the file is written and closed: skip interpreter teardown
    os._exit(0)


main()
