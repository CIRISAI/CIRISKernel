//! An agent's key as a HOLDER of a duty seat, in an ordinary room, a private room and a public room, replayed from
//! `models/causal_kernel/check_agent_holder.py` (fixture `agent_holder.json`) by the replay of [`crate::agent_deputy`].

#[test]
fn an_agent_holds_a_duty_seat() {
    crate::agent_deputy::replay("agent_holder.json", "an agent as a holder of a duty seat (check_agent_holder.py)");
}
