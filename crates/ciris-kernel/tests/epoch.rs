//! A room's content epochs (`epoch`, 0.5.2), replayed from `models/causal_kernel/check_epoch.py` (fixture
//! `epoch.json`): each case's rows (grant rows and the rows they name), the removals held, and the answers for each
//! minter named: its next epoch (the count of its own mints plus one, and whether its series is regular) and the key
//! it seals under (its own current mint where that covers the removals; none: mint first). Every case is read with the
//! grant rows in the order given and reversed.

use crate::common;
use ciris_kernel::epoch::{
    current, mint_covers, mints, next_epoch, rotation_due, seal_under, seal_under_entitled, EpochGrant, Mint, NextEpoch,
};
use common::{fixture, report, J};
use std::collections::{BTreeMap, BTreeSet};

#[derive(Debug)]
struct Grant {
    id: String,
    community: String,
    minter: String,
    epoch: u64,
    recipient: Option<String>,
    signer: Option<String>,
    concluded: bool,
}

impl EpochGrant for Grant {
    type Id = String;
    type Group = String;
    type Key = String;
    fn id(&self) -> &String {
        &self.id
    }
    fn community(&self) -> &String {
        &self.community
    }
    fn minter(&self) -> &String {
        &self.minter
    }
    fn epoch(&self) -> u64 {
        self.epoch
    }
    fn recipient(&self) -> Option<&String> {
        self.recipient.as_ref()
    }
    fn signer(&self) -> Option<&String> {
        self.signer.as_ref()
    }
    fn concluded(&self) -> bool {
        self.concluded
    }
}

fn grant(id: &str, minter: &str, epoch: u64) -> Grant {
    Grant {
        id: id.to_string(),
        community: "g".to_string(),
        minter: minter.to_string(),
        epoch,
        recipient: None,
        signer: None,
        concluded: true,
    }
}

fn anc_of(
    i: &str,
    names: &BTreeMap<String, Vec<String>>,
    memo: &mut BTreeMap<String, BTreeSet<String>>,
) -> BTreeSet<String> {
    if let Some(a) = memo.get(i) {
        return a.clone();
    }
    let mut out = BTreeSet::new();
    for n in names.get(i).into_iter().flatten() {
        out.insert(n.clone());
        out.extend(anc_of(n, names, memo));
    }
    memo.insert(i.to_string(), out.clone());
    out
}

fn uint(j: &J) -> u64 {
    u64::try_from(j.i()).expect("a uint")
}

#[test]
fn epoch_replay() {
    let fx = fixture("epoch.json");
    let (mut cases, mut bad) = (0usize, 0usize);
    for case in fx.at("cases").arr() {
        let name = case.at("name").s();
        let mut names: BTreeMap<String, Vec<String>> = BTreeMap::new();
        let mut grants: Vec<Grant> = Vec::new();
        for r in case.at("rows").arr() {
            let id = r.at("id").s().to_string();
            names.insert(id.clone(), r.at("names").strs());
            let g = r.at("grant");
            if !g.is_null() {
                grants.push(Grant {
                    id,
                    community: g.at("community").s().to_string(),
                    minter: g.at("minter").s().to_string(),
                    epoch: uint(g.at("epoch")),
                    recipient: None,
                    signer: None,
                    concluded: true,
                });
            }
        }
        let mut memo = BTreeMap::new();
        let ids: Vec<String> = names.keys().cloned().collect();
        let anc: BTreeMap<String, BTreeSet<String>> =
            ids.iter().map(|i| (i.clone(), anc_of(i, &names, &mut memo))).collect();
        let past = |a: &String, b: &String| -> Result<bool, String> { Ok(anc.get(b).is_some_and(|s| s.contains(a))) };
        let room = case.at("community").s().to_string();
        let removals = case.at("removals").strs();
        let mut cmp = |ok: bool, what: String| {
            cases += 1;
            if !ok {
                bad += 1;
                eprintln!("{name}: {what}");
            }
        };
        for reversed in [false, true] {
            let mut held: Vec<&Grant> = grants.iter().collect();
            if reversed {
                held.reverse();
            }
            for (m, want) in case.at("next").obj() {
                let got = next_epoch(&held, &room, m);
                let want = NextEpoch { epoch: uint(want.at("epoch")), regular: want.at("regular").b() };
                cmp(got == want, format!("next epoch of {m}: got {got:?}, expected {want:?}"));
            }
            for (m, want) in case.at("seal").obj() {
                let got = seal_under(&past, &held, &room, m, &removals).map(|o| o.map(|x| (x.minter.clone(), x.epoch)));
                let want =
                    if want.is_null() { None } else { Some((want.arr()[0].s().to_string(), uint(&want.arr()[1]))) };
                cmp(got == Ok(want.clone()), format!("{m} seals under {got:?}, expected {want:?}"));
            }
        }
    }
    report("a room's content epochs against check_epoch.py", cases, bad);
    assert_eq!(bad, 0);
}

