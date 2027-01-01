//! Mesh configuration: emergency relief and lasting settings (CC 4.2.1 rules (1) to (3) and "Keys and values"; rules page
//! `models/causal_kernel/MESH_CONFIG.md`, M1 to M9, model `mesh_config.py`).
//!
//! A durable setting is a row counted over a strict majority of the holders of the root's bundle in force. An emergency relief is one holder's row that ends
//! by itself within 72 hours. Neither may let more flow than the node owner's default for the key, and across roots the most restrictive value rules.
//!
//! **What a host asks.** [`Mesh::setting`] for a key before it reads that key's value; [`Mesh::states`] for a gathering screen.
//!
//! **What a host hands in.** The rows held, each statement verified; for each root its [`Root`] and reader, and whether an acceptance edge the node reads
//! accepts it now; the node owner's defaults; the keys the node holds a consumer processor for; and `now`, in the unit of `valid_until` (the kernel reads
//! no clock).
//!
//! **Not read.** The signer cell of `mesh_config:{key}` is undecided (the rules page, Asked 1), so the kernel reads the statements the host verified; how a
//! durable setting ends (Asked 3); the link of a durable row to an emergency it ratifies (Asked 2).

use alloc::collections::{BTreeMap, BTreeSet};
use alloc::string::String;
use alloc::vec::Vec;

use crate::accord_halt::{count_over, Count};
use crate::root::{Reader, Root, RootBundle, RootGrant};

/// `mesh_config_emergency_ttl_secs` (CC 2.1, 3.1.9.2): 72 hours, in milliseconds.
pub const EMERGENCY_TTL_MS: u64 = 259_200 * 1000;

/// Which way a value lets more flow.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Flow {
    /// A higher value lets more flow.
    Higher,
    /// A lower value lets more flow.
    Lower,
}

/// A key of the closed key registry.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct Entry {
    /// The key, the leaf of the row's `dimension`.
    pub key: &'static str,
    /// The lowest value. Ceilings start at 1: a ceiling of zero is a halt.
    pub min: Option<i64>,
    /// The highest value; `None` where the text states none.
    pub max: Option<i64>,
    /// The node owner's default, where the registry states one.
    pub owner_default: Option<i64>,
    /// Whether a higher or a lower value lets more flow.
    pub more_flow: Flow,
}

const fn e(
    key: &'static str,
    min: Option<i64>,
    max: Option<i64>,
    owner_default: Option<i64>,
    more_flow: Flow,
) -> Entry {
    Entry { key, min, max, owner_default, more_flow }
}

/// The closed key registry (`constitution/mesh_config_keys.tsv` at `rc26`; CC 4.2.1 rule (2)). The reference is `mesh_config.REGISTRY`.
pub const REGISTRY: &[Entry] = &[
    e("antientropy.round_secs", Some(1), Some(86400), Some(60), Flow::Lower),
    e("antientropy.page_limit", Some(1), Some(10000), Some(500), Flow::Higher),
    e("feature.trace_replication", Some(0), Some(1), Some(1), Flow::Higher),
    e("feature.av_streams", Some(0), Some(1), Some(1), Flow::Higher),
    e("load.ceiling", Some(1), Some(4096), Some(64), Flow::Higher),
    e("backpressure.summary_only", Some(0), Some(1), Some(0), Flow::Lower),
    e("redundancy.target_holders", Some(1), Some(4096), None, Flow::Higher),
    e("redundancy.min_viable_holders", Some(1), Some(4096), None, Flow::Higher),
    e("shaping.rho", Some(1), Some(100), Some(50), Flow::Higher),
    e("shaping.window_secs", Some(1), Some(86400), Some(600), Flow::Higher),
    e("onion.cap_factor", Some(1), None, Some(2), Flow::Higher),
    e("onion.mix_mean_delay_ms", Some(0), Some(60000), Some(2000), Flow::Lower),
];

/// The registry's entry for a key; `None` for a key outside it, which the door refuses (M1).
pub fn entry(key: &str) -> Option<&'static Entry> {
    REGISTRY.iter().find(|x| x.key == key)
}

impl Entry {
    fn in_range(&self, v: i64) -> bool {
        self.min.map_or(true, |m| v >= m) && self.max.map_or(true, |m| v <= m)
    }

