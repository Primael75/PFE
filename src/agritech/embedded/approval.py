"""Explicit human approval before any physical action of the drone.

ADR-0004, safety rule 1: the agent proposes, a person approves that exact
action, the action runs, and every step is journaled. The agent never holds
the means to approve or to run: it only calls `ApprovalGate.propose`.

Domain code: no drone library, no network, no file. The drone and the journal
sit behind the `ActionExecutor` and `ActionJournal` ports.
"""

import hashlib
import json
import logging
import uuid
from collections.abc import Callable, Mapping
from dataclasses import dataclass, replace
from datetime import UTC, datetime, timedelta
from enum import StrEnum
from types import MappingProxyType
from typing import Any, Protocol

from agritech.embedded.flight_volume import FlightVolume

logger = logging.getLogger(__name__)

# The eight tools of mavlink-mcp that can move the drone.
ACTION_TOOLS = frozenset(
    {
        "arm",
        "disarm",
        "takeoff",
        "land",
        "hold",
        "return_to_launch",
        "goto_location",
        "fly_mission",
    }
)
DEFAULT_TTL = timedelta(seconds=120)


class ActionRefused(Exception):
    """The proposal breaks a rule and never reaches a person."""


class ApprovalError(Exception):
    """The approval or the execution is not allowed in the proposal's state."""


class ProposalStatus(StrEnum):
    PROPOSED = "proposed"
    APPROVED = "approved"
    REJECTED = "rejected"
    EXECUTING = "executing"
    EXECUTED = "executed"
    FAILED = "failed"
    EXPIRED = "expired"


@dataclass(frozen=True, slots=True)
class ActionProposal:
    proposal_id: str
    action: str
    parameters: Mapping[str, Any]
    proposed_by: str
    proposed_at: datetime
    expires_at: datetime

    @property
    def digest(self) -> str:
        """Fingerprint of the exact action, shown to the person who approves."""
        canonical = json.dumps(
            {"action": self.action, "parameters": self.parameters},
            sort_keys=True,
            separators=(",", ":"),
            default=str,
        )
        return hashlib.sha256(canonical.encode("utf-8")).hexdigest()

    @property
    def summary(self) -> str:
        arguments = ", ".join(f"{k}={v!r}" for k, v in sorted(self.parameters.items()))
        return f"{self.action}({arguments})"


@dataclass(frozen=True, slots=True)
class JournalEntry:
    at: datetime
    event: str
    proposal_id: str
    action: str
    parameters: Mapping[str, Any]
    proposed_by: str
    approver: str | None = None
    detail: str = ""
    result: Mapping[str, Any] | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "at": self.at.isoformat(),
            "event": self.event,
            "proposal_id": self.proposal_id,
            "action": self.action,
            "parameters": dict(self.parameters),
            "proposed_by": self.proposed_by,
            "approver": self.approver,
            "detail": self.detail,
            "result": None if self.result is None else dict(self.result),
        }


class ActionExecutor(Protocol):
    async def execute(
        self, action: str, parameters: Mapping[str, Any]
    ) -> Mapping[str, Any]: ...


class ActionJournal(Protocol):
    def record(self, entry: JournalEntry) -> None: ...


@dataclass(frozen=True, slots=True)
class _Record:
    proposal: ActionProposal
    status: ProposalStatus
    approver: str | None = None


def _utc_now() -> datetime:
    return datetime.now(UTC)


