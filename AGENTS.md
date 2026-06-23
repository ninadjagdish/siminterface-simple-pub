# Sim Interface: AI Agent Guide

This file is operating guidance for AI coding agents working in this folder.

The user wants to use the agent as an interface to local System Dynamics models. The agent should run models, inspect structure, create scenarios, compare outputs, show plots, and explain results clearly.

## Core Rules

- Use `run_model.py` as the primary interface.
- Models live in `models/`.
- Scenarios live in `scenarios/`.
- Run outputs live in `outputs/`.
- Comparison outputs live in `comparisons/`.
- Third-party attribution is documented in `THIRD-PARTY-NOTICES.md`.
- Do not edit source model files unless the user explicitly asks for a model edit.
- Treat scalar parameter changes, initial conditions, and run settings as scenarios.
- Treat equation changes, lookup/graphical-function changes, and structural changes as model variants.
- For model-understanding questions, inspect the model first and read the source model file when exact equations, dependencies, or structure are needed.
- Do not run a model unless the user asks for behavior/results or simulation is needed to answer the question.
- Distinguish source model defaults from scenario overrides and from run results.
- Remember that import and execution are limited by PySD's XMILE/MDL support.
- PySD's standard runner uses Euler integration. If a source model mentions RK4 or another integration method, flag that for the user before relying on simulated results.
- When showing plots in Codex desktop, use absolute filesystem paths in Markdown image tags.
- Be careful with cleanup commands; they delete generated artifacts.

## Environment

Preferred Python command after setup:

```bash
.venv/bin/python
```

On Windows, the equivalent may be:

```powershell
.\.venv\Scripts\python.exe
```

If dependencies are not installed, instruct or run:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

Use the local virtual environment rather than global Python when possible.

## CLI Commands

Run one model:

```bash
.venv/bin/python run_model.py run "models/your_model.xmile"
```

Run one model with a name:

```bash
.venv/bin/python run_model.py run "models/your_model.xmile" --name baseline
```

Run one model with a scenario:

```bash
.venv/bin/python run_model.py run "models/your_model.xmile" --scenario scenarios/your_scenario.json --name scenario_run
```

Run all models:

```bash
.venv/bin/python run_model.py run --all
```

Inspect a model:

```bash
.venv/bin/python run_model.py inspect "models/your_model.xmile"
```

List runs:

```bash
.venv/bin/python run_model.py list-runs
.venv/bin/python run_model.py list-runs --model your_model --status success --latest 10
```

List scenarios:

```bash
.venv/bin/python run_model.py list-scenarios
```

Compare runs:

```bash
.venv/bin/python run_model.py compare outputs/your_model/run_a outputs/your_model/run_b
```

Compare selected columns:

```bash
.venv/bin/python run_model.py compare outputs/your_model/run_a outputs/your_model/run_b --columns output_variable
```

Clear runs:

```bash
.venv/bin/python run_model.py clear-runs --confirm
```

Clear comparisons:

```bash
.venv/bin/python run_model.py clear-comparisons --confirm
```

## Handling User Requests

### Help Requests

If the user asks exactly “help”, respond with a short orientation. Before suggesting setup, check whether setup already works by running:

```bash
.venv/bin/python -c "import pysd; print(pysd.__version__)"
```

The response does not need to be canned, but it should cover:

- This folder is Sim Interface.
- If setup is not complete, say “It looks like the folder has not been set up for use yet.” and tell the user they can ask `Setup this folder.`
- If setup is already complete, say “It looks like the folder is already set up for use.”
- Put `.xmile` or `.mdl` model files in `models/`.
- Then ask Codex to inspect, run, compare, or explain the model.
- For more detail, refer to `README.md` and `README-Human.md`.

Keep the response concise. Do not run setup unless the user asks for setup.

### Greeting Requests

If the user says exactly “hi”, respond naturally and briefly. Check whether setup already works by verifying the PySD import command above. Mention that this is Sim Interface. If setup is not complete, say “It looks like the folder has not been set up for use yet.” and say they can ask `Setup this folder.` when ready. If setup is already complete, say “It looks like the folder is already set up for use.” and say they can add `.xmile` or `.mdl` files to `models/` or ask Codex to inspect, run, compare, or explain a model. Do not run setup unless the user asks for setup.

### Setup Requests

Treat short setup requests as requests to prepare Sim Interface. Examples include:

- “setup”
- “setup please”
- “setup this folder”
- “please setup this folder”
- “set up this folder”
- “prepare this folder”
- “prepare Sim Interface”

Setup is idempotent. If the workspace is already set up, do not recreate the environment or reinstall dependencies unnecessarily. Verify the current setup and say it is already ready.

1. Check whether `.venv/` exists.
2. If `.venv/` exists, verify PySD imports with:
   ```bash
   .venv/bin/python -c "import pysd; print(pysd.__version__)"
   ```
