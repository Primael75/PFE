import asyncio
from datetime import UTC, datetime, timedelta

import pytest

from agritech.embedded.action_journal import InMemoryActionJournal
from agritech.embedded.approval import (
    ActionRefused,
    ApprovalError,
    ApprovalGate,
    ProposalStatus,
)
from agritech.embedded.flight_volume import FlightVolume


class FakeExecutor:
    def __init__(self, error: Exception | None = None):
        self.calls: list[tuple[str, dict]] = []
        self._error = error

    async def execute(self, action, parameters):
        self.calls.append((action, dict(parameters)))
        if self._error is not None:
            raise self._error
        return {"done": action}


class FakeClock:
    def __init__(self):
        self.now = datetime(2026, 12, 15, 10, 0, tzinfo=UTC)

    def __call__(self):
        return self.now

    def advance(self, seconds: float):
        self.now = self.now + timedelta(seconds=seconds)


@pytest.fixture
def clock():
    return FakeClock()


@pytest.fixture
def executor():
    return FakeExecutor()


@pytest.fixture
def journal():
    return InMemoryActionJournal()


@pytest.fixture
def gate(clock, executor, journal):
    volume = FlightVolume(
        home_latitude_deg=9.3370,
        home_longitude_deg=2.6300,
        max_radius_m=20.0,
        max_height_m=3.0,
    )
    return ApprovalGate(
        volume=volume,
        executor=executor,
        journal=journal,
        ttl=timedelta(seconds=120),
        clock=clock,
    )


def run(coroutine):
    return asyncio.run(coroutine)


def events(journal) -> list[str]:
    return [entry.event for entry in journal.entries]


def test_a_takeoff_is_refused_before_it_is_approved(gate, executor, journal):
    proposal = gate.propose("takeoff", {"altitude_m": 2.0}, proposed_by="agent")

    with pytest.raises(ApprovalError):
        run(gate.execute(proposal.proposal_id))

    assert executor.calls == []
    assert events(journal) == ["proposed", "execution_blocked"]


def test_a_takeoff_runs_after_the_exact_action_is_approved(gate, executor, journal):
    proposal = gate.propose("takeoff", {"altitude_m": 2.0}, proposed_by="agent")
    gate.approve(proposal.proposal_id, approver="Mamadou", digest=proposal.digest)

    result = run(gate.execute(proposal.proposal_id))

    assert executor.calls == [("takeoff", {"altitude_m": 2.0})]
    assert result == {"done": "takeoff"}
    assert events(journal) == ["proposed", "approved", "executed"]


def test_the_journal_names_the_action_the_approver_the_time_and_the_result(
    gate, journal, clock
):
    proposal = gate.propose("takeoff", {"altitude_m": 2.0}, proposed_by="agent")
    clock.advance(5)
    gate.approve(proposal.proposal_id, approver="Mamadou", digest=proposal.digest)
    run(gate.execute(proposal.proposal_id))

    executed = journal.entries[-1]

    assert executed.action == "takeoff"
    assert dict(executed.parameters) == {"altitude_m": 2.0}
    assert executed.proposed_by == "agent"
    assert executed.approver == "Mamadou"
    assert executed.at == datetime(2026, 12, 15, 10, 0, 5, tzinfo=UTC)
    assert dict(executed.result) == {"done": "takeoff"}


def test_an_approval_only_covers_the_digest_the_person_saw(gate, executor):
    proposal = gate.propose("takeoff", {"altitude_m": 2.0}, proposed_by="agent")

    with pytest.raises(ApprovalError):
        gate.approve(proposal.proposal_id, approver="Mamadou", digest="0" * 64)

    with pytest.raises(ApprovalError):
        run(gate.execute(proposal.proposal_id))
    assert executor.calls == []


def test_the_digest_changes_with_the_parameters(gate):
    low = gate.propose("takeoff", {"altitude_m": 1.0}, proposed_by="agent")
    high = gate.propose("takeoff", {"altitude_m": 2.0}, proposed_by="agent")

    assert low.digest != high.digest


def test_the_agent_cannot_approve_its_own_proposal(gate):
    proposal = gate.propose("takeoff", {"altitude_m": 2.0}, proposed_by="agent")

    with pytest.raises(ApprovalError):
        gate.approve(proposal.proposal_id, approver="agent", digest=proposal.digest)


@pytest.mark.parametrize("approver", ["", "   "])
def test_an_approval_needs_a_named_person(gate, approver):
    proposal = gate.propose("takeoff", {"altitude_m": 2.0}, proposed_by="agent")

    with pytest.raises(ApprovalError):
        gate.approve(proposal.proposal_id, approver=approver, digest=proposal.digest)


