"""Independent, deterministic scenarios shared by the core tests."""

from datetime import datetime
from typing import List

import pytest

from scope_runtime import (
    CandidateStructure, Constraint, EliminationCategory, EliminationTrace,
    Falsifier, ResolutionLevel, ScopeRun,
)


@pytest.fixture
def sample_candidates() -> List[CandidateStructure]:
    return [
        CandidateStructure("Audited", "Bounded review", ["audits available"],
                           ["reviewers"], ["external audit"]),
        CandidateStructure("Unbounded", "Unbounded review", ["unlimited capacity"],
                           ["reviewers", "coordination"], ["self report"]),
    ]


@pytest.fixture
def critical_constraints() -> List[Constraint]:
    return [Constraint("Bounded cost", "Cost must have a limit", True, True, "cost")]


@pytest.fixture
def high_criticality_falsifiers() -> List[Falsifier]:
    return [Falsifier("Unbounded cost", "No cost limit", "Inspect assumptions", "cost", 0.9,
                     check=lambda candidate: "unlimited capacity" in candidate.key_assumptions)]


@pytest.fixture
def multi_domain_falsifiers(high_criticality_falsifiers: List[Falsifier]) -> List[Falsifier]:
    return high_criticality_falsifiers + [
        Falsifier("Audit absence", "No independent audit", "Inspect evidence", "audit", 0.6)
    ]


@pytest.fixture
def basic_scope_run(sample_candidates: List[CandidateStructure],
                    critical_constraints: List[Constraint],
                    high_criticality_falsifiers: List[Falsifier]) -> ScopeRun:
    return ScopeRun(
        host_domain="Test Domain", resolution_level=ResolutionLevel.TECHNICAL,
        candidate_claim_set=sample_candidates, explicit_constraints=critical_constraints,
        dependency_structure={"reviewers": ["training"]},
        domain_indexed_falsifiers=high_criticality_falsifiers,
        operational_discrimination_metric="survivors under executable checks",
        governance_recursion_cost=0.25, scoring_procedure="record triggered checks",
        termination_trigger="no further eliminative work",
        decommissioning_condition="critical constraint violation or drift",
    )


@pytest.fixture
def minimal_scope_run(basic_scope_run: ScopeRun) -> ScopeRun:
    basic_scope_run.candidate_claim_set = []
    basic_scope_run.explicit_constraints = []
    basic_scope_run.domain_indexed_falsifiers = []
    basic_scope_run.dependency_structure = {}
    return basic_scope_run


@pytest.fixture
def complex_scope_run(basic_scope_run: ScopeRun) -> ScopeRun:
    basic_scope_run.candidate_claim_set.extend([
        CandidateStructure(f"Candidate {i}", "Review", ["audits available"],
                           ["reviewers"], ["external audit"])
        for i in range(20)
    ])
    return basic_scope_run


@pytest.fixture
def single_candidate(sample_candidates: List[CandidateStructure]) -> List[CandidateStructure]:
    return sample_candidates[:1]


@pytest.fixture
def sample_elimination_traces() -> List[EliminationTrace]:
    return [EliminationTrace(datetime.now(), "Unbounded", EliminationCategory.EPISTEMIC,
                             "No cost limit", falsifier_applied="Unbounded cost",
                             epistemic_yield=0.9)]
