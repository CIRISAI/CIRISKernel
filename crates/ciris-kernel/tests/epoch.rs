//! A room's content epochs (`epoch`, 0.5.2), replayed from `models/causal_kernel/check_epoch.py` (fixture
//! `epoch.json`): each case's rows (grant rows and the rows they name), the removals held, and the answers: the next
//! epoch of each minter named, the mints that cover the removals (none: mint first), and the row sealed under for each
//! (minter, epoch) named. Every case is read with the grant rows in the order given and reversed.

mod common;
use ciris_kernel::epoch::{covering, mint_covers, mints, next_epoch, seal_row, EpochGrant, Mint};
use common::{fixture, report};
use std::collections::{BTreeMap, BTreeSet};

#[derive(Debug)]
struct Grant {
    id: String,
    community: String,
    minter: String,
    epoch: u64,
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
}

fn grant(id: &str, minter: &str, epoch: u64) -> Grant {
    Grant { id: id.to_string(), community: "g".to_string(), minter: minter.to_string(), epoch }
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

fn uint(j: &common::J) -> u64 {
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
                cmp(got == Some(uint(want)), format!("next epoch of {m}: got {got:?}"));
            }
            let want: Vec<(String, u64)> =
                case.at("covering").arr().iter().map(|p| (p.arr()[0].s().to_string(), uint(&p.arr()[1]))).collect();
            let got = covering(&past, &held, &room, &removals)
                .map(|v| v.iter().map(|m| (m.minter.clone(), m.epoch)).collect::<Vec<_>>());
            cmp(got.as_ref() == Ok(&want), format!("covering: got {got:?}, expected {want:?}"));
            let ms = mints(&held, &room);
            for s in case.at("seal").arr() {
                let (m, e) = (s.at("minter").s(), uint(s.at("epoch")));
                let rows: Vec<&Grant> =
                    ms.iter().find(|x| x.minter == m && x.epoch == e).map(|x| x.rows.clone()).unwrap_or_default();
                let got = seal_row(&rows).map(|g| g.id.clone());
                cmp(got == s.at("row").opt_s(), format!("sealed under for ({m}, {e}): got {got:?}"));
            }
        }
    }
    report("a room's content epochs against check_epoch.py", cases, bad);
    assert_eq!(bad, 0);
}

#[test]
fn no_epoch_after_the_last() {
    let g = [grant("a", "w", u64::MAX)];
    let held: Vec<&Grant> = g.iter().collect();
    assert_eq!(next_epoch(&held, &"g".to_string(), &"w".to_string()), None);
    assert_eq!(next_epoch(&held, &"g".to_string(), &"v".to_string()), Some(1));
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
    assert_eq!(covering(&past, &held, &room, &["r1".to_string()]).map(|v| v.len()), Err("r1".to_string()));
    let m: Mint<'_, Grant> = mints(&held, &room).remove(0);
    assert_eq!(mint_covers(&past, &m, &["r1".to_string(), "r0".to_string()]), Ok(false));
    assert_eq!(mint_covers(&past, &m, &[]), Ok(true));
    let none: Mint<'_, Grant> = Mint { minter: "w".to_string(), epoch: 1, rows: Vec::new() };
    assert_eq!(mint_covers(&past, &none, &[]), Ok(false));
}
