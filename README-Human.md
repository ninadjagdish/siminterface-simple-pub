# Sim Interface: Human Guide

This folder lets you use an AI coding agent, such as Codex, as an interface to local System Dynamics models.

You add models to `models/`, then ask the agent to inspect model structure, run simulations, create scenarios, compare results, and explain what happened.

This is not a web app or dashboard. It is a local file-based workspace for model analysis.

## Quick Start With Codex

1. Open this folder in Codex.
2. Ask Codex to set up the workspace:

   ```text
   Setup this folder.
   ```

3. Put your `.xmile` or `.mdl` model files in `models/`.
4. Ask Codex questions about your model.

This template is set up for Codex by default, which automatically reads `AGENTS.md`.
If you are using Claude Code instead, rename `AGENTS.md` to `CLAUDE.md` so Claude
Code loads the same project instructions automatically.

## Good Requests

You can ask questions like:

- “Inspect my model in `models/` and explain the stocks, flows, and parameters.”
- “What equations are in this model?”
- “What inputs can I change?”
- “Run my model with default values and show me the results.”
- “Create a scenario where Room Temperature is 60.”
- “Compare the baseline and Room Temperature 60 runs.”
- “Show me the plot.”
- “Explain why this result happened.”

The agent should use `AGENTS.md` for exact operating instructions. For Claude Code,
rename that file to `CLAUDE.md` before starting the agent.

## What The Agent Can Do

- Inspect model structure and explain stocks, flows, auxiliaries, and parameters.
- Read source model equations and explain the model logic.
- Run XMILE (`.xmile`) and Vensim (`.mdl`) models through PySD.
- Create scenario files for parameter changes, initial conditions, and run settings.
- Compare saved runs and explain differences in timing, peaks, and final values.
- Show generated PNG plots.
- Preserve source model snapshots and scenario records for each run.

## PySD Import And Simulation Caveats

This workspace runs models through PySD. That means `.xmile` and `.mdl` import depends on what PySD can parse and execute from those formats. Some source-tool features, functions, graphical functions, data references, units, or metadata may not import or may not behave exactly as they do in Stella, Vensim, or another System Dynamics tool.

PySD's standard simulation path uses Euler integration. If your source model specifies RK4 or another integration method, the current runner may still simulate with Euler. Treat that as a result caveat, especially for models where numerical method affects behavior.

## Folder Layout

```text
models/                         Your XMILE and Vensim model files
scenarios/                      Optional scenario JSON files
outputs/                        Generated model run outputs
comparisons/                    Generated comparison reports and plots
run_model.py                    Main command-line tool used by the agent
requirements.txt                Python dependencies
THIRD-PARTY-NOTICES.md          Upstream licenses and attribution
README-Human.md                 Human setup and usage guide
AGENTS.md                       Instructions for Codex and other agents
```

Add your own `.xmile` or `.mdl` files to `models/`.

## Outputs

Each successful run creates a folder like:

```text
outputs/your_model/2026-06-04_154117/
```

Typical files:

```text
model_snapshot.xmile
scenario.json
summary.json
results.csv
plots/key_variables.png
```

- `model_snapshot.*` is a copy of the source model file used for the run.
- `scenario.json` records the exact parameter overrides and run settings.
- `summary.json` contains run metadata, output paths, and final values.
- `results.csv` contains the full simulated time series.
- `plots/key_variables.png` is a static chart the agent can show or discuss.

Important: scenario values are not embedded into `model_snapshot.*`. The snapshot records the source model, while `scenario.json` records the overrides applied at runtime.

## Scenarios

Scenarios are JSON files that override parameters, initial stock values, or run settings without editing the model file.

Scenario files should follow [`scenario.schema.json`](scenario.schema.json).

Use scenarios for:

- changing scalar constants or parameters
- changing initial stock values
- changing simulation duration or save interval
- limiting returned columns

Use a new model file for:

- changing equations
- changing lookup or graphical functions
- adding or removing stocks, flows, or variables
- changing model structure

Example scenario:

```json
{
  "name": "high_infectivity",
  "description": "Higher infection probability test",
  "params": {
    "contact_infectivity": 0.5
  },
  "initial_condition": {
    "time": 0,
    "stocks": {
      "infectious": 10
    }
  },
  "run": {
    "final_time": 100,
    "saveper": 0.25,
    "return_columns": ["susceptible", "infectious", "recovered"]
  }
}
```

## Manual Python Setup

You usually do not need this section if you are using Codex. Ask Codex to set up the folder instead.

You need Python 3.10 or newer.

### macOS / Linux

From this folder:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

### Windows PowerShell

From this folder:

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

If PowerShell blocks activation, run:

```powershell
Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
```

Then try activating again.

## Manual Command-Line Use

You usually do not need to run these commands yourself. They are here for advanced/manual use.

Run one model:

```bash
python run_model.py run "models/your_model.xmile"
```

Run all models in `models/`:

```bash
python run_model.py run --all
```

Inspect a model:

```bash
python run_model.py inspect "models/your_model.xmile"
```

Run a model with a scenario:

```bash
python run_model.py run "models/your_model.xmile" --scenario scenarios/your_scenario.json --name scenario_run
```

List saved runs:

```bash
python run_model.py list-runs
```

List scenario files:

```bash
python run_model.py list-scenarios
```

Compare saved runs:

```bash
python run_model.py compare outputs/your_model/run_a outputs/your_model/run_b
```

Delete generated run outputs:

```bash
python run_model.py clear-runs --confirm
```

Delete generated comparison outputs:

```bash
python run_model.py clear-comparisons --confirm
```

Cleanup commands delete generated artifacts, not source models or scenario files.

## Licensing And Attribution

This template uses PySD from `SDXorg/pysd`.

PySD is MIT licensed. Keep `THIRD-PARTY-NOTICES.md` with the folder when sharing it.
