"""Perjury puzzle checker. Reads each statement as the player sees it (the English text),
tries all 512 boards, and confirms exactly one fits and that every liar's "truth" line is
the exact opposite of their statement.

Usage (from the tools/ folder):
    python3 verify.py                 # checks data/puzzles-source.json
    python3 verify.py data/new.json   # checks a new batch
"""
import json, re, sys
RN=["top row","middle row","bottom row"]; CN=["left column","middle column","right column"]
ROWS=[[r*3+c for c in range(3)] for r in range(3)]; COLS=[[r*3+c for r in range(3)] for c in range(3)]
LINES=ROWS+COLS+[[0,4,8],[2,4,6]]
def rc(i): return divmod(i,3)
def nb(i):
    r,c=rc(i); return [rr*3+cc for rr in range(r-1,r+2) for cc in range(c-1,c+2) if 0<=rr<3 and 0<=cc<3 and (rr,cc)!=(r,c)]
ADJ=[(a,b) for a in range(9) for b in range(a+1,9) if abs(rc(a)[0]-rc(b)[0])+abs(rc(a)[1]-rc(b)[1])==1]
LN=r"(top row|middle row|bottom row|left column|middle column|right column)"
def parse(t,i,P):
    names=P["names"]; jobs=P["jobs"]; idx=names.index
    line=lambda s: ROWS[RN.index(s)] if s in RN else COLS[CN.index(s)]
    jg=lambda s: [k for k in range(9) if jobs[k]+"s"==s]
    def dg(d,w):
        r,c=rc(w)
        return {"above":[rr*3+c for rr in range(r)],"below":[rr*3+c for rr in range(r+1,3)],"left":[r*3+cc for cc in range(c)],"right":[r*3+cc for cc in range(c+1,3)]}[d]
    n=lambda g,L: sum(1 for x in g if x in L)
    G=lambda w: ROWS if w.startswith("row") else COLS
    d1=lambda s: s.replace("to my ","").replace(" me","")
    d3=lambda s: s.replace("to the ","").replace(" of","")
    pats=[
    (rf"The {LN} has no liars\.", lambda m: lambda L: n(line(m[1]),L)==0),
    (rf"The {LN} has at least one liar\.", lambda m: lambda L: n(line(m[1]),L)>=1),
    (rf"The {LN} is all liars\.", lambda m: lambda L: n(line(m[1]),L)==3),
    (rf"The {LN} has at least one honest person\.", lambda m: lambda L: n(line(m[1]),L)<3),
    (rf"The {LN} has exactly (\d) liars?\.", lambda m: lambda L: n(line(m[1]),L)==int(m[2])),
    (rf"The {LN} does not have exactly (\d) liars?\.", lambda m: lambda L: n(line(m[1]),L)!=int(m[2])),
    (rf"The {LN} has more liars than the {LN}\.", lambda m: lambda L: n(line(m[1]),L)>n(line(m[2]),L)),
    (rf"The {LN} does not have more liars than the {LN}\.", lambda m: lambda L: not n(line(m[1]),L)>n(line(m[2]),L)),
    (rf"The {LN} and the {LN} have the same number of liars\.", lambda m: lambda L: n(line(m[1]),L)==n(line(m[2]),L)),
    (rf"The {LN} and the {LN} have different numbers of liars\.", lambda m: lambda L: n(line(m[1]),L)!=n(line(m[2]),L)),
    (r"I have exactly (\d) liar neighbors?\.", lambda m: lambda L: n(nb(i),L)==int(m[1])),
    (r"(\w+) does not have exactly (\d) liar neighbors?\.", lambda m: lambda L: n(nb(idx(m[1])),L)!=int(m[2])),
    (r"I have at least (\d) liar neighbors\.", lambda m: lambda L: n(nb(i),L)>=int(m[1])),
    (r"(\w+) has fewer than (\d) liar neighbors\.", lambda m: lambda L: n(nb(idx(m[1])),L)<int(m[2])),
    (r"More of my neighbors are liars than honest\.", lambda m: lambda L: 2*n(nb(i),L)>len(nb(i))),
    (r"(\w+) does not have more liar neighbors than honest neighbors\.", lambda m: lambda L: not 2*n(nb(idx(m[1])),L)>len(nb(idx(m[1])))),
    (r"(\w+) has more liar neighbors than I do\.", lambda m: lambda L: n(nb(idx(m[1])),L)>n(nb(i),L)),
    (r"(\w+) does not have more liar neighbors than (\w+)\.", lambda m: lambda L: not n(nb(idx(m[1])),L)>n(nb(idx(m[2])),L)),
    (r"All 3 (\w+s) are honest\.", lambda m: lambda L: n(jg(m[1]),L)==0),
    (r"At least one of the 3 (\w+s) is a liar\.", lambda m: lambda L: n(jg(m[1]),L)>=1),
    (r"All 3 (\w+s) are liars\.", lambda m: lambda L: n(jg(m[1]),L)==3),
    (r"At least one of the 3 (\w+s) is honest\.", lambda m: lambda L: n(jg(m[1]),L)<3),
    (r"Exactly (\d) of the 3 (\w+s) (?:is a liar|are liars)\.", lambda m: lambda L: n(jg(m[2]),L)==int(m[1])),
    (r"The number of liars among the 3 (\w+s) is not (\d)\.", lambda m: lambda L: n(jg(m[1]),L)!=int(m[2])),
    (r"The 3 (\w+s) are all the same: all honest or all liars\.", lambda m: lambda L: n(jg(m[1]),L) in (0,3)),
    (r"The 3 (\w+s) are not all the same\.", lambda m: lambda L: n(jg(m[1]),L) in (1,2)),
    (r"The (\w+s) have more liars than the (\w+s)\.", lambda m: lambda L: n(jg(m[1]),L)>n(jg(m[2]),L)),
    (r"The (\w+s) do not have more liars than the (\w+s)\.", lambda m: lambda L: not n(jg(m[1]),L)>n(jg(m[2]),L)),
    (r"(\w+) and I are the same: both honest or both liars\.", lambda m: lambda L: (idx(m[1]) in L)==(i in L)),
    (r"Exactly one of (\w+) and me is a liar\.", lambda m: lambda L: (idx(m[1]) in L)!=(i in L)),
    (r"(\w+) and (\w+) are the same: both honest or both liars\.", lambda m: lambda L: (idx(m[1]) in L)==(idx(m[2]) in L)),
    (r"Exactly one of (\w+) and (\w+) is a liar\.", lambda m: lambda L: (idx(m[1]) in L)!=(idx(m[2]) in L)),
    (r"Exactly (\d) of (\w+), (\w+) and (\w+) (?:is a liar|are liars)\.", lambda m: lambda L: n([idx(m[2]),idx(m[3]),idx(m[4])],L)==int(m[1])),
    (r"The number of liars among (\w+), (\w+) and (\w+) is not (\d)\.", lambda m: lambda L: n([idx(m[1]),idx(m[2]),idx(m[3])],L)!=int(m[4])),
    (r"(\w+) and (\w+) are both liars\.", lambda m: lambda L: idx(m[1]) in L and idx(m[2]) in L),
    (r"At least one of (\w+) and (\w+) is honest\.", lambda m: lambda L: not(idx(m[1]) in L and idx(m[2]) in L)),
    (r"At least one of (\w+) and (\w+) is a liar\.", lambda m: lambda L: idx(m[1]) in L or idx(m[2]) in L),
    (r"(\w+) and (\w+) are both honest\.", lambda m: lambda L: not(idx(m[1]) in L or idx(m[2]) in L)),
    (r"There are exactly (\d) liars in total\.", lambda m: lambda L: len(L)==int(m[1])),
    (r"The total number of liars is not (\d)\.", lambda m: lambda L: len(L)!=int(m[1])),
    (r"The total number of liars is (odd|even)\.", lambda m: lambda L: len(L)%2==(m[1]=="odd")),
    (r"There are more liars than honest people\.", lambda m: lambda L: len(L)>=5),
    (r"There are more honest people than liars\.", lambda m: lambda L: len(L)<=4),
    (r"Exactly (\d) of the 4 corners (?:is a liar|are liars)\.", lambda m: lambda L: n([0,2,6,8],L)==int(m[1])),
    (r"The number of liars in the 4 corners is not (\d)\.", lambda m: lambda L: n([0,2,6,8],L)!=int(m[1])),
    (r"No two liars are side by side\.", lambda m: lambda L: not any(a in L and b in L for a,b in ADJ)),
    (r"At least two liars are side by side\.", lambda m: lambda L: any(a in L and b in L for a,b in ADJ)),
    (r"No two honest people are side by side\.", lambda m: lambda L: not any(a not in L and b not in L for a,b in ADJ)),
    (r"At least two honest people are side by side\.", lambda m: lambda L: any(a not in L and b not in L for a,b in ADJ)),
    (r"Every (row|column) has at least one liar\.", lambda m: lambda L: all(n(g,L)>=1 for g in G(m[1]))),
    (r"At least one (row|column) has no liars\.", lambda m: lambda L: any(n(g,L)==0 for g in G(m[1]))),
    (r"Every (row|column) has at least one honest person\.", lambda m: lambda L: all(n(g,L)<3 for g in G(m[1]))),
    (r"At least one (row|column) is all liars\.", lambda m: lambda L: any(n(g,L)==3 for g in G(m[1]))),
    (r"Some row, column or diagonal is all (liars|honest)\.", lambda m: lambda L: any(n(g,L)==(3 if m[1]=="liars" else 0) for g in LINES)),
    (r"No row, column or diagonal is all (liars|honest)\.", lambda m: lambda L: not any(n(g,L)==(3 if m[1]=="liars" else 0) for g in LINES)),
    (r"The three (rows|columns) all have different numbers of liars\.", lambda m: lambda L: len({n(g,L) for g in G(m[1])})==3),
    (r"At least two (rows|columns) have the same number of liars\.", lambda m: lambda L: len({n(g,L) for g in G(m[1])})<3),
    (r"The three (rows|columns) all have the same number of liars\.", lambda m: lambda L: len({n(g,L) for g in G(m[1])})==1),
    (r"The three (rows|columns) do not all have the same number of liars\.", lambda m: lambda L: len({n(g,L) for g in G(m[1])})>1),
    (r"Both people (above me|below me|to my left|to my right) are (honest|liars)\.", lambda m: lambda L: n(dg(d1(m[1]),i),L)==(0 if m[2]=="honest" else 2)),
    (r"At least one of the 2 people (above|below|to the left of|to the right of) (\w+) is (a liar|honest)\.", lambda m: lambda L: (n(dg(d3(m[1]),idx(m[2])),L)>=1) if m[3]=="a liar" else (n(dg(d3(m[1]),idx(m[2])),L)<2)),
    (r"Exactly one of the 2 people (above me|below me|to my left|to my right) is a liar\.", lambda m: lambda L: n(dg(d1(m[1]),i),L)==1),
    (r"The 2 people (above|below|to the left of|to the right of) (\w+) are the same: both honest or both liars\.", lambda m: lambda L: n(dg(d3(m[1]),idx(m[2])),L)!=1),
    ]
    for pat,fn in pats:
        m=re.fullmatch(pat,t)
        if m: return fn(m)
    raise ValueError("unparsed: "+t)
