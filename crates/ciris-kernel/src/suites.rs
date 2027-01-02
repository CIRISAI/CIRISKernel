//! The suites in force (CC 2.6.1.13 "Suites in force" and "Adding and retiring", CC 3.2 T6 "Two successors of one
//! bundle"; model `models/trust_root/root.py`: `DEFAULT_SUITES`, `suites_of`, `suites_schema_ok`, `suite_door`,
//! `Root.suites_in_force`; cases `models/trust_root/check_root_suites.py`).
//!
//! A bundle's charter may carry a `suites` member: three sets, one per kind, the signature suites (COSE ids), the key
//! exchange suites (`wrap_algorithm` names) and the digest suites (COSE hash ids). Absent, the default set is in
//! force ([`DEFAULT_SIGNATURE`], [`DEFAULT_KEY_EXCHANGE`], [`DEFAULT_DIGEST`]). What a reader has in force is read by
//! [`crate::root::Root::suites_in_force`]. [`door`] is what a caller asks for every signature, every wrap and every
//! digest before it uses one: ok, or `suite_refused` with the kind and why. It is never a wait.
//!
//! This module reads no bytes and checks no signature: the store presents the member as a [`Suites`] and says which
//! suites it implements.
use alloc::collections::BTreeSet;
use alloc::string::{String, ToString};

/// The default signature suite: -70100, the composite ML-DSA-65 with Ed25519 (CC 2.6.1.7). -70101, the hash-floor
/// suite, is defined and is not in the default set.
pub const DEFAULT_SIGNATURE: &[i64] = &[-70100];
/// The default key exchange suites (CC 3.3.2, CC 2.6.1.11): the `wrap_algorithm` names. The classical v1 string is
/// named only as refused, never in force by default.
pub const DEFAULT_KEY_EXCHANGE: &[&str] =
    &["x25519_mlkem768_aes256_gcm_hkdf_sha256", "xwing_hpke_aes256_gcm_hkdf_sha256"];
/// The default digest suite: -16, SHA-256 (CC 2.6.1.3).
pub const DEFAULT_DIGEST: &[i64] = &[-16];

/// The three kinds of suite (CC 2.6.1.13). `models/trust_root/root.py`'s `SUITE_KINDS`.
#[derive(Clone, Copy, Debug, PartialEq, Eq, PartialOrd, Ord)]
pub enum Kind {
    /// A signature suite (CC 2.6.1.7).
    Signature,
    /// A key exchange suite, a `wrap_algorithm` (CC 3.3.2, CC 2.6.1.11).
    KeyExchange,
    /// A digest suite (CC 2.6.1.3).
    Digest,
}

impl Kind {
    /// The kind's name as the charter's `suites` member and the refusal carry it.
    pub fn name(self) -> &'static str {
        match self {
            Kind::Signature => "signature",
            Kind::KeyExchange => "key_exchange",
            Kind::Digest => "digest",
        }
    }
}

/// A set of suites, one set per kind: the charter's `suites` member as the store presents it, or what is in force for
/// a reader. Signature and digest suites are COSE ids; key exchange suites are `wrap_algorithm` names.
#[derive(Clone, Debug, Default, PartialEq, Eq)]
pub struct Suites {
    /// The signature suites (COSE ids).
    pub signature: BTreeSet<i64>,
    /// The key exchange suites (`wrap_algorithm` names).
    pub key_exchange: BTreeSet<String>,
    /// The digest suites (COSE hash ids).
    pub digest: BTreeSet<i64>,
}

impl Suites {
    /// Nothing in force, of any kind.
    pub fn none() -> Self {
        Suites::default()
    }

    /// The default set (CC 2.6.1.13 by reference): -70100; the two hybrid key exchanges; -16.
    pub fn default_set() -> Self {
        Suites {
            signature: DEFAULT_SIGNATURE.iter().copied().collect(),
            key_exchange: DEFAULT_KEY_EXCHANGE.iter().map(|s| s.to_string()).collect(),
            digest: DEFAULT_DIGEST.iter().copied().collect(),
        }
    }

