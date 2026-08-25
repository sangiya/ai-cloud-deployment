"""Curriculum metadata for ai-cloud-deployment."""

from __future__ import annotations

LEARNING_SOURCE = "Cloud_Deployment_Curriculum.pdf"
TITLE = "AI Cloud Deployment"
OVERVIEW = "Free-first deployment patterns for local, container, and managed AI systems."
CLOUDS = ["Docker", "AWS", "Azure", "GCP", "Local-first"]
TRACKS = [
    "Containerize API, worker, and retrieval services with predictable startup contracts.",
    "Compare Docker Compose, ECS, Container Apps, and Cloud Run for different AI workloads.",
    "Plan CI/CD, secrets, health checks, logging, metrics, and rollback paths before release.",
    "Deploy existing AI repos as repeatable, monitored services instead of ad-hoc scripts.",
]