    /// The value lets no more flow than `default` (M2).
    fn no_more_than(&self, v: i64, default: i64) -> bool {
        match self.more_flow {
            Flow::Higher => v <= default,
            Flow::Lower => v >= default,
        }
    }
}

/// The form of a row.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Form {
    /// Counted over a strict majority of the holders of the bundle in force.
    Durable,
    /// One holder's relief, bounded by `valid_until`.
    Emergency,
    /// A withdrawal of a lasting row: counted as a lasting row is, it names its [`Row::target`] and carries no value.
    Withdrawal,
}

/// A `mesh_config:{key}` row held, each of its statements verified by the host.
#[derive(Clone, Debug)]
pub struct Row<I, K> {
    /// The row's id.
    pub id: I,
    /// The root it is from: an index into the lineages handed in.
    pub root: usize,
    /// Durable or emergency.
    pub form: Form,
    /// The `mesh_config_key`.
    pub key: String,
    /// The `value`, an integer in the key's unit.
    pub value: i64,
    /// An emergency row's one signer (its `author`). A durable row has none.
    pub signer: Option<K>,
    /// The bundles `refs.head` names.
    pub heads: Vec<I>,
    /// A durable row's keys whose statements are held.
    pub voices: Vec<K>,
    /// `asserted_at`, in the unit of `valid_until`.
    pub asserted_at: u64,
    /// An emergency row's `valid_until`.
    pub valid_until: Option<u64>,
    /// The lasting row a withdrawal withdraws, or a lasting row replaces (M10).
    pub target: Option<I>,
}

/// A root whose rows are handed in: its bundles, its reader, and whether an acceptance edge the node reads accepts it now.
pub struct Lineage<'r, 'a, B: RootBundle, G: RootGrant> {
    /// The root.
    pub root: &'r Root<'a, B, G>,
    /// The reader.
    pub rd: &'r Reader<B::Id, B::Key>,
    /// An acceptance edge the node reads accepts the root (M8).
    pub accepted: bool,
}

/// What a row is at this node.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
#[non_exhaustive]
pub enum State {
    /// A key outside the registry: refused at admission (M1).
    Refused,
    /// No acceptance edge the node reads accepts its root (M8).
    Unaccepted,
    /// The value is outside the key's range (M3).
    OutOfRange,
    /// The value lets more flow than the owner's default, or no default is stated (M2).
    Expands,
    /// A bundle it names is not held (M4).
    Waits,
    /// It names bundles that are not the ones in force (M4, M5).
    Replaced,
    /// More statements are wanted (M4).
    Short,
    /// The signer of a relief is no holder of a bundle in force (M5).
    NotHolder,
    /// A relief has no `valid_until`, or one not within 72 hours after `asserted_at` (M5).
    IllFormed,
    /// The same holder's earlier relief on the key was in force at its `asserted_at` (M7).
    RelievedAlready,
    /// A relief whose `valid_until` has come (M6).
    Expired,
    /// A withdrawal that stands, or a lasting row that stands and names it as its target, has ended it (M10).
    Ended,
    /// It stands.
    Stands,
}

/// What stands at a node for a key (M8, M9).
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct Setting {
    /// The value: the most restrictive of the rows that stand, else the owner's default (`None` where none is stated).
    pub value: Option<i64>,
    /// A row stands and this node holds a consumer for the key. Only then may the node report the setting as taken.
    pub taken: bool,
}

/// The rows held and the facts a host hands in.
pub struct Mesh<'r, 'a, B: RootBundle, G: RootGrant> {
    /// The roots, indexed by [`Row::root`].
    pub lineages: &'r [Lineage<'r, 'a, B, G>],
    /// The rows held.
    pub rows: &'r [Row<B::Id, B::Key>],
    /// The instant, in the unit of `valid_until`.
    pub now: u64,
    /// The node owner's own defaults, where the owner set one.
    pub owner: &'r BTreeMap<String, i64>,
    /// The keys this node holds a consumer processor for.
    pub consumes: &'r BTreeSet<String>,
}

