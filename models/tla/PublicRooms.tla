---------------------------- MODULE PublicRooms ----------------------------
(* Public rooms: two things that must always hold (ROADMAP step 4; models/causal_kernel/PUBLIC_ROOMS.md).
     Inv_NoServeToNonMember  nothing of a private room is ever served to a non-member
     Inv_NeverPublic         a private room never becomes public (and a public room never private)
   and the joiner rule, as a third:
     Inv_JoinerAnnounced     in a public room, every joiner's acceptance came from an announced key
   A room is founded once, as private or public. Its roster grows by invitation and acceptance, and shrinks by removal.
   A later record of the room may state the other kind, at any time. Rows are posted by members. A row is PUSHED to a
   node whose owner is a member, and is SERVED on ask: a person asks a member's node. A private room serves its rows to
   its members. A public room also serves its content and its roster rows to anyone who asks a member's node (CC 3.2),
   and nothing else: its votes go to members only. Nothing is pushed to a person who has not joined.
   "A room is private or public by its founding record, and no record change moves it between the two" (CC 3.1.3.2):
   the reading of a room is its founding record's. "A private room" in the invariants is a room FOUNDED private, and a
   non-member is a person who was never on the roster (everMember): a member removed later was owed nothing further,
   and what was served while seated stands.
   Every order of arrival is explored: founding, invitation, announcement, acceptance, removal, posting, push, ask
   and a later record, in any order, at any time.
   What the text has not settled is left out, not decided: whether a later record can change who reads the content
   (PUBLIC_ROOMS.md, Asked 4); the seat of a person with no age entry; the link of a stream to a non-member; custody.
   MUT names a planted break, each caught by TLC:
     "serve"  a private room serves a row to any asker who asks a member's node       (Inv_NoServeToNonMember)
     "push"   a public room pushes its rows to every person                           (Inv_NoServeToNonMember)
     "flip"   the reading of a room is the newest record's, not the founding one's     (Inv_NeverPublic, and the first)
     "join"   a public room counts an acceptance from a key that is not announced      (Inv_JoinerAnnounced) *)
EXTENDS Naturals, FiniteSets
CONSTANTS MUT, Rooms, Persons, Outsider, Rows, Readable
Everyone == Persons \cup {Outsider}
\* Readable: the row kinds a public room serves to anyone who asks a member's node (CC 3.2: the content and the roster)
Kinds == {"private", "public"}

VARIABLES founded, latest, members, everMember, invited, announced, joined, rows, leaked
vars == <<founded, latest, members, everMember, invited, announced, joined, rows, leaked>>

\* the reading of a room: by its founding record; the planted break reads the newest record
Reading(r) == IF MUT = "flip" THEN latest[r] ELSE founded[r]

Init == /\ founded = [r \in Rooms |-> "none"]
        /\ latest = [r \in Rooms |-> "none"]
        /\ members = [r \in Rooms |-> {}]
        /\ everMember = [r \in Rooms |-> {}]
        /\ invited = [r \in Rooms |-> {}]
        /\ announced = {}
        /\ joined = [r \in Rooms |-> {}]
        /\ rows = [r \in Rooms |-> {}]
        /\ leaked = {}

Found(r, k, p) == /\ founded[r] = "none"
                  /\ founded' = [founded EXCEPT ![r] = k]
                  /\ latest' = [latest EXCEPT ![r] = k]
                  /\ members' = [members EXCEPT ![r] = {p}]
                  /\ everMember' = [everMember EXCEPT ![r] = {p}]
                  /\ UNCHANGED <<invited, announced, joined, rows, leaked>>

Invite(r, p, q) == /\ p \in members[r] /\ q \notin members[r]
                   /\ invited' = [invited EXCEPT ![r] = @ \cup {q}]
                   /\ UNCHANGED <<founded, latest, members, everMember, announced, joined, rows, leaked>>

Announce(q) == /\ announced' = announced \cup {q}
               /\ UNCHANGED <<founded, latest, members, everMember, invited, joined, rows, leaked>>

