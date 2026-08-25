"""Planning helpers for deployment choices and release hygiene."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class EnvironmentStage:
    """Environment requirements at a specific lifecycle stage."""

    name: str
    goal: str
    must_have: tuple[str, ...]


ENVIRONMENTS = (
    EnvironmentStage(
        name="dev",
        goal="Fast local feedback with cheap reproducibility.",
        must_have=("docker-compose", "seed-data", "health-checks", "env-example"),
    ),
    EnvironmentStage(
        name="staging",
        goal="Catch integration and rollout issues before production.",
        must_have=("ci-deploy", "secret-store", "smoke-tests", "error-alerts"),
    ),
    EnvironmentStage(
        name="prod",
        goal="Reliable serving with rollback, visibility, and controlled cost.",
        must_have=("autoscaling-policy", "dashboards", "incident-runbook", "backup-plan"),
    ),
)

CHECKLISTS = {
    "pre": (
        "Pin model, image, and dependency versions.",
        "Add readiness and liveness checks for every service.",
        "Move secrets out of source control and into environment or secret store.",
        "Run a smoke test against the built container image.",
        "Define rollback trigger and owner before release.",
    ),
    "post": (
        "Verify health endpoint, logs, and first request latency.",
        "Check cost-sensitive services such as LLM, vector DB, and storage.",
        "Confirm alerts route to a real operator.",
        "Sample outputs for quality regressions after deployment.",
        "Record release notes and follow-up fixes.",
    ),
}


def recommend_path(workload: str, budget: str) -> dict[str, str | list[str]]:
    """Choose a practical first deployment path for the repo user."""

    if budget == "free":
        if workload == "rag":
            return {
                "blueprint": "rag-service-stack",
                "target": "docker-compose",
                "why": (
                    "RAG needs multiple services, and local Docker is the "
                    "cheapest way to learn orchestration."
                ),
                "first_steps": [
                    "containerize-api-and-worker",
                    "run-qdrant-locally",
                    "add-smoke-test",
                ],
            }
        if workload == "batch":
            return {
                "blueprint": "batch-eval-pipeline",
                "target": "docker-compose",
                "why": (
                    "Scheduled jobs are easy to validate locally before "
                    "paying for managed schedulers."
                ),
                "first_steps": [
                    "package-worker",
                    "persist-results-to-volume",
                    "test-retry-safety",
                ],
            }
        return {
            "blueprint": "local-inference-api",
            "target": "docker-compose",
            "why": "A local API plus Ollama gives a zero-cloud-cost serving path.",
            "first_steps": [
                "containerize-api",
                "mount-ollama-model-cache",
                "add-health-endpoint",
            ],
        }

    if budget == "low":
        if workload == "api":
            return {
                "blueprint": "local-inference-api",
                "target": "gcp-cloud-run",
                "why": "Cloud Run is the cleanest low-ops path for stateless API workloads.",
                "first_steps": [
                    "externalize-state",
                    "build-ci-image-pipeline",
                    "configure-scale-limits",
                ],
            }
        return {
            "blueprint": "batch-eval-pipeline" if workload == "batch" else "rag-service-stack",
            "target": "azure-container-apps",
            "why": "Container Apps gives managed revisions without the heavier platform overhead.",
            "first_steps": [
                "split-secrets-by-environment",
                "add-staging-revision",
                "wire-alerts",
            ],
        }

    return {
        "blueprint": "rag-service-stack" if workload == "rag" else "local-inference-api",
        "target": "aws-ecs",
        "why": (
            "Team-scale production usually benefits from stronger networking and service controls."
        ),
        "first_steps": [
            "define-task-roles",
            "set-autoscaling-thresholds",
            "document-rollback-runbook",
        ],
    }