/// Who got the key decides whether a new one is due (CC 4.4.3.10, CC 4.4.3.22): `check_epoch.py`'s ENTITLED cases, in either order.
#[test]
fn a_rotation_is_due_by_who_got_the_key() {
    let fx = fixture("epoch.json");
    let (mut cases, mut bad) = (0usize, 0usize);
    for case in fx.at("entitled").arr() {
        let grants: Vec<Grant> = case
            .at("grants")
            .arr()
            .iter()
            .map(|g| Grant {
                id: g.at("id").s().to_string(),
                community: g.at("community").s().to_string(),
                minter: g.at("minter").s().to_string(),
                epoch: uint(g.at("epoch")),
                recipient: g.at("recipient").opt_s(),
                signer: g.at("signer").opt_s(),
                concluded: g.at("concluded").b(),
            })
            .collect();
        let entitled = case.at("entitled").str_set();
        let room = case.at("community").s().to_string();
        for reversed in [false, true] {
            let mut held: Vec<&Grant> = grants.iter().collect();
            if reversed {
                held.reverse();
            }
            for (m, want) in case.at("seal").obj() {
                let got = seal_under_entitled(&held, &room, m, &|k| entitled.contains(k)).map(|x| (x.minter, x.epoch));
                let want =
                    if want.is_null() { None } else { Some((want.arr()[0].s().to_string(), uint(&want.arr()[1]))) };
                cases += 1;
                if got != want {
                    bad += 1;
                    eprintln!("{}: {m} seals under {got:?}, expected {want:?}", case.at("name").s());
                }
            }
        }
    }
    report("a rotation is due by who got the key (check_epoch.py)", cases, bad);
    assert_eq!(bad, 0);
    assert!(cases >= 40, "{cases}");
    let none: Mint<'_, Grant> = Mint { minter: "w".to_string(), epoch: 1, rows: Vec::new() };
    assert!(rotation_due(&none, &|_| true), "a mint with no rows is due");
}

#[test]
fn a_gap_follows_the_count_and_is_reported() {
    let g = [grant("a1", "w", 1), grant("a3", "w", 3), grant("u", "w", u64::MAX)];
    let held: Vec<&Grant> = g.iter().collect();
    let room = "g".to_string();
    assert_eq!(next_epoch(&held, &room, &"w".to_string()), NextEpoch { epoch: 4, regular: false });
    assert_eq!(next_epoch(&held[..1], &room, &"w".to_string()), NextEpoch { epoch: 2, regular: true });
    assert_eq!(next_epoch(&held, &room, &"v".to_string()), NextEpoch { epoch: 1, regular: true });
    assert_eq!(current(&held, &room, &"w".to_string()).map(|m| m.epoch), Some(u64::MAX));
}

#[test]
fn a_removal_not_held_waits_and_a_known_miss_does_not() {
    // r1 is not held: whether it is in a grant row's past waits on it; r0 is held and in no grant row's past
    let past = |a: &String, _b: &String| -> Result<bool, String> {
        match a.as_str() {
            "r1" => Err("r1".to_string()),
            _ => Ok(false),
        }
    };
    let g = [grant("g1a", "w", 1), grant("g1b", "w", 1)];
    let held: Vec<&Grant> = g.iter().collect();
    let room = "g".to_string();
    let w = "w".to_string();
    assert_eq!(seal_under(&past, &held, &room, &w, &["r1".to_string()]).map(|m| m.is_some()), Err("r1".to_string()));
    let m: Mint<'_, Grant> = mints(&held, &room).remove(0);
    assert_eq!(mint_covers(&past, &m, &["r1".to_string(), "r0".to_string()]), Ok(false));
    assert_eq!(mint_covers(&past, &m, &[]), Ok(true));
    let none: Mint<'_, Grant> = Mint { minter: "w".to_string(), epoch: 1, rows: Vec::new() };
    assert_eq!(mint_covers(&past, &none, &[]), Ok(false));
}
