import gc
import os

gc.disable()  # no reference cycles are made; skip collector passes

# The input's letters a..z are translated to the base-32 digits 0..9a..p, so
# int(word, 32) packs a word into 5 bits a letter: up to 6 letters it is an
# int of one 30-bit digit, cheaper to hash, mask and compare than 8 bits a
# letter. For a position p, (w & inv) blanks that letter and
# (w & inv) | (c << sh) puts letter c there, so a word's candidates at p come
# from one C-level map. The translation is one-to-one on letters, so equal
# words stay equal and the letter-by-letter structure is unchanged.

from itertools import repeat

TR = bytes.maketrans(b"abcdefghijklmnopqrstuvwxyz", b"0123456789abcdefghijklmnop")
VAL = {c: int(chr(c), 32) for c in b"0123456789abcdefghijklmnop"}


def masks(L, cols=None):
    full = (1 << (5 * L)) - 1
    out = []
    for p in range(L):
        sh = 5 * (L - 1 - p)
        cs = range(26) if cols is None else [VAL[c] for c in cols[p]]
        out.append((full ^ (0x1F << sh), [c << sh for c in cs]))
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
    d = set(map(int, words, repeat(32)))
    if n <= 5000 and L <= 6:
        # letters that appear in each column only (the scan does not pay
        # for itself on 7- and 8-letter words, whose columns use most letters)
        # column p of the joined words is every L-th byte from p
        j = b"".join(words)
        M = masks(L, [set(j[p::L]) for p in range(L)])
    else:
        M = FULL[L]
    fa = {int(s, 32)}
    fb = {int(g, 32)}
    da = db = 0
    # small sparse cases count keys at once; 3-letter cases are dense
    budget = n * L // 1024 + (16 if L == 3 else 0)
    expanded = found = 0
    CI = None
    while True:
        if len(fa) > len(fb):
            fa, fb = fb, fa
            da, db = db, da
        d -= fa
        nx = set()
        upd = nx.update
        # one C call per probe: the candidates that are words of d
        di = d.intersection
        meet = fb.isdisjoint
        if CI is None:
            for w in fa:
                for inv, dl in M:
                    r = di(map((w & inv).__or__, dl))
                    if r:
                        if not meet(r):
                            return da + 1 + db
                        upd(r)
            expanded += len(fa)
            found += len(nx)
            if expanded > budget and found < 3 * expanded:
                # sparse graph searched widely: positions are taken in
                # groups (pairs from 6 letters up, else single), and each
                # group's key (the word with the group's letters blanked) is
                # counted over the words not yet expanded (d), one dict per
                # group, filled by collections' own C counting helper (the
                # collections package itself costs ~1.7 ms to import, the
                # built-in _collections nothing). A word then only tries a group's
                # positions where another such word shares the group key: a
                # neighbour differing at a position of the group shares it.
                # Each word expanded from here on is in d now, so it is
                # counted once and taken off its keys' counts as it is
                # expanded; a count never falls below the number of words
                # of d with that key, so no neighbour is skipped. (Imported
                # here: most batches never need it.)
                from _collections import _count_elements
                full = (1 << (5 * L)) - 1
                G = 2 if L >= 6 else 1
                CI = []
                for j in range(0, L, G):
                    grp = M[j:j + G]
                    ginv = full
                    for inv, _dl in grp:
                        ginv &= inv
                    c = {}
                    _count_elements(c, map(ginv.__and__, d))
                    CI.append((c.__getitem__, c.__setitem__, ginv, grp))
        else:
            for w in fa:
                for get, put, ginv, grp in CI:
                    k = w & ginv
                    c = get(k) - 1
                    if c > 0:
                        put(k, c)
                        for inv, dl in grp:
                            r = di(map((w & inv).__or__, dl))
                            if r:
                                if not meet(r):
                                    return da + 1 + db
                                upd(r)
                                if c == 1:
                                    # c bounds the other words of d that
                                    # share the group key, and r is one of
                                    # them: the group's other positions
                                    # hold no word of d
                                    break
        if not nx:
            return -1
        fa = nx
        da += 1


def main():
    in_dir = os.environ.get("MAKEFUN_INPUT_DIR") or "/input"
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    name = [f for f in os.listdir(in_dir) if f.endswith(".in")][0]
    with open(os.path.join(in_dir, name), "rb") as f:
        tok = f.read().translate(TR).split()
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
