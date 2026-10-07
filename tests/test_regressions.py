"""Regression tests for executed checks, diagnostics, and boundary inputs."""

import pytest

from scope_runtime import DRECalculator, Falsifier, ScopeRun, ScopeRuntime
from scope_utils.analyzers import GovernanceCostAnalyzer


@pytest.mark.unit
@pytest.mark.parametrize("window", [1, 2, 5])
def test_drift_includes_current_observation(window: int) -> None:
    calculator = DRECalculator(window)
    for _ in range(window - 1):
        assert not calculator.calculate(2, 2, 0, 0).drift_detected
    assert calculator.calculate(2, 2, 0, 0).drift_detected


@pytest.mark.unit
@pytest.mark.parametrize("current", [(1, 2, 0, 0), (2, 2, 1, 0), (2, 2, 0, 0.5)])
def test_current_progress_prevents_stale_drift(current: tuple) -> None:
    calculator = DRECalculator(2)
    calculator.calculate(2, 2, 0, 0)
    assert calculator.calculate(2, 2, 0, 0).drift_detected
    assert not calculator.calculate(*current).drift_detected


@pytest.mark.unit
def test_admissibility_uses_proposed_values() -> None:
    calculator = DRECalculator(2)
    calculator.calculate(2, 2, 0, 0)
    assert not calculator.check_admissibility(0, 0, 0)[0]
    assert calculator.check_admissibility(-1, 0, 0)[0]
    assert len(calculator.history) == 1


@pytest.mark.unit
@pytest.mark.parametrize("value", [0, -1, True, 1.5])
def test_invalid_drift_window(value: object) -> None:
    with pytest.raises(ValueError, match="positive integer"):
        DRECalculator(value)


@pytest.mark.integration
def test_executed_falsifier_has_trace_and_sticky_trigger(basic_scope_run: ScopeRun) -> None:
    # Evaluate the eliminated candidate first so the following pass exposes result overwrites.
    basic_scope_run.candidate_claim_set.reverse()
    runtime = ScopeRuntime(basic_scope_run)
    result = runtime.execute()
    assert result.admissible
    assert result.final_viable_candidates == 1
    assert basic_scope_run.domain_indexed_falsifiers[0].result is True
    assert result.elimination_traces[0].candidate_name == "Unbounded"
    assert result.elimination_traces[0].falsifier_applied == "Unbounded cost"
    assert [r.new_falsifiers_count for r in result.dre_history] == [1, 0]
    assert result.duration_seconds == result.elapsed_time()
    assert runtime.generate_report()["falsifiers"]["triggered"] == 1


@pytest.mark.integration
def test_descriptive_falsifiers_are_not_reported_as_applied(basic_scope_run: ScopeRun) -> None:
    basic_scope_run.domain_indexed_falsifiers[0].check = None
    runtime = ScopeRuntime(basic_scope_run)
    result = runtime.execute()
    assert result.final_viable_candidates == 2
    assert not result.elimination_traces
    assert runtime.generate_report()["falsifiers"]["total_applied"] == 0
    assert result.dre_history[0].new_falsifiers_count == 0


@pytest.mark.integration
@pytest.mark.parametrize("value", [0, -1, True, 1.5])
def test_invalid_iteration_limit(basic_scope_run: ScopeRun, value: object) -> None:
    with pytest.raises(ValueError, match="positive integer"):
        ScopeRuntime(basic_scope_run).execute(value)
    assert not any(c.eliminated for c in basic_scope_run.candidate_claim_set)


@pytest.mark.integration
def test_critical_violation_stops_before_checks(basic_scope_run: ScopeRun) -> None:
    basic_scope_run.explicit_constraints[0].violated = True
    runtime = ScopeRuntime(basic_scope_run)
    result = runtime.execute()
    assert not result.admissible
    assert "Bounded cost" in result.termination_reason
    assert not basic_scope_run.domain_indexed_falsifiers[0].applied
    assert runtime.generate_report()["constraints"]["violated"] == 1


@pytest.mark.integration
def test_non_boolean_check_cannot_eliminate(basic_scope_run: ScopeRun) -> None:
    basic_scope_run.domain_indexed_falsifiers[0].check = lambda candidate: "false"
    result = ScopeRuntime(basic_scope_run).execute()
    assert not result.admissible
    assert "must return bool" in result.termination_reason
    assert result.final_viable_candidates == 2


@pytest.mark.integration
def test_raising_check_is_reported_as_error(basic_scope_run: ScopeRun) -> None:
    def unavailable(candidate: object) -> bool:
        raise RuntimeError("evidence unavailable")
    basic_scope_run.domain_indexed_falsifiers[0].check = unavailable
    result = ScopeRuntime(basic_scope_run).execute()
    assert not result.admissible
    assert "evidence unavailable" in result.termination_reason
    assert result.execution_completed is not None


@pytest.mark.unit
def test_empty_candidate_overhead(minimal_scope_run: ScopeRun) -> None:
    report = GovernanceCostAnalyzer.estimate_recursion_overhead(minimal_scope_run)
    assert report["total_estimated_overhead"] == 0
    assert report["overhead_factors"]["constraints_per_candidate"] == 0
    assert report["overhead_factors"]["falsifiers_per_candidate"] == 0


@pytest.mark.integration
def test_pre_eliminated_candidates_do_not_inflate_progress(basic_scope_run: ScopeRun) -> None:
    basic_scope_run.candidate_claim_set[1].eliminated = True
    result = ScopeRuntime(basic_scope_run).execute()
    assert result.dre_history[0].delta_h == 0
    assert not result.elimination_traces


@pytest.mark.unit
def test_falsifier_preserves_positional_check() -> None:
    check = lambda candidate: False
    falsifier = Falsifier("Test", "Description", "Method", "domain", 0.5,
                          check, True, False, "Evidence")
    assert falsifier.applied is True
    assert falsifier.result is False
    assert falsifier.evidence == "Evidence"
    assert falsifier.check is check


@pytest.mark.unit
def test_non_callable_check_rejected() -> None:
    with pytest.raises(TypeError, match="callable"):
        Falsifier("Test", "Description", "Method", "domain", 0.5, check="description")


@pytest.mark.unit
@pytest.mark.parametrize("criticality", [-0.1, 1.1, float("nan")])
def test_invalid_criticality_rejected(criticality: float) -> None:
    with pytest.raises(ValueError, match="criticality"):
        Falsifier("Test", "Description", "Method", "domain", criticality)
