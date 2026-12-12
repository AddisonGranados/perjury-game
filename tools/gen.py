"""Perjury puzzle generator.

Usage (from the tools/ folder):
    python3 gen.py <first_seed> <count> <seconds_per_puzzle> <out.json> [min_open] [max_open]

Each seed gives one puzzle with exactly one solution. The generator then spends
<seconds_per_puzzle> making it harder while keeping it unique. "open" is how many
statements have to be combined for the very first deduction; pass min_open / max_open
to keep only puzzles in that range (others are skipped).
Needs only Python 3.8+ (no packages).
"""
import random, sys, json, time

def bc(v): return bin(v).count('1')   # works on Python older than 3.10

N = 9
A = 1 << N
ALL = (1 << A) - 1
LV = []
for i in range(N):
    v = 0
    for a in range(A):
        if (a >> i) & 1: v |= 1 << a
    LV.append(v)
HV = [ALL ^ v for v in LV]

ROWS = [[r * 3 + c for c in range(3)] for r in range(3)]
COLS = [[r * 3 + c for r in range(3)] for c in range(3)]
DIAGS = [[0, 4, 8], [2, 4, 6]]
RN = ["top row", "middle row", "bottom row"]
CN = ["left column", "middle column", "right column"]
CORNERS = [0, 2, 6, 8]
def rc(i): return divmod(i, 3)
def nbs(i):
    r, c = rc(i)
    return [rr * 3 + cc for rr in range(r - 1, r + 2) for cc in range(c - 1, c + 2)
            if 0 <= rr < 3 and 0 <= cc < 3 and (rr, cc) != (r, c)]
NB = [nbs(i) for i in range(N)]
ADJ = [(a, b) for a in range(N) for b in range(a + 1, N)
       if abs(rc(a)[0] - rc(b)[0]) + abs(rc(a)[1] - rc(b)[1]) == 1]
def direction(i, d):
    r, c = rc(i)
    return {"above": [rr * 3 + c for rr in range(r)], "below": [rr * 3 + c for rr in range(r + 1, 3)],
            "left": [r * 3 + cc for cc in range(c)], "right": [r * 3 + cc for cc in range(c + 1, 3)]}[d]

_cc = {}
def counts(group):
    key = tuple(sorted(group))
    if key in _cc: return _cc[key]
    cnt = [ALL]
    for c in key:
        new = [0] * (len(cnt) + 1)
        for n, v in enumerate(cnt):
            new[n] |= v & HV[c]; new[n + 1] |= v & LV[c]
        cnt = new
    _cc[key] = cnt
    return cnt
def more(g1, g2):
    c1, c2 = counts(g1), counts(g2); v = 0
    for a in range(len(c1)):
        for b in range(len(c2)):
            if a > b: v |= c1[a] & c2[b]
    return v
def same(g1, g2):
    c1, c2 = counts(g1), counts(g2); v = 0
    for a in range(min(len(c1), len(c2))): v |= c1[a] & c2[a]
    return v
def cap(s): return s[0].upper() + s[1:]

JOBS = ["Baker", "Pilot", "Nurse", "Judge", "Chef", "Farmer", "Painter", "Coder", "Singer", "Guard",
        "Clerk", "Diver", "Barber", "Tailor", "Miner", "Florist", "Drummer", "Plumber"]
NAMES = ["Ada", "Ben", "Cleo", "Dev", "Elsa", "Finn", "Gia", "Hugo", "Ines", "Jude", "Kai", "Lena", "Milo",
         "Nora", "Otis", "Pia", "Quinn", "Rosa", "Seth", "Tess", "Uma", "Vince", "Wren", "Xavi", "Yara", "Zeke",
         "Abel", "Bree", "Cole", "Dana", "Eli", "Faye", "Gus", "Hana", "Ivan", "June", "Knox", "Lila", "Moe",
         "Nell", "Owen", "Posy", "Remy", "Sage", "Theo", "Vera", "Wade", "Zara"]

