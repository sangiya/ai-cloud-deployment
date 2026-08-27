# ai-cloud-deployment

Generates real Dockerfiles, docker-compose stacks, and GitHub Actions CI
workflows from deployment blueprints — plus the planning content (target
comparisons, checklists, environment matrices) to decide which blueprint fits.

Deployment guidance is usually text: a description of what a Dockerfile
*should* contain. This repo turns that description into the file itself.

## Why it exists

- **Artifacts, not descriptions.** `generate --blueprint rag-service-stack`
  writes an actual `Dockerfile`, `docker-compose.yml` and
  `.github/workflows/ci.yml` — services, ports and CI steps all derived from
  the blueprint's data, not typed out by hand each time.
- **Generated YAML is verified as YAML.** The test suite parses every
  generated compose file and workflow with a real YAML parser, which caught a
  genuine bug during development: an unquoted `on:` key in a GitHub Actions
  workflow parses as the boolean `True` under YAML 1.1 (the "Norway problem"),
  which every strict parser except GitHub's own special-cased one gets wrong.
- **Honestly scoped.** Excel, Power BI and Tableau equivalents don't exist
  here for the same reason a "Docker Python API" wouldn't make sense for a
  tool that has none — some tools are UI-driven products, and pretending
  otherwise would be dishonest. Docker and GitHub Actions both have a real,
  well-defined file format to target, so that's what this repo targets.

## Architecture

```
ai_cloud_deployment/
├── blueprints.py    Service/CI/observability definitions per workload pattern
├── generator.py       Dockerfile, compose and CI workflow generation
├── planner.py           Target recommendations, checklists, environment matrix
├── web.py                   Local web UI over generation + planning (optional [web] extra)
└── cli.py                       Command-line entry point
```

## Install

```bash
# macOS / Linux
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
```

```powershell
# Windows (PowerShell)
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -e ".[dev]"
```

No runtime dependencies. PyYAML is a dev-only dependency, used by the test
suite to verify generated YAML actually parses. Add `[web]` to the extras
above (e.g. `.[dev,web]`) for the local web UI covered below.

## Usage

### Web UI

```bash
ai-cloud-deployment serve
```

Opens `http://127.0.0.1:8000`: generate a real Dockerfile,
docker-compose stack, and CI workflow for any blueprint (tabbed view),
get a recommended blueprint/target for a given workload and budget,
and browse the target comparison table, environment matrix, and
rollout checklists — all the same functions the CLI already exposed.
Single-user local tool: no login, no persistence beyond the process.

### CLI

```bash
ai-cloud-deployment recommend --workload rag --budget free
ai-cloud-deployment generate --blueprint rag-service-stack --out ./deploy
```

Real generated `docker-compose.yml` for the RAG blueprint:

```yaml
services:
  api:
    build: .
    restart: unless-stopped
  worker:
    build: .
    restart: unless-stopped
  qdrant:
    image: qdrant/qdrant:latest
    ports:
      - "6333:6333"
    restart: unless-stopped
  redis:
    image: redis:7-alpine
    ports:
      - "6379:6379"
    restart: unless-stopped
```

And the matching CI workflow, generated from the blueprint's `ci_cd` stages:

```yaml
"on":
  push:
    branches: [main]
jobs:
  pipeline:
    steps:
      - name: test-suite
        run: pytest --cov
      - name: image-scan
        run: docker scout cves app:${{ github.sha }} || true
```

### Library

```python
from ai_cloud_deployment import generate_bundle, write_bundle

bundle = generate_bundle("local-inference-api")
write_bundle(bundle, "./deploy")
```

## Design notes

**Known services map to real images; unknown ones build locally.** `qdrant`,
`redis`, `ollama` and the storage services resolve to actual pullable image
tags. Anything not in that mapping (`api`, `worker`, `scheduler`) is assumed
to be application code and gets `build: .` instead — a reasonable default for
services this blueprint format doesn't otherwise describe.

**CI stages that lack a real command still generate valid YAML.** A blueprint
stage without a mapped command falls back to an `echo` placeholder rather than
omitting the step, so the workflow file always has the right shape even before
every command is filled in.

**The Dockerfile orders `COPY` for cache efficiency.** `requirements.txt` is
copied and installed before the broader `COPY . .`, so an application code
change doesn't invalidate the dependency-install layer — a test asserts this
ordering directly.

## Development

```bash
pytest                    # 37 tests, no network required
ruff check src tests
mypy                      # strict
```

## License

MIT © sangiya