\* the joiner's acceptance counts in a public room only from an announced key (CC 4.4.3.6)
Accept(r, q) == /\ q \in invited[r] /\ q \notin members[r]
                /\ (Reading(r) = "public" /\ MUT # "join") => q \in announced
                /\ members' = [members EXCEPT ![r] = @ \cup {q}]
                /\ everMember' = [everMember EXCEPT ![r] = @ \cup {q}]
                /\ joined' = [joined EXCEPT ![r] = @ \cup {q}]
                /\ UNCHANGED <<founded, latest, invited, announced, rows, leaked>>

Remove(r, q) == /\ q \in members[r] /\ Cardinality(members[r]) > 1
                /\ members' = [members EXCEPT ![r] = @ \ {q}]
                /\ UNCHANGED <<founded, latest, everMember, invited, announced, joined, rows, leaked>>

Post(r, p, w) == /\ p \in members[r]
                 /\ rows' = [rows EXCEPT ![r] = @ \cup {w}]
                 /\ UNCHANGED <<founded, latest, members, everMember, invited, announced, joined, leaked>>

\* a later record of the room states a kind; what it does to the reading is the reading's (Reading)
Record(r, k) == /\ founded[r] # "none"
                /\ latest' = [latest EXCEPT ![r] = k]
                /\ UNCHANGED <<founded, members, everMember, invited, announced, joined, rows, leaked>>

\* what an ask must never serve (the text's rule, read from the founding record and the roster's history, not from the
\* guard of Ask): a private room's row to a person never on its roster, a public room's other than content and roster
Violates(r, q, w) == q \notin everMember[r] /\ ~(founded[r] = "public" /\ w \in Readable)

\* a node pushes a row to a person's node: only a member's (the audience), or, in the planted break, anyone's in a public room
Push(r, q, w) == /\ w \in rows[r]
                 /\ q \in members[r] \/ (MUT = "push" /\ Reading(r) = "public")
                 /\ leaked' = IF q \notin everMember[r] THEN leaked \cup {<<r, q, w>>} ELSE leaked
                 /\ UNCHANGED <<founded, latest, members, everMember, invited, announced, joined, rows>>

\* a person asks a member's node (v) for a row
Ask(r, q, v, w) == /\ w \in rows[r] /\ v \in members[r]
                   /\ \/ q \in members[r]
                      \/ Reading(r) = "public" /\ w \in Readable
                      \/ MUT = "serve" /\ Reading(r) = "private"
                   /\ leaked' = IF Violates(r, q, w) THEN leaked \cup {<<r, q, w>>} ELSE leaked
                   /\ UNCHANGED <<founded, latest, members, everMember, invited, announced, joined, rows>>

Next == \/ \E r \in Rooms, k \in Kinds, p \in Persons : Found(r, k, p)
        \/ \E r \in Rooms, p, q \in Persons : Invite(r, p, q)
        \/ \E q \in Persons : Announce(q)
        \/ \E r \in Rooms, q \in Persons : Accept(r, q) \/ Remove(r, q)
        \/ \E r \in Rooms, p \in Persons, w \in Rows : Post(r, p, w)
        \/ \E r \in Rooms, k \in Kinds : Record(r, k)
        \/ \E r \in Rooms, q \in Everyone, w \in Rows : Push(r, q, w)
        \/ \E r \in Rooms, q \in Everyone, v \in Persons, w \in Rows : Ask(r, q, v, w)
Spec == Init /\ [][Next]_vars

TypeOK == /\ founded \in [Rooms -> Kinds \cup {"none"}] /\ latest \in [Rooms -> Kinds \cup {"none"}]
          /\ \A r \in Rooms : members[r] \subseteq everMember[r] /\ everMember[r] \subseteq Persons
          /\ leaked \subseteq Rooms \X Everyone \X Rows

\* I1 nothing of a private room is ever served to a non-member (a person never on its roster); in a public room nothing
\* but the content and the roster is served to one
Inv_NoServeToNonMember == leaked = {}
\* I2 a private room never becomes public, and a public room never becomes private: the reading is the founding record's
Inv_NeverPublic == \A r \in Rooms : founded[r] # "none" => Reading(r) = founded[r]
\* I3 in a public room every joiner's acceptance came from an announced key
Inv_JoinerAnnounced == \A r \in Rooms : founded[r] = "public" => joined[r] \subseteq announced
===========================================================================