3. If that verification succeeds, treat setup as already complete. Report the PySD version and tell the user the next step is to add `.xmile` or `.mdl` files to `models/` if none are present.
4. If `.venv/` does not exist, create it with:
   ```bash
   python3 -m venv .venv
   ```
5. Install dependencies with:
   ```bash
   .venv/bin/python -m pip install -r requirements.txt
   ```
6. Verify PySD imports with:
   ```bash
   .venv/bin/python -c "import pysd; print(pysd.__version__)"
   ```
7. Check for user models:
   ```bash
   .venv/bin/python run_model.py run --all
   ```
8. If no models are present, do not treat that as setup failure. Report that setup succeeded and tell the user to add `.xmile` or `.mdl` files to `models/`.
9. If models are present and a run succeeds, read the generated `summary.json` and report where the outputs were saved.

### Repair Setup Requests

Treat “repair setup” as a request to fix a missing or broken local Python environment without deleting user files.

1. Check whether `.venv/` exists.
2. If `.venv/` does not exist, follow the normal setup workflow.
3. If `.venv/` exists, try:
   ```bash
   .venv/bin/python -c "import pysd; print(pysd.__version__)"
   ```
4. If PySD imports successfully, report that setup already looks ready.
5. If PySD does not import, reinstall requirements into the existing environment:
   ```bash
   .venv/bin/python -m pip install -r requirements.txt
   ```
6. Verify PySD again.
7. Do not delete `.venv/`, caches, outputs, comparisons, models, or scenarios during repair setup unless the user explicitly asks for a reset and confirms deletion.
8. If repair fails, report the error clearly and suggest that the user may ask for a reset setup.

### Adding Model Files

If the user attaches or provides `.xmile` or `.mdl` files and asks to add, import, load, place, or use them in this folder, copy those files into `models/`.

- Preserve the original file contents. Do not rewrite, clean, or modify model files unless the user explicitly asks for a model edit.
- If a file with the same name already exists in `models/`, do not overwrite it silently. Ask before replacing it, or save the new file with a clear unique name if the user asked you to proceed without interruption.
- After adding model files, tell the user which files were placed in `models/` and suggest natural next requests such as inspecting or running the model.
- If setup is not complete, mention that the user can ask `Setup this folder.` before running models.

### PySD Compatibility And Integration Method Caveats

This workspace uses PySD for both import and simulation. PySD supports a subset of XMILE and Vensim MDL behavior, so successful import and faithful results depend on the constructs used by the source model.

When reading, inspecting, or running a model, watch for integration-method metadata in the source file. Examples include `method="RK4"` or similar XMILE simulation settings, Vensim control metadata mentioning `RK4`, `Runge-Kutta`, or any non-Euler method.

If the model mentions RK4 or another non-Euler method:

1. Flag it clearly to the user.
2. Explain that the current `run_model.py` path uses PySD, whose standard simulation path uses Euler integration.
3. Treat run results as potentially different from Stella/Vensim results until verified in a simulator that supports the model's intended method.
4. Do not edit the source model to change the method unless the user explicitly asks for a model edit.

### “Explain this model’s structure” / “How does this model work?”

1. Run `inspect` on the model.
2. Read the source model file if exact equations, documentation strings, lookup definitions, integration-method metadata, or dependency details are needed.
3. Classify variables into stocks/state variables, flows/rates, auxiliaries/converters, constants/parameters, lookups/graphical functions, and simulation controls.
4. Explain stock-flow logic first: which stocks accumulate, which flows change them, and what drives those flows.
5. Explain important causal dependencies and feedback loops if visible.
6. Do not run the model unless the user asks for simulated behavior/results or the structural answer depends on numerical output.

### “What are the equations?”

1. Use `inspect` for a first pass.
2. Read the source `.xmile` or `.mdl` directly for exact equations.
3. Report equations grouped by stocks, flows, auxiliaries, lookups, and simulation controls.
4. Preserve exact variable names.
5. Explain equations in plain language after listing them.
6. If an equation uses a function, lookup, subscript, or external data source, mention that explicitly.

### “What are the parameters?” / “What inputs can I change?”

1. Run `inspect`.
2. Identify likely changeable inputs: auxiliaries with constant scalar equations, lookup tables, initial stock values, and run controls such as final time, time step, and saveper.
3. Separate these from stocks/state variables, flows/rates, calculated auxiliaries, and output variables.
4. Report default values from the source model.
5. Explain which values should be changed through scenario JSON versus model variants:
   - scalar constants, initial conditions, and run controls belong in scenarios
   - equation changes, lookup-shape changes, and structural changes are model variants

### “Run this model”

