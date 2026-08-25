"""Deployment blueprints and target comparisons."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class DeploymentBlueprint:
    """A reusable service deployment pattern."""

    name: str
    use_case: str
    services: tuple[str, ...]
    ci_cd: tuple[str, ...]
    observability: tuple[str, ...]
    clouds: tuple[str, ...]
    risks: tuple[str, ...]


@dataclass(frozen=True)
class DeploymentTarget:
    """A deploy destination with tradeoffs."""

    name: str
    best_for: str
    strengths: tuple[str, ...]
    tradeoffs: tuple[str, ...]
    fit: tuple[str, ...]


BLUEPRINTS = {
    "local-inference-api": DeploymentBlueprint(
        name="local-inference-api",
        use_case="Fast local LLM API with Ollama and a thin app service for free experimentation.",
        services=("api", "ollama", "reverse-proxy"),
        ci_cd=("lint-and-test", "build-image", "compose-smoke-test"),
        observability=("structured-logs", "request-latency", "health-endpoint"),
        clouds=("Docker", "Local-first", "GCP"),
        risks=("large-model-memory-pressure", "missing-auth", "single-host-failure"),
    ),
    "rag-service-stack": DeploymentBlueprint(
        name="rag-service-stack",
        use_case="RAG application with API, vector store, caching, and background indexing.",
        services=("api", "worker", "qdrant", "redis", "document-storage"),
        ci_cd=("test-suite", "image-scan", "migration-check", "staging-deploy"),
        observability=("retrieval-quality-metrics", "queue-depth", "trace-correlation"),
        clouds=("Docker", "AWS", "Azure", "GCP"),
        risks=("embedding-drift", "index-backfill-time", "stateful-service-ops"),
    ),
    "batch-eval-pipeline": DeploymentBlueprint(
        name="batch-eval-pipeline",
        use_case="Offline evaluation or content generation jobs triggered on schedule.",
        services=("scheduler", "worker", "artifact-storage", "results-dashboard"),
        ci_cd=("unit-tests", "job-dry-run", "artifact-publish"),
        observability=("job-success-rate", "runtime-cost", "failure-alerts"),
        clouds=("Docker", "AWS", "Azure", "GCP"),
        risks=("retry-storms", "idempotency-gaps", "unbounded-output-cost"),
    ),
}


TARGETS = {
    "docker-compose": DeploymentTarget(
        name="docker-compose",
        best_for="Free local development, demos, and single-machine portfolio delivery.",
        strengths=("zero-cloud-cost", "fast iteration", "easy service wiring"),
        tradeoffs=("single-host", "manual scaling", "weak secret isolation"),
        fit=("api", "rag", "batch"),
    ),
    "aws-ecs": DeploymentTarget(
        name="aws-ecs",
        best_for=(
            "Container services that need steady production hosting with managed rollout control."
        ),
        strengths=("mature networking", "good IAM model", "service autoscaling"),
        tradeoffs=("more setup", "cost overhead", "broader AWS surface area"),
        fit=("api", "rag"),
    ),
    "azure-container-apps": DeploymentTarget(
        name="azure-container-apps",
        best_for=(
            "Teams shipping internal copilots with simple revisions and Azure-native integrations."
        ),
        strengths=("revision-based rollouts", "easy ingress", "good Azure fit"),
        tradeoffs=("less control than AKS", "can hide platform details", "regional variance"),
        fit=("api", "rag", "batch"),
    ),
    "gcp-cloud-run": DeploymentTarget(
        name="gcp-cloud-run",
        best_for="Low-ops stateless containers with scale-to-zero and strong free/low-cost entry.",
        strengths=("simple deploys", "scale-to-zero", "good cost profile"),
        tradeoffs=("request-time limits", "stateful pieces externalized", "GPU paths vary"),
        fit=("api", "batch"),
    ),
}