impl<'r, 'a, B, G> Mesh<'r, 'a, B, G>
where
    B: RootBundle,
    G: RootGrant<Id = B::Id, Key = B::Key, Word = B::Word>,
{
    fn default_of(&self, en: &Entry) -> Option<i64> {
        self.owner.get(en.key).copied().or(en.owner_default)
    }

    /// Each row's state at this node. Read in the order of `asserted_at`, for M7. The reference is `mesh_config.states`.
    pub fn states(&self) -> BTreeMap<B::Id, State> {
        let mut order: Vec<&Row<B::Id, B::Key>> = self.rows.iter().collect();
        order.sort_by(|a, b| (a.asserted_at, &a.id).cmp(&(b.asserted_at, &b.id)));
        let mut out: BTreeMap<B::Id, State> = BTreeMap::new();
        for r in order {
            let s = self.state_of(r, &out);
            out.insert(r.id.clone(), s);
        }
        self.ended(out)
    }

    /// M10: a lasting row that a standing withdrawal, or a standing lasting row that names it as its target, ends. The target is a lasting row of the
    /// same root and key. The reference is `mesh_config.ended`.
    fn ended(&self, st: BTreeMap<B::Id, State>) -> BTreeMap<B::Id, State> {
        let mut out = st.clone();
        for r in self.rows {
            let Some(t) = r.target.as_ref().filter(|_| st.get(&r.id) == Some(&State::Stands)) else { continue };
            let Some(t) = self.rows.iter().find(|x| x.id == *t) else { continue };
            if t.form == Form::Durable && t.root == r.root && t.key == r.key && out.get(&t.id) == Some(&State::Stands) {
                out.insert(t.id.clone(), State::Ended);
            }
        }
        out
    }

    fn state_of(&self, r: &Row<B::Id, B::Key>, done: &BTreeMap<B::Id, State>) -> State {
        let Some(en) = entry(&r.key) else { return State::Refused };
        let Some(l) = self.lineages.get(r.root).filter(|l| l.accepted) else { return State::Unaccepted };
        if r.form != Form::Withdrawal {
            if !en.in_range(r.value) {
                return State::OutOfRange;
            }
            if !self.default_of(en).map_or(false, |d| en.no_more_than(r.value, d)) {
                return State::Expands;
            }
        }
        let tips = l.root.heads(l.rd).unwrap_or_default();
        if r.form != Form::Emergency {
            return match count_over(l.root, l.rd, &tips, &r.heads, &r.voices) {
                Count::Counted => State::Stands,
                Count::Short => State::Short,
                Count::Waits => State::Waits,
                _ => State::Replaced,
            };
        }
        if r.heads.iter().any(|h| !l.root.holds(h)) {
            return State::Waits;
        }
        let named: Vec<B::Id> = r.heads.iter().filter(|h| tips.contains(h)).cloned().collect();
        if named.is_empty() {
            return State::Replaced;
        }
        let seated = l.root.halter_holders(&tips);
        let at_heads = l.root.halter_holders(&named);
        if !r.signer.as_ref().map_or(false, |s| at_heads.contains_key(s)) {
            return State::NotHolder;
        }
        let me = r.signer.as_ref().and_then(|s| seated.get(s));
        let Some(until) =
            r.valid_until.filter(|u| r.asserted_at < *u && *u <= r.asserted_at.saturating_add(EMERGENCY_TTL_MS))
        else {
            return State::IllFormed;
        };
        let blocked = self.rows.iter().any(|e| {
            e.id != r.id
                && e.form == Form::Emergency
                && e.root == r.root
                && e.key == r.key
                && e.signer.as_ref().and_then(|s| seated.get(s)) == me
                && e.asserted_at < r.asserted_at
                && matches!(done.get(&e.id), Some(State::Stands) | Some(State::Expired))
                && e.valid_until.map_or(false, |u| r.asserted_at < u)
        });
        if blocked {
            return State::RelievedAlready;
        }
        if self.now >= until {
            return State::Expired;
        }
        State::Stands
    }

    /// What stands at this node for the key (M8, M9); `None` for a key outside the registry. The reference is `mesh_config.setting`.
    pub fn setting(&self, key: &str) -> Option<Setting> {
        let en = entry(key)?;
        let default = self.default_of(en);
        let st = self.states();
        let vals = self
            .rows
            .iter()
            .filter(|r| r.key == key && r.form != Form::Withdrawal && st.get(&r.id) == Some(&State::Stands))
            .map(|r| r.value);
        let pick = match en.more_flow {
            Flow::Higher => vals.min(),
            Flow::Lower => vals.max(),
        };
        Some(match pick {
            Some(v) if self.consumes.contains(key) => Setting { value: Some(v), taken: true },
            _ => Setting { value: default, taken: false },
        })
    }
}
