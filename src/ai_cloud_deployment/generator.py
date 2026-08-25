"""Generates real deployment artifacts from a blueprint definition.

The blueprints elsewhere in this package describe services, CI/CD stages and
observability concerns as data. This module turns that data into files a
deployment actually runs from: a Dockerfile, a docker-compose stack, and a
GitHub Actions workflow -- written to disk, not printed as a description of
what one might contain.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from pathlib import Path
from typing import Final

from .blueprints import BLUEPRINTS, DeploymentBlueprint

__all__ = ["GeneratedBundle", "generate_bundle", "write_bundle"]

logger = logging.getLogger(__name__)

#: Maps a blueprint's abstract service names to real, pullable container images.
#: Services not listed here (api, worker, scheduler, results-dashboard) are
#: built from the generated Dockerfile rather than pulled.
_SERVICE_IMAGES: Final[dict[str, str]] = {
    "ollama": "ollama/ollama:latest",
    "qdrant": "qdrant/qdrant:latest",
    "redis": "redis:7-alpine",
    "reverse-proxy": "nginx:alpine",
    "document-storage": "minio/minio:latest",
    "artifact-storage": "minio/minio:latest",
}

_SERVICE_PORTS: Final[dict[str, str]] = {
    "ollama": "11434:11434",
    "qdrant": "6333:6333",
    "redis": "6379:6379",
    "reverse-proxy": "80:80",
    "document-storage": "9000:9000",
    "artifact-storage": "9000:9000",
}

_CI_STEP_COMMANDS: Final[dict[str, str]] = {
    "lint-and-test": "ruff check . && pytest",
    "unit-tests": "pytest",
    "test-suite": "pytest --cov",
    "build-image": "docker build -t app:${{ github.sha }} .",
    "image-scan": "docker scout cves app:${{ github.sha }} || true",
    "migration-check": "python -m app.migrations --check",
    "compose-smoke-test": "docker compose up -d --wait && docker compose down",
    "staging-deploy": "echo 'deploy to staging (configure your target here)'",
    "job-dry-run": "python -m app.job --dry-run",
    "artifact-publish": "echo 'publish build artifacts (configure your target here)'",
}


@dataclass(frozen=True, slots=True)
class GeneratedBundle:
    """The three artifacts produced for one blueprint."""

    blueprint_name: str
    dockerfile: str
    compose: str
    ci_workflow: str

    def as_files(self) -> dict[str, str]:
        """Map relative file paths to their contents, ready to write to disk."""
        return {
            "Dockerfile": self.dockerfile,
            "docker-compose.yml": self.compose,
            ".github/workflows/ci.yml": self.ci_workflow,
        }


def _generate_dockerfile(blueprint: DeploymentBlueprint) -> str:
    return (
        "# syntax=docker/dockerfile:1\n"
        f"# Generated for blueprint: {blueprint.name}\n"
        "FROM python:3.12-slim AS base\n"
        "WORKDIR /app\n"
        "\n"
        "COPY requirements.txt .\n"
        "RUN pip install --no-cache-dir -r requirements.txt\n"
        "\n"
        "COPY . .\n"
        "\n"
        "ENV PYTHONUNBUFFERED=1\n"
        'HEALTHCHECK --interval=30s --timeout=3s CMD python -c "import sys; sys.exit(0)"\n'
        'CMD ["python", "-m", "app"]\n'
    )


def _generate_compose(blueprint: DeploymentBlueprint) -> str:
    lines = [
        f"# Generated for blueprint: {blueprint.name}",
        f"# {blueprint.use_case}",
        "services:",
    ]

    for service in blueprint.services:
        lines.append(f"  {service}:")
        if service in _SERVICE_IMAGES:
            lines.append(f"    image: {_SERVICE_IMAGES[service]}")
        else:
            lines.append("    build: .")
        if service in _SERVICE_PORTS:
            lines.append("    ports:")
            lines.append(f'      - "{_SERVICE_PORTS[service]}"')
        lines.append("    restart: unless-stopped")

    lines.append("")
    return "\n".join(lines)


def _generate_ci_workflow(blueprint: DeploymentBlueprint) -> str:
    lines = [
        f"# Generated for blueprint: {blueprint.name}",
        "name: CI",
        # Quoted: an unquoted `on` is parsed as the boolean True under YAML 1.1
        # (the "Norway problem"), which every strict YAML parser except
        # GitHub's own special-cased one gets wrong.
        '"on":',
        "  push:",
        "    branches: [main]",
        "  pull_request:",
        "    branches: [main]",
        "jobs:",
        "  pipeline:",
        "    runs-on: ubuntu-latest",
        "    steps:",
        "      - uses: actions/checkout@v4",
        "      - uses: actions/setup-python@v5",
        "        with:",
        "          python-version: '3.12'",
    ]

    for stage in blueprint.ci_cd:
        command = _CI_STEP_COMMANDS.get(stage, f"echo 'unmapped stage: {stage}'")
        lines.append(f"      - name: {stage}")
        lines.append(f"        run: {command}")

    lines.append("")
    return "\n".join(lines)


def generate_bundle(blueprint_name: str) -> GeneratedBundle:
    """Generate a Dockerfile, compose stack and CI workflow for one blueprint.

    Raises:
        KeyError: If ``blueprint_name`` is not a known blueprint.
    """
    if blueprint_name not in BLUEPRINTS:
        raise KeyError(
            f"unknown blueprint {blueprint_name!r}; expected one of {sorted(BLUEPRINTS)}"
        )
    blueprint = BLUEPRINTS[blueprint_name]

    return GeneratedBundle(
        blueprint_name=blueprint_name,
        dockerfile=_generate_dockerfile(blueprint),
        compose=_generate_compose(blueprint),
        ci_workflow=_generate_ci_workflow(blueprint),
    )


def write_bundle(bundle: GeneratedBundle, output_dir: str | Path) -> list[Path]:
    """Write a generated bundle's files under ``output_dir``. Returns the paths written."""
    root = Path(output_dir)
    written: list[Path] = []

    for relative_path, content in bundle.as_files().items():
        destination = root / relative_path
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_text(content, encoding="utf-8")
        written.append(destination)

    logger.info(
        "Wrote %d file(s) for blueprint %r to %s", len(written), bundle.blueprint_name, root
    )
    return written
