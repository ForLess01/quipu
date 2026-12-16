"""Release lifecycle, activation and rollback (docs/06:14-33,116-135; T-ML-10)."""

import pytest

from app.mlops.gate import GateDecision, Verdict
from app.mlops.registry import (
    AuditAction,
    InMemoryRegistryRepository,
    Release,
    ReleaseConflictError,
    ReleaseNotEligibleError,
    ReleaseRegistry,
    ReleaseStatus,
)

PILOT_OK = GateDecision(Verdict.PROPOSE_PILOT, 8, "all_filters_passed")


def make_registry() -> tuple[ReleaseRegistry, InMemoryRegistryRepository]:
    repo = InMemoryRegistryRepository()
    return ReleaseRegistry(repo), repo


def register(
    registry: ReleaseRegistry, release_id: str, *, env: str = "prod", parent: str | None = None
) -> Release:
    return registry.register_candidate(
        environment=env,
        release_id=release_id,
        parent_release_id=parent,
        catalog_version="cat-1",
        feature_store_sha="f" * 64,
        artifact_sha256="a" * 64,
        min_client_version="1.0.0",
        hyperparameters={"seed": 42},
        metrics={"top5": 0.6},
    )


def active_v11(registry: ReleaseRegistry, env: str = "prod") -> None:
    register(registry, "v1.0", env=env)
    registry.bootstrap_active(env, "v1.0", actor="system", reason="bootstrap")
    register(registry, "v1.1", env=env, parent="v1.0")
    registry.apply_gate(env, "v1.1", PILOT_OK, actor="ct")
    registry.activate(env, "v1.1", expected_active_release="v1.0", actor="admin", reason="pilot ok")


def test_register_candidate_starts_as_candidate() -> None:
    registry, _ = make_registry()
    release = register(registry, "v1.0")
    assert release.status is ReleaseStatus.CANDIDATE
    assert release.environment == "prod"


def test_register_rejects_unknown_environment_duplicate_and_missing_parent() -> None:
    registry, _ = make_registry()
    register(registry, "v1.0")
    with pytest.raises(ValueError):
        register(registry, "v1.0")
    with pytest.raises(ValueError):
        register(registry, "x", env="staging")
    with pytest.raises(ValueError):
        register(registry, "v2", parent="ghost")


@pytest.mark.parametrize(
    ("verdict", "status", "action"),
    [
        (Verdict.WAIT, ReleaseStatus.WAITING, None),
        (Verdict.REJECT, ReleaseStatus.REJECTED, None),
        (Verdict.BLOCK, ReleaseStatus.REJECTED, None),
        (Verdict.PROPOSE_PILOT, ReleaseStatus.CANDIDATE, AuditAction.PROPOSE_PILOT),
    ],
)
def test_apply_gate_maps_verdict_to_status(
    verdict: Verdict, status: ReleaseStatus, action: AuditAction | None
) -> None:
    registry, repo = make_registry()
    register(registry, "v1.0")
    decision = GateDecision(verdict, 3, "because")
    release = registry.apply_gate("prod", "v1.0", decision, actor="ct")
    assert release.status is status
    assert release.gate_decision == verdict.value
    assert release.decision_reason == "because"
    logged = [e.action for e in repo.list_audit("prod")]
    assert logged == ([action] if action else [])


def test_apply_gate_never_changes_active_release() -> None:
    registry, repo = make_registry()
    active_v11(registry)
    register(registry, "v1.2", parent="v1.1")
    registry.apply_gate("prod", "v1.2", GateDecision(Verdict.REJECT, 2, "contaminated_batch"), actor="ct")
    assert repo.get_active("prod").release_id == "v1.1"  # type: ignore[union-attr]


def test_activate_requires_a_pilot_proposal() -> None:
    registry, _ = make_registry()
    register(registry, "v1.0")
    registry.bootstrap_active("prod", "v1.0", actor="system", reason="bootstrap")
    register(registry, "v1.1", parent="v1.0")
    registry.apply_gate("prod", "v1.1", GateDecision(Verdict.WAIT, 3, "insufficient_samples"), actor="ct")
    with pytest.raises(ReleaseNotEligibleError):
        registry.activate("prod", "v1.1", expected_active_release="v1.0", actor="a", reason="r")


def test_activate_archives_previous_and_audits_by_environment() -> None:
    for env, action in (("pilot", AuditAction.ACTIVATE_PILOT), ("prod", AuditAction.PROMOTE)):
        registry, repo = make_registry()
        active_v11(registry, env)
        assert repo.get_active(env).release_id == "v1.1"  # type: ignore[union-attr]
        assert repo.get_release(env, "v1.0").status is ReleaseStatus.ARCHIVED  # type: ignore[union-attr]
        assert repo.list_audit(env)[-1].action is action


