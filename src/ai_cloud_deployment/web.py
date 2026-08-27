"""A local, single-user web UI over blueprint generation and the planner.

No auth, no persistence, no multi-tenancy -- a developer tool run on
one machine, not a hosted product. FastAPI serves both the JSON
endpoints and a single static HTML/JS page directly.
"""

from __future__ import annotations

from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse

from .blueprints import BLUEPRINTS, TARGETS
from .generator import generate_bundle
from .planner import CHECKLISTS, ENVIRONMENTS, recommend_path

__all__ = ["create_app"]

_PAGE = (
    """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>AI Cloud Deployment</title>
<style>
  body { font-family: system-ui, sans-serif; max-width: 900px; margin: 2rem auto; padding: 0 1rem; color: #18181b; }
  h1 { font-size: 1.25rem; }
  h2 { font-size: 1rem; margin-top: 2.5rem; border-top: 1px solid #e4e4e7; padding-top: 1.5rem; }
  select { width: 100%; box-sizing: border-box; font-size: 0.85rem; padding: 0.5rem; border: 1px solid #d4d4d8; border-radius: 6px; margin-top: 0.4rem; }
  button { background: #18181b; color: white; border: none; border-radius: 6px; padding: 0.4rem 0.9rem; cursor: pointer; font-size: 0.85rem; margin-top: 0.5rem; }
  button:hover { background: #3f3f46; }
  pre { background: #fafafa; border: 1px solid #e4e4e7; border-radius: 6px; padding: 0.75rem; font-size: 0.78rem; overflow-x: auto; white-space: pre-wrap; margin-top: 0.5rem; }
  .tabs { display: flex; gap: 0.4rem; margin-top: 0.75rem; }
  .tabs button { background: #f4f4f5; color: #18181b; margin-top: 0; }
  .tabs button.active { background: #18181b; color: white; }
  table { border-collapse: collapse; width: 100%; margin-top: 0.5rem; font-size: 0.82rem; }
  th, td { border: 1px solid #e4e4e7; padding: 0.35rem 0.5rem; text-align: left; vertical-align: top; }
  th { background: #fafafa; }
  .row { display: flex; gap: 0.75rem; }
  .row > div { flex: 1; }
</style>
</head>
<body>
<h1>AI Cloud Deployment</h1>

<h2>Generate a deployment bundle</h2>
<select id="blueprint-select"></select>
<button onclick="runGenerate()">Generate</button>
<div class="tabs" id="tabs"></div>
<pre id="artifact-out"></pre>

<h2>Recommend a path</h2>
<div class="row">
  <div>
    <label>Workload</label>
    <select id="rec-workload"><option value="api">api</option><option value="rag">rag</option><option value="batch">batch</option></select>
  </div>
  <div>
    <label>Budget</label>
    <select id="rec-budget"><option value="free">free</option><option value="low">low</option><option value="team">team</option></select>
  </div>
</div>
<button onclick="runRecommend()">Recommend</button>
<pre id="recommend-out"></pre>

<h2>Deployment targets</h2>
<table id="targets-table"></table>

<h2>Environment matrix</h2>
<table id="matrix-table"></table>

<h2>Rollout checklist</h2>
<select id="checklist-phase"><option value="pre">pre</option><option value="post">post</option></select>
<button onclick="runChecklist()">Show checklist</button>
<pre id="checklist-out"></pre>

<script>
const BLUEPRINTS = """
    + str(list(BLUEPRINTS)).replace("'", '"')
    + """;
let currentBundle = null;
let currentTab = 'dockerfile';

const blueprintSelect = document.getElementById('blueprint-select');
BLUEPRINTS.forEach(b => { const o = document.createElement('option'); o.value = b; o.textContent = b; blueprintSelect.appendChild(o); });

async function get(url) {
  const res = await fetch(url);
  const data = await res.json();
  if (!res.ok) throw new Error(data.detail || 'request failed');
  return data;
}

function showTab(name) {
  currentTab = name;
  document.querySelectorAll('.tabs button').forEach(b => b.classList.toggle('active', b.dataset.tab === name));
  document.getElementById('artifact-out').textContent = currentBundle[name];
}

async function runGenerate() {
  currentBundle = await get(`/api/generate/${blueprintSelect.value}`);
  const tabs = document.getElementById('tabs');
  tabs.innerHTML = '';
  [['dockerfile', 'Dockerfile'], ['compose', 'docker-compose.yml'], ['ci_workflow', 'ci.yml']].forEach(([key, label]) => {
    const btn = document.createElement('button');
    btn.textContent = label;
    btn.dataset.tab = key;
    btn.onclick = () => showTab(key);
    tabs.appendChild(btn);
  });
  showTab('dockerfile');
}

async function runRecommend() {
  const data = await get(`/api/recommend?workload=${document.getElementById('rec-workload').value}&budget=${document.getElementById('rec-budget').value}`);
  document.getElementById('recommend-out').textContent = JSON.stringify(data, null, 2);
}

async function runChecklist() {
  const data = await get(`/api/checklist/${document.getElementById('checklist-phase').value}`);
  document.getElementById('checklist-out').textContent = data.items.map(i => '- ' + i).join('\\n');
}

async function loadTargets() {
  const data = await get('/api/targets');
  const table = document.getElementById('targets-table');
  table.innerHTML = '<tr><th>target</th><th>best for</th><th>strengths</th><th>tradeoffs</th></tr>';
  data.targets.forEach(t => {
    const tr = document.createElement('tr');
    tr.innerHTML = `<td>${t.name}</td><td>${t.best_for}</td><td>${t.strengths.join(', ')}</td><td>${t.tradeoffs.join(', ')}</td>`;
    table.appendChild(tr);
  });
}

async function loadMatrix() {
  const data = await get('/api/matrix');
  const table = document.getElementById('matrix-table');
  table.innerHTML = '<tr><th>stage</th><th>goal</th><th>must have</th></tr>';
  data.stages.forEach(s => {
    const tr = document.createElement('tr');
    tr.innerHTML = `<td>${s.name}</td><td>${s.goal}</td><td>${s.must_have.join(', ')}</td>`;
    table.appendChild(tr);
  });
}

runGenerate();
runRecommend();
runChecklist();
loadTargets();
loadMatrix();
</script>
</body>
</html>
"""
)


