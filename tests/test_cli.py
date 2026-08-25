from ai_cloud_deployment.cli import main


def test_info_command(capsys) -> None:
    assert main(["info"]) == 0
    output = capsys.readouterr().out
    assert "AI Cloud Deployment" in output
    assert "Cloud_Deployment_Curriculum.pdf" in output


def test_blueprint_command(capsys) -> None:
    assert main(["blueprint", "--name", "rag-service-stack"]) == 0
    output = capsys.readouterr().out
    assert "qdrant" in output
    assert "retrieval-quality-metrics" in output


def test_checklist_command(capsys) -> None:
    assert main(["checklist", "--phase", "pre"]) == 0
    output = capsys.readouterr().out
    assert "Pin model, image, and dependency versions." in output


def test_recommend_free_api(capsys) -> None:
    assert main(["recommend", "--workload", "api", "--budget", "free"]) == 0
    output = capsys.readouterr().out
    assert "docker-compose" in output
    assert "local-inference-api" in output
