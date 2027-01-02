//! Test program: everything that reads no seat.
//! One file a subject (`cargo test --release --test base accord_halt::`). Why these are not programs of their own: Cargo.toml.

mod common;
#[path = "common/dag.rs"]
mod dag;

mod accord_halt;
mod adapter_keys;
mod bits;
mod blind;
mod blob;
mod causal;
mod claims;
mod closure;
mod config;
mod consent_state;
mod content;
mod cycle;
mod epoch;
mod erasure;
mod fast_paths;
mod file_bytes;
mod fold;
mod fold_default;
mod held;
mod held_view;
mod kept;
mod key_end;
mod key_plane;
mod lib_ops;
mod location;
mod lock_stated;
mod lock_table;
mod mailbox;
mod manifest;
mod manifest_ends;
mod manifest_rows;
mod mesh_config;
mod one_reading;
mod owed;
mod planes;
mod purge;
mod refusal_tokens;
mod retain;
mod revision;
mod revoke_all;
mod root_descent;
mod root_placement;
mod root_suites;
mod route;
mod session;
mod signers;
mod slice3;
mod study;
mod tla_door;
mod token_reasons;
mod trust;
