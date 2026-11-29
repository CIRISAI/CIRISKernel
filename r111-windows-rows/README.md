r111-windows-rows: the root fold and a routine rotation beside a sibling (CIRISVerify #371). Residual in 0.5.0;
the fold-by-identity fix is first in 0.5.1.

Run: python3 -I root_fold_rotation.py <tree>/models/trust_root

Rows: b0 seats h1 h2 h3. b1 on b0 rotates h1 to h1x (signed by h1 and h2). b2, a sibling on b0, keeps h1 (signed by
h2 and h3). Findings at release-0.5.0-wip 4cae726:
- fold(b1, b2) = {h2, h3}: neither of h1's keys (the fold reads holders by key);
- _removes reads the rotation as b1 removing h1, so rule 6 gives the double signer h2 no say, both siblings are
  contested, and every reader stays at b0 with h1 in force under its old key;
- a grant naming both tips needs the same strict majority, (n+1)/2 for n and n-1 when n is odd, and does not resolve
  at b0: a wait, not a capture.
The 0.5.1 fix: a signed rotation is no removal (rule 6 and rule 5 change), the fold keeps the holder by owner class,
and the counts over a fold holder set count owners (grant_row's base, grant_in_force), in root.py and root.rs.