def test_activate_with_stale_expected_release_conflicts_without_changes() -> None:
    registry, repo = make_registry()
    register(registry, "v1.0")
    registry.bootstrap_active("prod", "v1.0", actor="system", reason="bootstrap")
    register(registry, "v1.1", parent="v1.0")
    registry.apply_gate("prod", "v1.1", PILOT_OK, actor="ct")
    audit_before = len(repo.list_audit("prod"))
    with pytest.raises(ReleaseConflictError):
        registry.activate("prod", "v1.1", expected_active_release="v0.9", actor="a", reason="r")
    assert repo.get_active("prod").release_id == "v1.0"  # type: ignore[union-attr]
    assert repo.get_release("prod", "v1.1").status is ReleaseStatus.CANDIDATE  # type: ignore[union-attr]
    assert len(repo.list_audit("prod")) == audit_before


def test_t_ml_10_rollback_restores_parent_marks_rolled_back_and_audits() -> None:
    registry, repo = make_registry()
    active_v11(registry)
    result = registry.rollback(
        "prod", "v1.0", expected_active_release="v1.1", actor="admin", reason="regression in pilot"
    )
    assert repo.get_active("prod").release_id == "v1.0"  # type: ignore[union-attr]
    assert repo.get_release("prod", "v1.1").status is ReleaseStatus.ROLLED_BACK  # type: ignore[union-attr]
    entry = repo.list_audit("prod")[-1]
    assert entry.action is AuditAction.ROLLBACK
    assert (entry.from_release_id, entry.to_release_id) == ("v1.1", "v1.0")
    assert entry.actor == "admin"
    assert entry.reason == "regression in pilot"
    assert (result.previous_active, result.new_active, result.audit_id) == ("v1.1", "v1.0", entry.audit_id)


def test_rollback_with_wrong_expected_active_raises_conflict_and_changes_nothing() -> None:
    registry, repo = make_registry()
    active_v11(registry)
    audit_before = len(repo.list_audit("prod"))
    with pytest.raises(ReleaseConflictError):
        registry.rollback("prod", "v1.0", expected_active_release="v1.0", actor="a", reason="r")
    assert repo.get_active("prod").release_id == "v1.1"  # type: ignore[union-attr]
    assert repo.get_release("prod", "v1.1").status is ReleaseStatus.ACTIVE  # type: ignore[union-attr]
    assert len(repo.list_audit("prod")) == audit_before


def test_rollback_target_must_be_a_previously_active_release() -> None:
    registry, repo = make_registry()
    active_v11(registry)
    register(registry, "v1.2", parent="v1.1")
    with pytest.raises(ReleaseNotEligibleError):
        registry.rollback("prod", "v1.2", expected_active_release="v1.1", actor="a", reason="r")
    with pytest.raises(ReleaseNotEligibleError):
        registry.rollback("prod", "ghost", expected_active_release="v1.1", actor="a", reason="r")
    assert repo.get_active("prod").release_id == "v1.1"  # type: ignore[union-attr]


def test_rollback_without_active_release_fails_closed() -> None:
    registry, _ = make_registry()
    register(registry, "v1.0")
    with pytest.raises(ReleaseConflictError):
        registry.rollback("prod", "v1.0", expected_active_release="v1.0", actor="a", reason="r")


def test_environments_are_isolated() -> None:
    registry, repo = make_registry()
    active_v11(registry, "pilot")
    register(registry, "v1.0", env="prod")
    registry.bootstrap_active("prod", "v1.0", actor="system", reason="bootstrap")
    assert repo.get_active("prod").release_id == "v1.0"  # type: ignore[union-attr]
    assert repo.get_active("pilot").release_id == "v1.1"  # type: ignore[union-attr]
    with pytest.raises(ReleaseConflictError):
        registry.rollback("prod", "v1.0", expected_active_release="v1.1", actor="a", reason="r")
    assert all(e.environment == "prod" for e in repo.list_audit("prod"))


def test_repository_commit_is_all_or_nothing_and_enforces_single_active() -> None:
    registry, repo = make_registry()
    active_v11(registry)
    v10 = repo.get_release("prod", "v1.0")
    assert v10 is not None
    audit_before = len(repo.list_audit("prod"))
    from dataclasses import replace

    with pytest.raises(ReleaseConflictError):
        repo.commit("prod", [replace(v10, status=ReleaseStatus.ACTIVE)], [])  # v1.1 still active
    assert repo.get_release("prod", "v1.0").status is ReleaseStatus.ARCHIVED  # type: ignore[union-attr]
    assert len(repo.list_audit("prod")) == audit_before


def test_audit_entries_carry_timestamp_and_evidence() -> None:
    registry, repo = make_registry()
    active_v11(registry)
    registry.rollback(
        "prod", "v1.0", expected_active_release="v1.1", actor="admin", reason="r", evidence_sha256="e" * 64
    )
    entry = repo.list_audit("prod")[-1]
    assert entry.evidence_sha256 == "e" * 64
    assert entry.created_at is not None