class P:
    def __init__(self, rng):
        self.rng = rng
        self.names = rng.sample(NAMES, N)
        self.jobs = rng.sample(JOBS, 3)
        lst = [0, 0, 0, 1, 1, 1, 2, 2, 2]; rng.shuffle(lst)
        self.jobidx = lst
        self.jg = [[i for i in range(N) if lst[i] == j] for j in range(3)]

FAMS = ["linex", "linecmp", "nbx", "nbmaj", "nbcmp", "jobx", "jobmatch", "jobcmp", "pair", "selfpair", "trio",
        "both", "total", "corners", "adj", "every", "ttt", "distinct", "dir"]
WTS = [8, 7, 8, 3, 6, 7, 4, 6, 5, 2, 5, 4, 5, 5, 5, 6, 6, 5, 4]

def gen_stmt(p, i):
    rng = p.rng; nm = p.names; me = nm[i]
    fam = rng.choices(FAMS, WTS)[0]
    others = [x for x in range(N) if x != i]
    S = lambda fam, text, neg, vec: dict(fam=fam, text=text, neg=neg, vec=vec)
    if fam == "linex":
        rows = rng.random() < .5; k = rng.randrange(3); n = rng.choice([0, 1, 1, 1, 2, 2, 2, 3])
        g, lab = (ROWS[k], RN[k]) if rows else (COLS[k], CN[k])
        v = counts(g)[n]
        if n == 0: return S("line", f"The {lab} has no liars.", f"The {lab} has at least one liar.", v)
        if n == 3: return S("line", f"The {lab} is all liars.", f"The {lab} has at least one honest person.", v)
        w = "liar" if n == 1 else "liars"
        return S("line", f"The {lab} has exactly {n} {w}.", f"The {lab} does not have exactly {n} {w}.", v)
    if fam == "linecmp":
        rows = rng.random() < .5; a, b = rng.sample(range(3), 2)
        G, L = (ROWS, RN) if rows else (COLS, CN)
        if rng.random() < .65:
            return S("linecmp", f"The {L[a]} has more liars than the {L[b]}.",
                     f"The {L[a]} does not have more liars than the {L[b]}.", more(G[a], G[b]))
        a, b = min(a, b), max(a, b)
        return S("linecmp", f"The {L[a]} and the {L[b]} have the same number of liars.",
                 f"The {L[a]} and the {L[b]} have different numbers of liars.", same(G[a], G[b]))
    if fam == "nbx":
        g = NB[i]; m = len(g)
        if rng.random() < .65:
            n = rng.randrange(1, m)
            w = "neighbor" if n == 1 else "neighbors"
            return S("nb", f"I have exactly {n} liar {w}.", f"{me} does not have exactly {n} liar {w}.", counts(g)[n])
        n = rng.randrange(2, m); c = counts(g); v = 0
        for x in range(n, m + 1): v |= c[x]
        return S("nb", f"I have at least {n} liar neighbors.", f"{me} has fewer than {n} liar neighbors.", v)
    if fam == "nbmaj":
        g = NB[i]; c = counts(g); m = len(g); v = 0
        for x in range(m + 1):
            if x > m - x: v |= c[x]
        return S("nb", "More of my neighbors are liars than honest.",
                 f"{me} does not have more liar neighbors than honest neighbors.", v)
    if fam == "nbcmp":
        a = rng.choice(others)
        return S("nbcmp", f"{nm[a]} has more liar neighbors than I do.",
                 f"{nm[a]} does not have more liar neighbors than {me}.", more(NB[a], NB[i]))
    if fam == "jobx":
        j = rng.randrange(3); g = p.jg[j]; jn = p.jobs[j] + "s"; n = rng.choice([0, 1, 1, 1, 2, 2, 2, 3])
        v = counts(g)[n]
        if n == 0: return S("job", f"All 3 {jn} are honest.", f"At least one of the 3 {jn} is a liar.", v)
        if n == 3: return S("job", f"All 3 {jn} are liars.", f"At least one of the 3 {jn} is honest.", v)
        return S("job", f"Exactly {n} of the 3 {jn} {'is a liar' if n == 1 else 'are liars'}.",
                 f"The number of liars among the 3 {jn} is not {n}.", v)
    if fam == "jobmatch":
        j = rng.randrange(3); g = p.jg[j]; jn = p.jobs[j] + "s"; c = counts(g)
        return S("jobmatch", f"The 3 {jn} are all the same: all honest or all liars.",
                 f"The 3 {jn} are not all the same.", c[0] | c[3])
    if fam == "jobcmp":
        a, b = rng.sample(range(3), 2)
        return S("jobcmp", f"The {p.jobs[a]}s have more liars than the {p.jobs[b]}s.",
                 f"The {p.jobs[a]}s do not have more liars than the {p.jobs[b]}s.", more(p.jg[a], p.jg[b]))
    if fam == "pair":
        a, b = rng.sample(others, 2); sm = same([a], [b])
        ts = f"{nm[a]} and {nm[b]} are the same: both honest or both liars."
        td = f"Exactly one of {nm[a]} and {nm[b]} is a liar."
        return S("pair", ts, td, sm) if rng.random() < .5 else S("pair", td, ts, ALL ^ sm)
    if fam == "selfpair":
        a = rng.choice(others); sm = same([a], [i])
        if rng.random() < .5:
            return S("selfpair", f"{nm[a]} and I are the same: both honest or both liars.",
                     f"Exactly one of {nm[a]} and {me} is a liar.", sm)
        return S("selfpair", f"Exactly one of {nm[a]} and me is a liar.",
                 f"{nm[a]} and {me} are the same: both honest or both liars.", ALL ^ sm)
    if fam == "trio":
        a, b, c = rng.sample(others, 3); n = rng.choice([1, 2]); lst = f"{nm[a]}, {nm[b]} and {nm[c]}"
        return S("trio", f"Exactly {n} of {lst} {'is a liar' if n == 1 else 'are liars'}.",
                 f"The number of liars among {lst} is not {n}.", counts([a, b, c])[n])
    if fam == "both":
        a, b = rng.sample(others, 2); k = rng.randrange(3); X, Y = nm[a], nm[b]
        if k == 0: return S("both", f"{X} and {Y} are both liars.", f"At least one of {X} and {Y} is honest.", LV[a] & LV[b])
        if k == 1: return S("both", f"At least one of {X} and {Y} is a liar.", f"{X} and {Y} are both honest.", LV[a] | LV[b])
        return S("both", f"At least one of {X} and {Y} is honest.", f"{X} and {Y} are both liars.", HV[a] | HV[b])
    if fam == "total":
        c = counts(range(N)); k = rng.random()
        if k < .4:
            n = rng.randrange(3, 7)
            return S("total", f"There are exactly {n} liars in total.", f"The total number of liars is not {n}.", c[n])
        if k < .7:
            v = c[1] | c[3] | c[5] | c[7] | c[9]
            if rng.random() < .5: return S("total", "The total number of liars is odd.", "The total number of liars is even.", v)
            return S("total", "The total number of liars is even.", "The total number of liars is odd.", ALL ^ v)
        v = 0
        for x in range(5, 10): v |= c[x]
        return S("total", "There are more liars than honest people.", "There are more honest people than liars.", v)
    if fam == "corners":
        n = rng.randrange(1, 4)
        return S("corners", f"Exactly {n} of the 4 corners {'is a liar' if n == 1 else 'are liars'}.",
                 f"The number of liars in the 4 corners is not {n}.", counts(CORNERS)[n])
    if fam == "adj":
        if rng.random() < .5:
            v = ALL
            for a, b in ADJ: v &= ALL ^ (LV[a] & LV[b])
            return S("adj", "No two liars are side by side.", "At least two liars are side by side.", v)
        v = ALL
        for a, b in ADJ: v &= ALL ^ (HV[a] & HV[b])
        return S("adj", "No two honest people are side by side.", "At least two honest people are side by side.", v)
    if fam == "every":
        rows = rng.random() < .5; G = ROWS if rows else COLS; w = "row" if rows else "column"
        if rng.random() < .5:
            v = ALL
            for g in G: v &= ALL ^ counts(g)[0]
            return S("every", f"Every {w} has at least one liar.", f"At least one {w} has no liars.", v)
        v = ALL
        for g in G: v &= ALL ^ counts(g)[3]
        return S("every", f"Every {w} has at least one honest person.", f"At least one {w} is all liars.", v)
    if fam == "ttt":
        lines = ROWS + COLS + DIAGS
        if rng.random() < .5:
            v = 0
            for g in lines: v |= counts(g)[3]
            return S("ttt", "Some row, column or diagonal is all liars.", "No row, column or diagonal is all liars.", v)
        v = 0
        for g in lines: v |= counts(g)[0]
        return S("ttt", "Some row, column or diagonal is all honest.", "No row, column or diagonal is all honest.", v)
    if fam == "distinct":
        rows = rng.random() < .5; G = ROWS if rows else COLS; w = "rows" if rows else "columns"
        if rng.random() < .6:
            v = 0
            for a in range(4):
                for b in range(4):
                    for c in range(4):
                        if len({a, b, c}) == 3: v |= counts(G[0])[a] & counts(G[1])[b] & counts(G[2])[c]
            return S("distinct", f"The three {w} all have different numbers of liars.",
                     f"At least two {w} have the same number of liars.", v)
        v = 0
        for a in range(4): v |= counts(G[0])[a] & counts(G[1])[a] & counts(G[2])[a]
        return S("distinct", f"The three {w} all have the same number of liars.",
                 f"The three {w} do not all have the same number of liars.", v)
    if fam == "dir":
        ds = [d for d in ("above", "below", "left", "right") if len(direction(i, d)) == 2]
        if not ds: return None
        d = rng.choice(ds); g = direction(i, d); n = rng.randrange(3)
        w1 = {"above": "above me", "below": "below me", "left": "to my left", "right": "to my right"}[d]
        w3 = {"above": f"above {me}", "below": f"below {me}", "left": f"to the left of {me}", "right": f"to the right of {me}"}[d]
        v = counts(g)[n]
        if n == 0: return S("dir", f"Both people {w1} are honest.", f"At least one of the 2 people {w3} is a liar.", v)
        if n == 2: return S("dir", f"Both people {w1} are liars.", f"At least one of the 2 people {w3} is honest.", v)
        return S("dir", f"Exactly one of the 2 people {w1} is a liar.", f"The 2 people {w3} are the same: both honest or both liars.", v)

