//! Test program: counts, windows, elections and policies.
//! One file a subject (`cargo test --release --test votes acts::`). Why these are not programs of their own: Cargo.toml.

mod common;

mod acts;
mod conferral_end;
mod conferral_two;
mod lone_silence;
mod policies;
mod policy_spec;
mod poll_count;
mod removal_audience;
mod target_assent;
mod vote_answer;
mod vote_count;
mod vote_grace;
mod vote_memo;
mod vote_scaling;
mod vote_shortcut;
mod vote_wiring;
mod window_person;
