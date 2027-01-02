//! Test program: who is in a room, and what its rows give and take.
//! One file a subject (`cargo test --release --test rooms election_now::`). Why these are not programs of their own: Cargo.toml.

mod common;

mod election_now;
mod founding;
mod founding_record;
mod founding_refusal;
mod key_kind;
mod list_memo;
mod next_names;
mod public_door;
mod public_rooms;
mod regime;
mod roster_change;
mod roster_merge;
mod seat;
mod seat_cut;
mod seat_scaling;
mod tables;
mod worlds;
