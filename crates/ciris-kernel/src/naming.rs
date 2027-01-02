//! Which of a row's names are its parents (CC 2.7.3; `models/causal_kernel/HELD.md`).
//!
//! "A row waits for what it names. Five namings make no row wait." They are `refs.prev` and `refs.further_prev` on a content row;
//! `refs.trusted_through` on a row that ends a seat, a key revocation or a `keeps` row; `refs.also.cites` on a held row; `refs.head` on an
//! `identity:occurrence` placed wider than a family or a room; `refs.answers` on a content row. "A row named only under one of these five
//! is not in the past of the row that names it, whether the reader holds it or not. One that the same row also names as a target or as any
//! other head is. So is one that a row which is no content row also names as a predecessor."
//!
//! [`is_parent`] is the one reading of that rule. It reads two facts a host states and guesses neither from a family name: the kind of the
//! row for this rule ([`Namer`]) and every role the id is named under ([`Role`]). [`crate::window::is_parent_of`] asks it for a row type that
//! states the fields of a window row, and a row type's [`crate::Row::is_parent`] asks one of the two.

/// A role a row names another row under (the members of `refs`).
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Role {
    /// `refs.head`.
    Head,
    /// `refs.further_heads`: any other head.
    FurtherHeads,
    /// `refs.prev`.
    Prev,
    /// `refs.further_prev`.
    FurtherPrev,
    /// `refs.target`.
    Target,
    /// `refs.answers`.
    Answers,
    /// `refs.trusted_through`.
    TrustedThrough,
    /// `refs.also.cites`.
    Cites,
    /// Any other role (another role of `also`, a row the row is of, its object), or a name under no stated role.
    Other,
}

/// What kind of row names the id, for this rule. A row may be several at once (a reply that is also a revision is one content row); a row that
/// is none of them names only parents.
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq)]
pub struct Namer {
    /// A content row: a message, a file placement, a reaction, an edit or a retraction of one.
    pub content: bool,
    /// The held row of a window (a receipt).
    pub held_row: bool,
    /// A row that ends a seat (a removal or a resignation), a key revocation, or a `keeps` row.
    pub ends_or_keeps: bool,
    /// An `identity:occurrence` placed wider than a family or a room.
    pub wide_occurrence: bool,
}

/// Whether the naming of one role on a row of this kind is one of the five that make no row wait.
fn makes_no_wait(namer: Namer, role: Role) -> bool {
    match role {
        Role::Prev | Role::FurtherPrev | Role::Answers => namer.content,
        Role::TrustedThrough => namer.ends_or_keeps,
        Role::Cites => namer.held_row,
        Role::Head => namer.wide_occurrence,
        Role::FurtherHeads | Role::Target | Role::Other => false,
    }
}

/// Whether an id a row names is a PARENT of that row: a row that must be held before the row is read, and in its past. `roles`: every role
/// the row names the id under. The id is no parent only where every role it is named under is one of the five for that kind of row; an id
/// named under no stated role is a parent. The reference is `window.naming_is_parent`.
pub fn is_parent(namer: Namer, roles: &[Role]) -> bool {
    roles.is_empty() || !roles.iter().all(|&r| makes_no_wait(namer, r))
}
