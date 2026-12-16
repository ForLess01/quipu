"""Cross-cutting API rules shared by every router (docs/06:133,158; docs/17:73,75)."""

from fastapi import Depends
from fastapi.testclient import TestClient

from app.api.deps import StrictModel, require_admin
from app.mlops.registry import ReleaseRegistry
from tests.api.conftest import ADMIN_KEY


class _Probe(StrictModel):
    topic_id: str
    max_results: int


def _with_probe_routes(app):
    @app.post("/_probe")
    def probe(body: _Probe) -> dict[str, int]:
        return {"max_results": body.max_results}

    @app.get("/_admin_probe", dependencies=[Depends(require_admin)])
    def admin_probe() -> dict[str, bool]:
        return {"ok": True}

    return app


def test_lifespan_wires_database_and_release_registry(make_app) -> None:
    app = make_app()
    with TestClient(app):
        assert app.state.db.execute("SELECT 1").fetchone() == (1,)
        assert isinstance(app.state.registry, ReleaseRegistry)


def test_t_sec_03_unknown_fields_are_rejected_without_echo(make_app) -> None:
    with TestClient(_with_probe_routes(make_app())) as client:
        secret = "my private note about Lake Titicaca"
        response = client.post(
            "/_probe", json={"topic_id": "solar_andes", "max_results": 5, "notes": secret, "query": secret}
        )
    assert response.status_code == 422
    assert secret not in response.text
    assert "notes" in response.text  # the offending field name is reported, its value is not


def test_validation_errors_never_echo_invalid_values(make_app) -> None:
    with TestClient(_with_probe_routes(make_app())) as client:
        response = client.post("/_probe", json={"topic_id": "solar_andes", "max_results": "not-a-number"})
    assert response.status_code == 422
    assert "not-a-number" not in response.text


def test_t_sec_01_admin_key_missing_is_401(make_app) -> None:
    with TestClient(_with_probe_routes(make_app())) as client:
        assert client.get("/_admin_probe").status_code == 401


def test_t_sec_01_admin_key_wrong_is_403(make_app) -> None:
    with TestClient(_with_probe_routes(make_app())) as client:
        response = client.get("/_admin_probe", headers={"X-Admin-Key": "wrong"})
    assert response.status_code == 403


def test_t_sec_01_admin_key_valid_is_accepted(make_app) -> None:
    with TestClient(_with_probe_routes(make_app())) as client:
        response = client.get("/_admin_probe", headers={"X-Admin-Key": ADMIN_KEY})
    assert response.status_code == 200


def test_t_sec_01_admin_fails_closed_without_configured_key(make_app) -> None:
    with TestClient(_with_probe_routes(make_app(admin_key=None))) as client:
        response = client.get("/_admin_probe", headers={"X-Admin-Key": ""})
    assert response.status_code == 403