CAPS = dict(line=2, linecmp=2, nb=2, nbcmp=1, job=2, jobmatch=1, jobcmp=1, pair=1, selfpair=1, trio=1, both=1,
            total=1, corners=1, adj=1, every=1, ttt=1, distinct=1, dir=1)

def stmt_for(p, i, sol, stmts):
    liar = (sol >> i) & 1
    for _ in range(300):
        s = gen_stmt(p, i)
        if not s or s["vec"] == 0 or s["vec"] == ALL: continue
        if ((s["vec"] >> sol) & 1) == liar: continue
        if sum(1 for j, o in enumerate(stmts) if o and j != i and o["fam"] == s["fam"]) >= CAPS[s["fam"]]: continue
        if any(o and j != i and o["text"] == s["text"] for j, o in enumerate(stmts)): continue
        return s
    return None

def cons(i, s): return ALL ^ (s["vec"] ^ HV[i])
def nsol(C, start, sol):
    v = LV[start] if (sol >> start) & 1 else HV[start]
    for c in C: v &= c
    return bc(v)

def rate(C, start, sol, maxk=9):
    known = {start}; K = LV[start] if (sol >> start) & 1 else HV[start]; rounds = []
    while len(known) < N:
        unknown = [j for j in range(N) if j not in known]; found = set()
        for k in range(1, maxk + 1):
            def rec(idx, depth, v):
                if depth == k:
                    for j in unknown:
                        x = v & LV[j]
                        if x == 0 or x == v: found.add(j)
                    return
                for nx in range(idx, N - (k - depth) + 1):
                    w = v & C[nx]
                    if w == v: continue
                    rec(nx + 1, depth + 1, w)
            rec(0, 0, K)
            if found: break
        if not found: return None
        rounds.append((k, len(found)))
        for j in found:
            known.add(j); K &= LV[j] if (sol >> j) & 1 else HV[j]
    return rounds

