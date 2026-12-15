import os
from collections import deque

LETTERS = "abcdefghijklmnopqrstuvwxyz"


def bfs(s, g, words):
    if s == g:
        return 0
    d = set(words)
    d.discard(s)
    q = deque([s])
    dist = {s: 0}
    while q:
        w = q.popleft()
        nd = dist[w] + 1
        for p in range(len(w)):
            pre = w[:p]
            suf = w[p + 1:]
            for c in LETTERS:
                v = pre + c + suf
                if v in d:
                    if v == g:
                        return nd
                    d.discard(v)
                    dist[v] = nd
                    q.append(v)
    return -1


def main():
    in_dir = os.environ.get("MAKEFUN_INPUT_DIR") or "/input"
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    name = [f for f in os.listdir(in_dir) if f.endswith(".in")][0]
    with open(os.path.join(in_dir, name)) as f:
        tok = f.read().split()
    t = int(tok[0])
    i = 1
    out = []
    for _ in range(t):
        n = int(tok[i + 1])
        s = tok[i + 2]
        g = tok[i + 3]
        words = tok[i + 4:i + 4 + n]
        i += 4 + n
        out.append(str(bfs(s, g, words)))
    with open(os.path.join(out_dir, name[:-3] + ".out"), "w") as f:
        f.write("\n".join(out) + "\n")


main()