def test_an_approval_cannot_be_used_twice(gate, executor):
    proposal = gate.propose("arm", {}, proposed_by="agent")
    gate.approve(proposal.proposal_id, approver="Mamadou", digest=proposal.digest)
    run(gate.execute(proposal.proposal_id))

    with pytest.raises(ApprovalError):
        run(gate.execute(proposal.proposal_id))

    assert len(executor.calls) == 1


def test_two_concurrent_executions_run_the_action_once(gate, executor):
    proposal = gate.propose("arm", {}, proposed_by="agent")
    gate.approve(proposal.proposal_id, approver="Mamadou", digest=proposal.digest)

    async def both():
        return await asyncio.gather(
            gate.execute(proposal.proposal_id),
            gate.execute(proposal.proposal_id),
            return_exceptions=True,
        )

    outcomes = run(both())

    assert len(executor.calls) == 1
    assert sum(isinstance(outcome, ApprovalError) for outcome in outcomes) == 1


def test_a_rejected_proposal_never_runs(gate, executor, journal):
    proposal = gate.propose("arm", {}, proposed_by="agent")
    gate.reject(proposal.proposal_id, approver="Mamadou", reason="not now")

    with pytest.raises(ApprovalError):
        run(gate.execute(proposal.proposal_id))

    assert executor.calls == []
    assert events(journal) == ["proposed", "rejected", "execution_blocked"]


def test_a_proposal_expires_after_the_time_to_live(gate, executor, journal, clock):
    proposal = gate.propose("arm", {}, proposed_by="agent")
    clock.advance(121)

    with pytest.raises(ApprovalError):
        gate.approve(proposal.proposal_id, approver="Mamadou", digest=proposal.digest)

    assert executor.calls == []
    assert "expired" in events(journal)


def test_an_approval_expires_before_the_action_runs_if_the_person_waits_too_long(
    gate, executor, clock
):
    proposal = gate.propose("arm", {}, proposed_by="agent")
    gate.approve(proposal.proposal_id, approver="Mamadou", digest=proposal.digest)
    clock.advance(121)

    with pytest.raises(ApprovalError):
        run(gate.execute(proposal.proposal_id))

    assert executor.calls == []


def test_a_proposal_outside_the_volume_is_refused_and_journaled(
    gate, executor, journal
):
    with pytest.raises(ActionRefused) as refusal:
        gate.propose("takeoff", {"altitude_m": 10.0}, proposed_by="agent")

    assert "3.0 m" in str(refusal.value)
    assert executor.calls == []
    assert events(journal) == ["refused"]
    assert journal.entries[0].detail == str(refusal.value)


def test_a_waypoint_leaving_the_volume_is_refused(gate):
    far = {"latitude_deg": 9.3375, "longitude_deg": 2.6300, "relative_altitude_m": 2.0}

    with pytest.raises(ActionRefused):
        gate.propose("fly_mission", {"waypoints": [far]}, proposed_by="agent")


def test_an_unknown_action_is_refused(gate, journal):
    with pytest.raises(ActionRefused):
        gate.propose("set_actuator", {}, proposed_by="agent")

    assert events(journal) == ["refused"]


def test_a_proposal_needs_an_author(gate):
    with pytest.raises(ActionRefused):
        gate.propose("arm", {}, proposed_by="")


def test_a_failed_action_is_journaled_and_cannot_be_retried_on_the_same_approval(
    clock, journal
):
    executor = FakeExecutor(error=RuntimeError("link lost"))
    gate = ApprovalGate(
        volume=FlightVolume(
            home_latitude_deg=9.3370,
            home_longitude_deg=2.6300,
            max_radius_m=20.0,
            max_height_m=3.0,
        ),
        executor=executor,
        journal=journal,
        clock=clock,
    )
    proposal = gate.propose("arm", {}, proposed_by="agent")
    gate.approve(proposal.proposal_id, approver="Mamadou", digest=proposal.digest)

    with pytest.raises(RuntimeError):
        run(gate.execute(proposal.proposal_id))
    with pytest.raises(ApprovalError):
        run(gate.execute(proposal.proposal_id))

    assert len(executor.calls) == 1
    assert events(journal) == ["proposed", "approved", "failed", "execution_blocked"]
    assert gate.status(proposal.proposal_id) is ProposalStatus.FAILED


def test_pending_lists_only_the_proposals_waiting_for_a_person(gate):
    waiting = gate.propose("arm", {}, proposed_by="agent")
    approved = gate.propose("land", {}, proposed_by="agent")
    gate.approve(approved.proposal_id, approver="Mamadou", digest=approved.digest)

    assert [p.proposal_id for p in gate.pending()] == [waiting.proposal_id]


def test_an_unknown_proposal_id_is_an_error(gate):
    with pytest.raises(ApprovalError):
        run(gate.execute("nope"))