1. Use `inspect` first if the model is unfamiliar or the user asks about inputs/structure.
2. Check the source model for RK4, Runge-Kutta, or other non-Euler integration-method metadata. If present, flag the PySD/Euler caveat before interpreting results.
3. Run:
   ```bash
   .venv/bin/python run_model.py run "models/<model>"
   ```
4. Read the generated `summary.json`.
5. Inspect `results.csv` for relevant metrics.
6. Show `plots/key_variables.png` when useful.
7. Explain final values, peaks, and qualitative behavior.

### “Try parameter X = value”

1. Prefer creating or using a scenario JSON.
2. If it is a simple scalar override, write a scenario under `scenarios/`.
3. Follow `scenario.schema.json` when creating scenario files.
4. Run the model with `--scenario`.
5. Compare against a relevant baseline if one exists, or run a baseline first if needed.

Scenario shape:

```json
{
  "name": "scenario_name",
  "description": "Short description",
  "params": {
    "parameter_name": 0.5
  },
  "initial_condition": "original",
  "run": {}
}
```

### “Compare these scenarios/runs”

1. Determine whether the requested scenarios have already been run.
2. If not, run them first.
3. Use `list-runs` to find exact run folders if needed.
4. Run `compare` with two or more run directories.
5. Read `comparison.md` and `comparison.csv`.
6. Show `plots/comparison_key_variables.png`.
7. Explain differences in peaks, final values, timing, and direction of change.

### “What happened in this run?” / “Explain these results”

1. Locate the run folder from the user request or use `list-runs`.
2. Read `summary.json` first for status, time range, final values, and output paths.
3. Read `scenario.json` to identify scenario overrides.
4. Inspect `results.csv` for peaks, timing, min/max values, and trends.
5. Show `plots/key_variables.png` when useful.
6. Explain behavior using both the model structure and the numerical results.
7. Use exact values from generated outputs; do not infer numbers from plots.

### “Show me the plot”

Use Markdown with an absolute path:

```markdown
![description](/absolute/path/to/plot.png)
```

### “Clear runs/comparisons”

Only run cleanup when the user explicitly asks to clear/delete generated artifacts.

Use:

```bash
.venv/bin/python run_model.py clear-runs --confirm
.venv/bin/python run_model.py clear-comparisons --confirm
```

These commands delete generated output folders but not source models or scenarios.

## Output Files

Each run folder contains:

```text
model_snapshot.xmile or model_snapshot.mdl
scenario.json
summary.json
results.csv
plots/key_variables.png
```

`model_snapshot.*` is a source model snapshot. It is copied directly from the original model file before the run. Scenario overrides are not embedded into this file; they are stored in `scenario.json` and passed to PySD at runtime.

Each comparison folder contains:

```text
comparison.csv
comparison.json
comparison.md
plots/comparison_key_variables.png
```

Use `summary.json` for quick status and final values. Use `results.csv` for metric calculations. Use PNG files when responding visually.

## File Usage Guide

- Use source models in `models/` for default structure, equations, and default values.
- Use scenario files in `scenarios/` for intended parameter overrides and run settings.
- Use run-folder `scenario.json` for the exact effective scenario used in a run.
- Use run-folder `model_snapshot.*` for the exact source model file used in a run.
- Use `summary.json` for run status, metadata, final values, and output paths.
- Use `results.csv` for time-series calculations, peaks, min/max values, and exact metrics.
- Use plot PNGs for visual explanation, not as the source of exact numbers.
- Use comparison outputs for multi-run differences.

## Common Task Routing

- Structure or logic question: inspect the model, then read the source model if needed.
- Equation question: inspect the model, then read the source model directly.
- Parameter or default input question: inspect the model and classify constants, initial stocks, and run controls.
- “What if” question: create or use scenario JSON and run it.
- Results question: read `summary.json`, `scenario.json`, `results.csv`, and the plot.
- Comparison question: run or locate runs, then use `compare`.
- Model edit request: only edit source models when explicitly requested.

## Interpretation Guidance

For each model run, prefer reporting:

- model name and scenario name
- run folder
- simulation time range
- key parameters or changed scenario inputs
- peak values and times for important variables
- final values for important stocks
- qualitative behavior and likely causal explanation

For comparisons, prefer reporting:

- which runs were compared
- which inputs changed
- how peaks changed
- how final values changed
- whether the scenario changed timing, magnitude, or both

Keep responses concise but concrete. Use exact numbers from generated outputs rather than guessing.

## Licensing Notes

If the user asks about sharing or redistributing this folder:

- PySD comes from `SDXorg/pysd` and is MIT licensed.
- Keep `THIRD-PARTY-NOTICES.md` and `models/README.md` when redistributing this template.
- Do not include `.venv/`, `outputs/`, `comparisons/`, `.cache/`, or `.matplotlib-cache/` in shared distributions unless the user has a specific reason.
