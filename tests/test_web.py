from fastapi.testclient import TestClient

from ai_cloud_deployment.web import create_app


def _client() -> TestClient:
    return TestClient(create_app())


class TestIndex:
    def test_serves_html(self) -> None:
        response = _client().get("/")
        assert response.status_code == 200
        assert "AI Cloud Deployment" in response.text


class TestGenerate:
    def test_generates_a_real_bundle(self) -> None:
        response = _client().get("/api/generate/rag-service-stack")
        assert response.status_code == 200
        body = response.json()
        assert "FROM python" in body["dockerfile"]
        assert "services:" in body["compose"]
        assert '"on":' in body["ci_workflow"]

    def test_404_for_an_unknown_blueprint(self) -> None:
        response = _client().get("/api/generate/not-a-blueprint")
        assert response.status_code == 404


class TestRecommend:
    def test_recommends_a_free_rag_path(self) -> None:
        response = _client().get("/api/recommend", params={"workload": "rag", "budget": "free"})
        assert response.status_code == 200
        body = response.json()
        assert body["blueprint"] == "rag-service-stack"
        assert body["target"] == "docker-compose"


class TestChecklist:
    def test_returns_the_pre_checklist(self) -> None:
        response = _client().get("/api/checklist/pre")
        assert response.status_code == 200
        assert len(response.json()["items"]) > 0

    def test_404_for_an_unknown_phase(self) -> None:
        response = _client().get("/api/checklist/mid")
        assert response.status_code == 404


class TestTargetsAndMatrix:
    def test_lists_targets(self) -> None:
        response = _client().get("/api/targets")
        assert response.status_code == 200
        assert len(response.json()["targets"]) > 0

    def test_lists_environment_matrix(self) -> None:
        response = _client().get("/api/matrix")
        assert response.status_code == 200
        names = [s["name"] for s in response.json()["stages"]]
        assert "prod" in names