def create_app() -> FastAPI:
    app = FastAPI(title="AI Cloud Deployment")

    @app.get("/", response_class=HTMLResponse)
    def index() -> str:
        return _PAGE

    @app.get("/api/generate/{blueprint_name}")
    def generate(blueprint_name: str) -> dict[str, str]:
        try:
            bundle = generate_bundle(blueprint_name)
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        return {
            "blueprint_name": bundle.blueprint_name,
            "dockerfile": bundle.dockerfile,
            "compose": bundle.compose,
            "ci_workflow": bundle.ci_workflow,
        }

    @app.get("/api/recommend")
    def recommend(workload: str, budget: str) -> dict[str, str | list[str]]:
        return recommend_path(workload, budget)

    @app.get("/api/checklist/{phase}")
    def checklist(phase: str) -> dict[str, list[str]]:
        if phase not in CHECKLISTS:
            raise HTTPException(status_code=404, detail=f"unknown phase {phase!r}")
        return {"items": list(CHECKLISTS[phase])}

    @app.get("/api/targets")
    def targets() -> dict[str, list[dict[str, object]]]:
        return {
            "targets": [
                {
                    "name": target.name,
                    "best_for": target.best_for,
                    "strengths": list(target.strengths),
                    "tradeoffs": list(target.tradeoffs),
                    "fit": list(target.fit),
                }
                for target in TARGETS.values()
            ]
        }

    @app.get("/api/matrix")
    def matrix() -> dict[str, list[dict[str, object]]]:
        return {
            "stages": [
                {"name": stage.name, "goal": stage.goal, "must_have": list(stage.must_have)}
                for stage in ENVIRONMENTS
            ]
        }

    return app