def lone(C, start, sol):
    """how many candidate boards survive each single clue plus the given tile (bigger = each clue alone says less)"""
    K = LV[start] if (sol >> start) & 1 else HV[start]
    return min(bc(K & c) for c in C)

def score(rounds):
    if rounds is None: return -1
    return sum((k - 1) ** 2 for k, _ in rounds) + 3 * len(rounds)

def build(seed, tlimit):
    rng = random.Random(seed); p = P(rng)
    while True:
        sol = rng.getrandbits(N)
        if 3 <= bc(sol) <= 6: break
    stmts = [None] * N
    for i in range(N):
        stmts[i] = stmt_for(p, i, sol, stmts)
        if stmts[i] is None: return None
    start = rng.randrange(N)
    C = [cons(i, s) for i, s in enumerate(stmts)]
    n = nsol(C, start, sol); tries = 0
    while n > 1:
        tries += 1
        if tries > 5000: return None
        i = rng.randrange(N); s = stmt_for(p, i, sol, stmts)
        if not s: continue
        old = C[i]; C[i] = cons(i, s); m = nsol(C, start, sol)
        if m <= n: stmts[i] = s; n = m
        else: C[i] = old
    best = score(rate(C, start, sol)); t0 = time.time()
    while time.time() - t0 < tlimit:
        i = rng.randrange(N); ns = start
        if rng.random() < .1: ns = rng.randrange(N); s = stmts[i]
        else:
            s = stmt_for(p, i, sol, stmts)
            if not s: continue
        old = C[i]; C[i] = cons(i, s)
        if nsol(C, ns, sol) != 1: C[i] = old; continue
        sc = score(rate(C, ns, sol))
        if sc >= best: best = sc; stmts[i] = s; start = ns
        else: C[i] = old
    return dict(seed=seed, score=best, rounds=rate(C, start, sol), lone=lone(C, start, sol), start=start, sol=sol,
                names=p.names, jobs=[p.jobs[j] for j in p.jobidx],
                stmts=[dict(fam=s["fam"], text=s["text"], neg=s["neg"]) for s in stmts])

if __name__ == "__main__":
    if len(sys.argv) < 5:
        print(__doc__); sys.exit(1)
    seed0, count, tlimit, out = int(sys.argv[1]), int(sys.argv[2]), float(sys.argv[3]), sys.argv[4]
    lo = int(sys.argv[5]) if len(sys.argv) > 5 else 1
    hi = int(sys.argv[6]) if len(sys.argv) > 6 else 9
    res = []
    for sd in range(seed0, seed0 + count):
        r = build(sd, tlimit)
        if not r:
            print(sd, "no unique puzzle from this seed, skipped", flush=True); continue
        opening = r["rounds"][0][0]
        if not lo <= opening <= hi:
            print(sd, "opening needs", opening, "statements, outside range, skipped", flush=True); continue
        r["id"] = "n%d" % sd
        del r["lone"]
        res.append(r)
        print(sd, "score", r["score"], "steps", r["rounds"], flush=True)
        json.dump(res, open(out, "w"), indent=1)
    print("wrote", len(res), "puzzles to", out)
