"""Tests for the deployment artifact generator.

Generated YAML is parsed with a real YAML parser rather than checked with
string matching, so a change that produces invalid YAML fails the suite
immediately instead of only being caught when someone runs ``docker compose
up`` against it.
"""

from __future__ import annotations

import pytest
import yaml

from ai_cloud_deployment.blueprints import BLUEPRINTS
from ai_cloud_deployment.generator import generate_bundle, write_bundle


class TestGenerateBundle:
    @pytest.mark.parametrize("blueprint_name", sorted(BLUEPRINTS))
    def test_generates_all_three_artifacts_for_every_blueprint(self, blueprint_name: str) -> None:
        bundle = generate_bundle(blueprint_name)
        assert bundle.dockerfile
        assert bundle.compose
        assert bundle.ci_workflow

    def test_unknown_blueprint_raises(self) -> None:
        with pytest.raises(KeyError, match="unknown blueprint"):
            generate_bundle("nonexistent-blueprint")

    def test_as_files_maps_expected_relative_paths(self) -> None:
        bundle = generate_bundle("local-inference-api")
        files = bundle.as_files()
        assert set(files) == {"Dockerfile", "docker-compose.yml", ".github/workflows/ci.yml"}


class TestDockerfile:
    def test_starts_from_a_pinned_python_base_image(self) -> None:
        bundle = generate_bundle("rag-service-stack")
        assert bundle.dockerfile.startswith("# syntax=docker/dockerfile:1\n")
        assert "FROM python:3.12-slim" in bundle.dockerfile

    def test_installs_requirements_before_copying_the_rest(self) -> None:
        # Ordering matters for build-cache efficiency: requirements.txt should
        # be copied and installed before the broader COPY . . invalidates the cache.
        bundle = generate_bundle("rag-service-stack")
        requirements_index = bundle.dockerfile.index("COPY requirements.txt")
        full_copy_index = bundle.dockerfile.index("COPY . .")
        assert requirements_index < full_copy_index

    def test_declares_a_healthcheck(self) -> None:
        assert "HEALTHCHECK" in generate_bundle("local-inference-api").dockerfile


class TestComposeGeneration:
    @pytest.mark.parametrize("blueprint_name", sorted(BLUEPRINTS))
    def test_compose_output_is_valid_yaml(self, blueprint_name: str) -> None:
        bundle = generate_bundle(blueprint_name)
        parsed = yaml.safe_load(bundle.compose)
        assert isinstance(parsed, dict)
        assert "services" in parsed

    def test_every_blueprint_service_appears_in_compose(self) -> None:
        bundle = generate_bundle("rag-service-stack")
        parsed = yaml.safe_load(bundle.compose)
        blueprint = BLUEPRINTS["rag-service-stack"]
        assert set(parsed["services"]) == set(blueprint.services)

    def test_known_services_use_real_pullable_images(self) -> None:
        bundle = generate_bundle("rag-service-stack")
        parsed = yaml.safe_load(bundle.compose)
        assert parsed["services"]["qdrant"]["image"] == "qdrant/qdrant:latest"
        assert parsed["services"]["redis"]["image"] == "redis:7-alpine"

    def test_application_services_build_from_the_local_dockerfile(self) -> None:
        bundle = generate_bundle("rag-service-stack")
        parsed = yaml.safe_load(bundle.compose)
        assert parsed["services"]["api"]["build"] == "."
        assert parsed["services"]["worker"]["build"] == "."

    def test_ollama_service_exposes_its_default_port(self) -> None:
        bundle = generate_bundle("local-inference-api")
        parsed = yaml.safe_load(bundle.compose)
        assert "11434:11434" in parsed["services"]["ollama"]["ports"]


class TestCiWorkflowGeneration:
    @pytest.mark.parametrize("blueprint_name", sorted(BLUEPRINTS))
    def test_workflow_output_is_valid_yaml(self, blueprint_name: str) -> None:
        bundle = generate_bundle(blueprint_name)
        parsed = yaml.safe_load(bundle.ci_workflow)
        assert isinstance(parsed, dict)
        assert "jobs" in parsed

    def test_every_ci_stage_becomes_a_step(self) -> None:
        bundle = generate_bundle("rag-service-stack")
        parsed = yaml.safe_load(bundle.ci_workflow)
        step_names = {
            step["name"] for step in parsed["jobs"]["pipeline"]["steps"] if "name" in step
        }
        blueprint = BLUEPRINTS["rag-service-stack"]
        assert step_names == set(blueprint.ci_cd)

    def test_known_stages_map_to_real_commands_not_placeholders(self) -> None:
        bundle = generate_bundle("local-inference-api")
        parsed = yaml.safe_load(bundle.ci_workflow)
        steps = {
            step["name"]: step["run"]
            for step in parsed["jobs"]["pipeline"]["steps"]
            if "name" in step
        }
        assert steps["lint-and-test"] == "ruff check . && pytest"
        assert "docker build" in steps["build-image"]

    def test_triggers_on_push_and_pull_request_to_main(self) -> None:
        bundle = generate_bundle("batch-eval-pipeline")
        parsed = yaml.safe_load(bundle.ci_workflow)
        assert parsed["on"]["push"]["branches"] == ["main"]
        assert parsed["on"]["pull_request"]["branches"] == ["main"]


class TestWriteBundle:
    def test_writes_all_three_files_to_disk(self, tmp_path) -> None:
        bundle = generate_bundle("local-inference-api")
        written = write_bundle(bundle, tmp_path)

        assert len(written) == 3
        assert all(path.exists() for path in written)

    def test_written_dockerfile_matches_the_generated_content(self, tmp_path) -> None:
        bundle = generate_bundle("local-inference-api")
        write_bundle(bundle, tmp_path)
        assert (tmp_path / "Dockerfile").read_text(encoding="utf-8") == bundle.dockerfile

    def test_creates_the_nested_workflows_directory(self, tmp_path) -> None:
        bundle = generate_bundle("local-inference-api")
        write_bundle(bundle, tmp_path)
        assert (tmp_path / ".github" / "workflows" / "ci.yml").exists()

    def test_written_compose_file_is_still_valid_yaml_on_disk(self, tmp_path) -> None:
        bundle = generate_bundle("batch-eval-pipeline")
        write_bundle(bundle, tmp_path)
        on_disk = (tmp_path / "docker-compose.yml").read_text(encoding="utf-8")
        assert yaml.safe_load(on_disk)["services"]