def check(P):
    f=[parse(s["text"],i,P) for i,s in enumerate(P["stmts"])]; g=[parse(s["neg"],i,P) for i,s in enumerate(P["stmts"])]
    sols=[]; negok=True
    for a in range(512):
        L={i for i in range(9) if a>>i&1}; tv=[fi(L) for fi in f]
        if any(g[i](L)==tv[i] for i in range(9)): negok=False
        if (a>>P["start"]&1)!=(P["sol"]>>P["start"]&1): continue
        if all(tv[i]==(i not in L) for i in range(9)): sols.append(a)
    return sols==[P["sol"]], negok
if __name__=="__main__":
    import os
    here=os.path.dirname(os.path.abspath(__file__))
    files=sys.argv[1:] or [os.path.join(here,"data","puzzles-source.json")]
    bad=0; seen=set()
    for f in files:
        for P in json.load(open(f)):
            pid=P.get("id") or "n%d"%P["seed"]
            unique,negok=check(P)
            dup=pid in seen; seen.add(pid)
            ok=unique and negok and not dup
            bad+=not ok
            print(pid,"PASS" if ok else "FAIL", "" if ok else "(one solution: %s, truth lines correct: %s, duplicate id: %s)"%(unique,negok,dup))
    print("%d puzzles checked, %d failed"%(len(seen),bad))
    sys.exit(1 if bad else 0)
