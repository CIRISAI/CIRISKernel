import sys; sys.path.insert(0, sys.argv[1])
import check_root as CR, root as RT
B, nxt, RD = CR.B, CR.nxt, CR.RD
def run(label, H, b1s, b2s, extra=(), grants=(), acks=("b1", "b2")):
    b0 = B("b0", CR.F, 0, H, seats=("n1",))
    hx = ("h1x",) + tuple(H[1:])
    rec = {k: "r:" + k for k in hx}
    b1 = nxt("b1", "b0", hx, b1s, recovery=rec, rotates=("h1", "h1x"))
    b2 = nxt("b2", "b0", H, b2s, seats=("n1", "n2"))
    R = RT.Root(CR.resign([b0, b1, b2] + list(extra)), (), grants)
    rd = RD(anchor="b0", acks=acks)
    print(label, "| counted b1,b2:", R.counted("b1")[0], R.counted("b2")[0], "| heads", R.heads(rd), "| in force", R.in_force(rd))
    return R, rd
H4 = ("h1", "h2", "h3", "h4")
run("Q1 3 holders, b2 by h2 h3 (no h1)", CR.H3, ("h1", "h2"), ("h2", "h3"))
run("Q3 3 holders, b2 by h1 h2 (H1 self-fork)", CR.H3, ("h1", "h2"), ("h1", "h2"))
R, rd = run("Q2 4 holders, b2 by h2 h3 h4", H4, ("h1", "h2", "h3"), ("h2", "h3", "h4"))
for sig in (("h2", "h3"), ("h2", "h3", "h4")):
    g = RT.grant("gx", "b1", "u", "room", sig, names=())
    g = dict(g, names=("b1", "b2")) if "names" in g else g
    print(sig, {k: g.get(k) for k in ("bundle", "names")})
print("---")
for H, s1, s2 in ((CR.H3, ("h1", "h2"), ("h2", "h3")), (H4, ("h1", "h2", "h3"), ("h2", "h3", "h4"))):
    b0 = B("b0", CR.F, 0, H, seats=("n1",))
    hx = ("h1x",) + tuple(H[1:])
    b1 = nxt("b1", "b0", hx, s1, recovery={k: "r:" + k for k in hx}, rotates=("h1", "h1x"))
    b2 = nxt("b2", "b0", H, s2, seats=("n1", "n2"))
    R = RT.Root(CR.resign([b0, b1, b2]), (), ())
    print(len(H), "fold(b1,b2) =", sorted(R.fold(("b1", "b2"))[0]))
    for acks in ((), ("b1",), ("b2",), ("b1", "b2")):
        rd = RD(anchor="b0", acks=acks)
        print("   acks", acks, "heads", R.heads(rd), "holders", sorted(R.in_force(rd)[0]), "no_say", sorted(R.no_say(rd) or ()))
print("--- grants")
for n, H, s1, s2 in ((3, CR.H3, ("h1", "h2"), ("h2", "h3")), (5, CR.H5, ("h1", "h2", "h3"), ("h2", "h3", "h4"))):
    b0 = B("b0", CR.F, 0, H, seats=("n1",))
    hx = ("h1x",) + tuple(H[1:])
    b1 = nxt("b1", "b0", hx, s1, recovery={k: "r:" + k for k in hx}, rotates=("h1", "h1x"))
    b2 = nxt("b2", "b0", H, s2, seats=("n1", "n2"))
    for sig in (H[1:1 + (n - 1) // 2], H[1:2 + (n - 1) // 2]):
        g = RT.grant("gx", "b1", "u", "room", sig, names=("b1", "b2"))
        R = RT.Root(CR.resign([b0, b1, b2]), (), (g,))
        print(n, "fold", sorted(R.fold(("b1", "b2"))[0]), "grant by", sig, "row", R.grant_row("gx"), "in force (acks both)", R.grant_in_force("gx", RD(anchor="b0", acks=("b1", "b2"))), "(no ack)", R.grant_in_force("gx", RD(anchor="b0")))