    /// The member is well formed: every kind has a suite (CC 2.6.1.13: a kind present with no suite is
    /// `genesis_bundle_schema`). A store that finds a kind missing from the member, or another member in it, presents
    /// the missing kind empty and refuses the other member itself: the crate sees only the three sets.
    /// `root.py`'s `suites_schema_ok`.
    pub fn well_formed(&self) -> bool {
        self.schema_why().is_none()
    }

    /// [`Suites::well_formed`], with the reason where it is not: `genesis_bundle_schema` (CC 2.6.1.11, 2.6.1.13).
    pub fn schema_why(&self) -> Option<crate::root::Why> {
        (self.signature.is_empty() || self.key_exchange.is_empty() || self.digest.is_empty())
            .then_some(crate::root::Why::GenesisBundleSchema)
    }

    /// What every set names: the suites of both, kind by kind (CC 2.6.1.13: at several tips, what every tip names).
    pub fn common(&self, other: &Suites) -> Suites {
        Suites {
            signature: self.signature.intersection(&other.signature).copied().collect(),
            key_exchange: self.key_exchange.intersection(&other.key_exchange).cloned().collect(),
            digest: self.digest.intersection(&other.digest).copied().collect(),
        }
    }
}

/// One suite, named by its kind: a COSE id for a signature or a digest, a `wrap_algorithm` name for a key exchange.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Alg<'a> {
    /// A signature or digest suite's COSE id.
    Cose(i64),
    /// A key exchange suite's `wrap_algorithm` name.
    Wrap(&'a str),
}

/// Why a suite is refused at the door.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Why {
    /// The reader does not have it in force (CC 2.6.1.13). Wins where the suite is also not implemented.
    NotInForce,
    /// It is in force and this build does not implement it.
    NotImplemented,
}

impl Why {
    /// The cause as the refusal carries it.
    pub fn name(self) -> &'static str {
        match self {
            Why::NotInForce => "not_in_force",
            Why::NotImplemented => "not_implemented",
        }
    }
}

/// The refusal `suite_refused` (CC 2.6.1.13): the kind and why.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct SuiteRefused {
    /// The kind of the suite refused.
    pub kind: Kind,
    /// Why.
    pub why: Why,
}

impl SuiteRefused {
    /// The refusal's token, `suite_refused` (CC 2.6.1.13): [`SuiteRefused::TOKEN`]. Its cause is [`Why::name`].
    pub fn as_str(&self) -> &'static str {
        Self::TOKEN
    }
}

impl SuiteRefused {
    /// The refusal's token.
    pub const TOKEN: &'static str = "suite_refused";
}

fn has(set: &Suites, kind: Kind, alg: Alg<'_>) -> bool {
    match (kind, alg) {
        (Kind::Signature, Alg::Cose(a)) => set.signature.contains(&a),
        (Kind::Digest, Alg::Cose(a)) => set.digest.contains(&a),
        (Kind::KeyExchange, Alg::Wrap(a)) => set.key_exchange.contains(a),
        // a COSE id of a key exchange, a name of a signature or a digest: no suite of that kind
        _ => false,
    }
}

/// The door (CC 2.6.1.13): `Ok(())` where `alg` of `kind` is in force and implemented; else `suite_refused` with the
/// kind and the cause. A suite neither in force nor implemented is `NotInForce`. Never a wait: the answer is a
/// function of the two sets. Callable for every digest, every wrap and every signature. `root.py`'s `suite_door`.
pub fn door(kind: Kind, alg: Alg<'_>, in_force: &Suites, implemented: &Suites) -> Result<(), SuiteRefused> {
    if !has(in_force, kind, alg) {
        return Err(SuiteRefused { kind, why: Why::NotInForce });
    }
    if !has(implemented, kind, alg) {
        return Err(SuiteRefused { kind, why: Why::NotImplemented });
    }
    Ok(())
}
