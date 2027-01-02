//! Test program: calls, content, consent, audiences and the trust root.
//! One file a subject (`cargo test --release --test messages agent_consent::`). Why these are not programs of their own: Cargo.toml.

mod common;

mod agent_consent;
mod agent_deputy;
mod agent_holder;
mod amendment;
mod audience;
mod charter;
mod consent;
mod contact_end;
mod copy;
mod key_grant;
mod key_grant_heads;
mod mls;
mod moderation;
mod moderation_voices;
mod one_chat;
mod private_room;
mod quarantine;
mod refused_peer;
mod refused_peer_gather;
mod root;
mod takedown_reach;
mod trust_rows;
mod withdraws;
