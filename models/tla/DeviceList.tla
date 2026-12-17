----------------------------- MODULE DeviceList -----------------------------
(* A person's device list as a graph of counted changes, read by a reader that may have acknowledged one of them
   (CC 3.3.6.4; models/causal_kernel/PERSONS_AND_DEVICES.md D1, D7, D11). The one-day path is not here: one request
   and its rows are formal/two_path/TwoPathRows.tla in CIRISConstitution.

   A change names the heads it is built on, adds or removes one key, and is approved by the keys that sign it.
   - MET (D1): more than half of the list at its heads approve it, every change it is built on being met.
   - BEHIND (D7): a reader that acknowledged a change a holds void a change that is not in a's past and names only
     heads in a's past. Which acknowledged changes put others behind is the reading under test (Line):
       "met"    a change whose own count is met (the rule);
     "rooms"  the room's line: behind only where every head it names is in the past of the heads a names;
     "any"    any change, a request nobody else approved included.
   - TOGETHER (D11): two changes a majority of their head approved, beside each other, are both in. Cancel = TRUE plants
     the reading in which two additions at a list of ONE key cancel each other.
   The list a reader reads is the fold of the changes that are in: met, not behind, and built on such.

   One thief holds key A (the first device) and may add T. The owner holds B, and C where N = 3. The start is a chain:
   A alone, then B added by A, then C added by A and B. The owner signs only removals of the thief's keys. *)
EXTENDS Naturals, FiniteSets, TLC
CONSTANTS N, MaxNew, Line, Cancel
ThiefKeys == {"A", "T"}
OwnerKeys == IF N = 3 THEN {"B", "C"} ELSE {"B"}

VARIABLES chg,    \* chg[i]: the change with id i; ids run 1..Len, a change names smaller ids only
          ack     \* the change the reader acknowledged (0: none)
vars == <<chg, ack>>
Ids == DOMAIN chg
Add(k, h, y) == [op |-> "add", key |-> k, heads |-> h, yes |-> y]
Start == IF N = 3 THEN (1 :> Add("A", {}, {"A"})) @@ (2 :> Add("B", {1}, {"A"})) @@ (3 :> Add("C", {2}, {"A", "B"}))
                  ELSE (1 :> Add("A", {}, {"A"})) @@ (2 :> Add("B", {1}, {"A"}))

RECURSIVE Past(_, _)
Past(g, i) == g[i].heads \cup UNION {Past(g, h) : h \in g[i].heads}
\* the list after the changes in S, folded in id order (an id is larger than every id in its past); a removal ends
\* every addition of the key but one that has the removal in its past, so an addition beside a removal gives way
ListOf(g, S) == {k \in {"A", "B", "C", "T"} :
                   \E i \in S : g[i].op = "add" /\ g[i].key = k
                                /\ ~\E j \in S : g[j].op = "del" /\ g[j].key = k /\ j \notin Past(g, i)}
Maj(X, L) == 2 * Cardinality(X \cap L) > Cardinality(L)
Beside(g, i, j) == i # j /\ i \notin Past(g, j) /\ j \notin Past(g, i)
RECURSIVE Met(_, _)
Met(g, i) == \/ i = 1
             \/ /\ \A h \in g[i].heads : Met(g, h)
                /\ Maj(g[i].yes, ListOf(g, Past(g, i)))
MetSet(g) == {i \in DOMAIN g : Met(g, i)}
Rival(g, i, V) == /\ Cancel /\ g[i].op = "add" /\ i # 1 /\ Cardinality(ListOf(g, Past(g, i))) = 1
                  /\ \E j \in MetSet(g) \ V : /\ Beside(g, i, j) /\ g[j].op = "add"
                                              /\ g[j].heads = g[i].heads /\ g[j].key # g[i].key
Draws(g, a) == Line = "any" \/ Met(g, a)
Older(g, a, i) == IF Line = "rooms" THEN g[i].heads \subseteq UNION {Past(g, h) : h \in g[a].heads}
                                    ELSE g[i].heads \subseteq Past(g, a)
\* the changes behind the reader's acknowledged one; the line is that change and its past
Behind(g, a) == IF a = 0 \/ ~Draws(g, a) THEN {}
                ELSE {i \in DOMAIN g : i # a /\ i \notin Past(g, a) /\ Older(g, a, i)}
RECURSIVE Counts(_, _, _)
Counts(g, a, i) == \/ i = 1
                   \/ /\ Met(g, i) /\ i \notin Behind(g, a) /\ ~Rival(g, i, Behind(g, a))
                      /\ \A h \in g[i].heads : Counts(g, a, h)
InSet(g, a) == {i \in DOMAIN g : Counts(g, a, i)}
Read(g, a) == ListOf(g, InSet(g, a))

-----------------------------------------------------------------------------
Base == IF N = 3 THEN 3 ELSE 2
Next_ == Cardinality(Ids) + 1
Antichain(H) == H # {} /\ \A x, y \in H : x \notin Past(chg, y)
Put(c) == Next_ <= Base + MaxNew /\ chg' = chg @@ (Next_ :> c) /\ UNCHANGED ack
\* the thief signs with any keys it holds, over any heads
ThiefAdds == \E H \in SUBSET Ids : Antichain(H) /\ \E Y \in (SUBSET ThiefKeys) \ {{}} : \E k \in {"T", "B"} : Put(Add(k, H, Y))
ThiefRemoves == \E H \in SUBSET Ids : Antichain(H) /\ \E Y \in (SUBSET ThiefKeys) \ {{}} : \E k \in OwnerKeys :
                  Put([op |-> "del", key |-> k, heads |-> H, yes |-> Y])
OwnerRemoves == \E H \in SUBSET Ids : Antichain(H) /\ \E k \in ThiefKeys :
                  Put([op |-> "del", key |-> k, heads |-> H, yes |-> OwnerKeys])
Acks == ack = 0 /\ \E i \in Ids \ {1} : ack' = i /\ UNCHANGED chg
Init == chg = Start /\ ack = 0
Next == ThiefAdds \/ ThiefRemoves \/ OwnerRemoves \/ Acks
Spec == Init /\ [][Next]_vars

-----------------------------------------------------------------------------
Newest == Base                                      \* the owner's newest device was added by this change
\* a reader that acknowledged the owner's newest device keeps every device of the owner, whatever the thief signs alone
Inv_AckedOwnerKeepsDevices == ack = Newest => OwnerKeys \subseteq Read(chg, ack)
\* and never seats the thief's new key beside it: T is in only where a majority at a head after it approved
Inv_AckedOwnerNoThiefKeyBeside ==
  ack = Newest => \A i \in InSet(chg, ack) : (chg[i].op = "add" /\ chg[i].key = "T") => Newest \in Past(chg, i)
\* D7: a change nobody approved by a majority puts nothing behind it: a met removal is in, for a reader whose
\* acknowledged change is not met
Inv_UnapprovedBlocksNothing ==
  (ack # 0 /\ ~Met(chg, ack)) => Read(chg, ack) = Read(chg, 0)
\* D7: what the reader acknowledged and is met stays in, with its past, whatever comes later
Inv_AckedStands == (ack # 0 /\ Met(chg, ack)) => (Past(chg, ack) \cup {ack}) \subseteq InSet(chg, ack)
\* no removal without more than half of the list it names
Inv_RemovedByMajority ==
  \A i \in InSet(chg, ack) : chg[i].op = "del" => Maj(chg[i].yes, ListOf(chg, Past(chg, i)))
\* D11: for a reader that acknowledged nothing every change its head's majority approved is in
Inv_MetChangesTogether == ack = 0 => MetSet(chg) = InSet(chg, 0)
\* and an addition alone never takes a device off: the owner's devices go only by a removal that is met
Inv_OnlyARemovalTakesOff ==
  \A k \in OwnerKeys : (ack = 0 /\ k \notin Read(chg, 0)) => \E i \in MetSet(chg) : chg[i].op = "del" /\ chg[i].key = k
\* one list written twice (a copy of the same additions at another placement, CC 5.4.6): for a reader that acknowledged
\* nothing the second copy takes no device off
Inv_CopyTakesNothing ==
  (ack = 0 /\ \A i \in MetSet(chg) : chg[i].op = "add") => OwnerKeys \subseteq Read(chg, 0)
\* witnesses, each the negation of a state a run must reach
Wit_NewReaderLosesOwner == ~(ack = 0 /\ ~(OwnerKeys \subseteq Read(chg, 0)))
Wit_ThiefSeated == ~("T" \in Read(chg, ack))
=============================================================================
