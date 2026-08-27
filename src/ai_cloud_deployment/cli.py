"""Command-line entry point for ai-cloud-deployment."""

from __future__ import annotations

import argparse
import sys
from collections.abc import Sequence

from .blueprints import BLUEPRINTS, TARGETS
from .curriculum import CLOUDS, LEARNING_SOURCE, OVERVIEW, TITLE, TRACKS
from .generator import generate_bundle, write_bundle
from .planner import CHECKLISTS, ENVIRONMENTS, recommend_path


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="ai-cloud-deployment",
        description="Docker, CI/CD, cloud deployment, and production operations for AI apps",
    )
    subcommands = parser.add_subparsers(dest="command", required=True)
    subcommands.add_parser("info", help="print repo overview")
    subcommands.add_parser("roadmap", help="print curriculum tracks")
    subcommands.add_parser("blueprints", help="list deployment blueprints")

    blueprint_parser = subcommands.add_parser("blueprint", help="show a deployment blueprint")
    blueprint_parser.add_argument("--name", choices=sorted(BLUEPRINTS), required=True)

    subcommands.add_parser("targets", help="list deployment targets")

    target_parser = subcommands.add_parser("target", help="show a deployment target")
    target_parser.add_argument("--name", choices=sorted(TARGETS), required=True)

    checklist_parser = subcommands.add_parser("checklist", help="show rollout checklist")
    checklist_parser.add_argument("--phase", choices=sorted(CHECKLISTS), required=True)

    subcommands.add_parser("matrix", help="show environment matrix")

    recommend_parser = subcommands.add_parser(
        "recommend",
        help="recommend a blueprint and target for a workload and budget",
    )
    recommend_parser.add_argument("--workload", choices=["api", "rag", "batch"], required=True)
    recommend_parser.add_argument("--budget", choices=["free", "low", "team"], required=True)

    generate_parser = subcommands.add_parser(
        "generate", help="write a Dockerfile, compose stack and CI workflow for a blueprint"
    )
    generate_parser.add_argument("--blueprint", choices=sorted(BLUEPRINTS), required=True)
    generate_parser.add_argument("--out", required=True, help="output directory")
    generate_parser.add_argument(
        "--print",
        dest="print_only",
        action="store_true",
        help="print the generated files instead of writing them",
    )

    serve_cmd = subcommands.add_parser(
        "serve", help="run the local web UI (requires the [web] extra)"
    )
    serve_cmd.add_argument("--host", default="127.0.0.1")
    serve_cmd.add_argument("--port", type=int, default=8000)
    return parser


def _print_list(items: Sequence[str]) -> None:
    for item in items:
        print(f"- {item}")


def main(argv: Sequence[str] | None = None) -> int:
    args = _build_parser().parse_args(argv)

    if args.command == "info":
        print(TITLE)
        print("learning source:", LEARNING_SOURCE)
        print("overview:", OVERVIEW)
        print("clouds:", ", ".join(CLOUDS))
        return 0

    if args.command == "roadmap":
        print("learning source:", LEARNING_SOURCE)
        _print_list(TRACKS)
        return 0

    if args.command == "blueprints":
        for blueprint in BLUEPRINTS.values():
            print(f"{blueprint.name}: {blueprint.use_case}")
        return 0

    if args.command == "blueprint":
        blueprint = BLUEPRINTS[args.name]
        print(blueprint.name)
        print("use case:", blueprint.use_case)
        print("services:", ", ".join(blueprint.services))
        print("ci/cd:", ", ".join(blueprint.ci_cd))
        print("observability:", ", ".join(blueprint.observability))
        print("clouds:", ", ".join(blueprint.clouds))
        print("risks:", ", ".join(blueprint.risks))
        return 0

    if args.command == "targets":
        for target in TARGETS.values():
            print(f"{target.name}: {target.best_for}")
        return 0

    if args.command == "target":
        target = TARGETS[args.name]
        print(target.name)
        print("best for:", target.best_for)
        print("strengths:", ", ".join(target.strengths))
        print("tradeoffs:", ", ".join(target.tradeoffs))
        print("fit:", ", ".join(target.fit))
        return 0

    if args.command == "checklist":
        print(f"{args.phase} checklist")
        _print_list(CHECKLISTS[args.phase])
        return 0

    if args.command == "matrix":
        for environment in ENVIRONMENTS:
            print(environment.name)
            print("goal:", environment.goal)
            print("must have:", ", ".join(environment.must_have))
        return 0

    if args.command == "recommend":
        recommendation = recommend_path(workload=args.workload, budget=args.budget)
        print("blueprint:", recommendation["blueprint"])
        print("target:", recommendation["target"])
        print("why:", recommendation["why"])
        print("first steps:", ", ".join(recommendation["first_steps"]))
        return 0

    if args.command == "generate":
        bundle = generate_bundle(args.blueprint)
        if args.print_only:
            for relative_path, content in bundle.as_files().items():
                print(f"--- {relative_path} ---")
                print(content)
            return 0
        written = write_bundle(bundle, args.out)
        for path in written:
            print(f"wrote {path}")
        return 0

    if args.command == "serve":
        try:
            import uvicorn

            from .web import create_app
        except ImportError:
            print(
                "the web UI needs the [web] extra: pip install 'ai-cloud-deployment[web]'",
                file=sys.stderr,
            )
            return 1
        uvicorn.run(create_app(), host=args.host, port=args.port)
        return 0

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