class ApprovalGate:
    def __init__(
        self,
        *,
        volume: FlightVolume,
        executor: ActionExecutor,
        journal: ActionJournal,
        ttl: timedelta = DEFAULT_TTL,
        clock: Callable[[], datetime] = _utc_now,
    ) -> None:
        self._volume = volume
        self._executor = executor
        self._journal = journal
        self._ttl = ttl
        self._clock = clock
        self._records: dict[str, _Record] = {}

    def propose(
        self, action: str, parameters: Mapping[str, Any], proposed_by: str
    ) -> ActionProposal:
        now = self._clock()
        proposal = ActionProposal(
            proposal_id=uuid.uuid4().hex[:12],
            action=action,
            parameters=MappingProxyType(json.loads(json.dumps(parameters))),
            proposed_by=proposed_by.strip(),
            proposed_at=now,
            expires_at=now + self._ttl,
        )
        reason = self._refusal_reason(proposal)
        if reason is not None:
            self._journal_event("refused", proposal, detail=reason)
            raise ActionRefused(reason)
        self._records[proposal.proposal_id] = _Record(proposal, ProposalStatus.PROPOSED)
        self._journal_event("proposed", proposal, detail=proposal.summary)
        return proposal

    def approve(self, proposal_id: str, approver: str, digest: str) -> ActionProposal:
        """Approve the exact action whose digest the person was shown."""
        record = self._current(proposal_id)
        proposal = record.proposal
        problem = self._approval_problem(record, approver, digest)
        if problem is not None:
            self._journal_event(
                "approval_refused", proposal, approver=approver, detail=problem
            )
            raise ApprovalError(problem)
        self._records[proposal_id] = replace(
            record, status=ProposalStatus.APPROVED, approver=approver.strip()
        )
        self._journal_event("approved", proposal, approver=approver.strip())
        return proposal

    def reject(self, proposal_id: str, approver: str, reason: str = "") -> None:
        record = self._current(proposal_id)
        if record.status is not ProposalStatus.PROPOSED:
            raise ApprovalError(f"proposal is {record.status.value}, not pending")
        self._records[proposal_id] = replace(record, status=ProposalStatus.REJECTED)
        self._journal_event(
            "rejected", record.proposal, approver=approver.strip(), detail=reason
        )

    async def execute(self, proposal_id: str) -> Mapping[str, Any]:
        record = self._current(proposal_id)
        proposal = record.proposal
        if record.status is not ProposalStatus.APPROVED:
            detail = f"proposal is {record.status.value}, not approved"
            self._journal_event("execution_blocked", proposal, detail=detail)
            raise ApprovalError(detail)
        # Claimed before the first await: a second call sees EXECUTING and stops.
        self._records[proposal_id] = replace(record, status=ProposalStatus.EXECUTING)
        try:
            result = await self._executor.execute(proposal.action, proposal.parameters)
        except Exception as error:
            self._records[proposal_id] = replace(record, status=ProposalStatus.FAILED)
            self._journal_event(
                "failed", proposal, approver=record.approver, detail=str(error)
            )
            raise
        self._records[proposal_id] = replace(record, status=ProposalStatus.EXECUTED)
        self._journal_event(
            "executed", proposal, approver=record.approver, result=result
        )
        return result

    def pending(self) -> tuple[ActionProposal, ...]:
        waiting = []
        for proposal_id in list(self._records):
            record = self._current(proposal_id)
            if record.status is ProposalStatus.PROPOSED:
                waiting.append(record.proposal)
        return tuple(waiting)

    def status(self, proposal_id: str) -> ProposalStatus:
        return self._current(proposal_id).status

    def _refusal_reason(self, proposal: ActionProposal) -> str | None:
        if not proposal.proposed_by:
            return "a proposal needs an author"
        if proposal.action not in ACTION_TOOLS:
            return f"{proposal.action!r} is not a drone action"
        return self._volume.violation(proposal.action, proposal.parameters)

    def _approval_problem(
        self, record: _Record, approver: str, digest: str
    ) -> str | None:
        if record.status is not ProposalStatus.PROPOSED:
            return f"proposal is {record.status.value}, not pending"
        if not approver.strip():
            return "an approval needs a named person"
        if approver.strip() == record.proposal.proposed_by:
            return "the author of a proposal cannot approve it"
        if digest != record.proposal.digest:
            return "the approved digest is not the one of this action"
        return None

    def _current(self, proposal_id: str) -> _Record:
        record = self._records.get(proposal_id)
        if record is None:
            raise ApprovalError(f"unknown proposal {proposal_id!r}")
        live = (ProposalStatus.PROPOSED, ProposalStatus.APPROVED)
        if record.status in live and self._clock() > record.proposal.expires_at:
            record = replace(record, status=ProposalStatus.EXPIRED)
            self._records[proposal_id] = record
            self._journal_event(
                "expired", record.proposal, approver=record.approver, detail="too late"
            )
        return record

    def _journal_event(
        self,
        event: str,
        proposal: ActionProposal,
        *,
        approver: str | None = None,
        detail: str = "",
        result: Mapping[str, Any] | None = None,
    ) -> None:
        self._journal.record(
            JournalEntry(
                at=self._clock(),
                event=event,
                proposal_id=proposal.proposal_id,
                action=proposal.action,
                parameters=proposal.parameters,
                proposed_by=proposal.proposed_by,
                approver=approver,
                detail=detail,
                result=result,
            )
        )
        logger.info("%s %s %s", event, proposal.proposal_id, proposal.action)
