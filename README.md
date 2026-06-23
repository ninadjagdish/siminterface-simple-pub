# Sim Interface - Simple

This folder is a local workspace for using an AI coding agent to inspect, run, and discuss System Dynamics models.

This is a simple demo project. It is provided as-is and is not actively maintained.

## Who This Is For

This is for people who want a simple intelligence interface to local System Dynamics models: drop model files into a folder, ask plain-language questions, get structure summaries, runs, comparisons, plots, and explanations.

The goal is low setup and low ceremony. You do not need to set up MCP, know what MCP is, or run a hosted service.

This is not intended to be an enterprise-grade modeling platform, a full replacement for Stella or Vensim, or a tool for very complex sensitivity analysis and production model governance.

## Overview

Start here:

1. Open this folder in Codex.
2. Ask Codex to set it up.
3. Put XMILE (`.xmile`) or Vensim (`.mdl`) models in `models/`.
4. Ask Codex to inspect, run, compare, and explain them.

For more details:

- Human guide: [`README-Human.md`](README-Human.md)
- Agent operating guide: [`AGENTS.md`](AGENTS.md)

## Set Up With Codex

After opening this folder in Codex, ask:

```text
Setup this folder.
```

Codex will use `AGENTS.md` to understand that this means creating or checking the local Python environment, installing requirements if needed, and reporting next steps.

This template is set up for Codex by default. If you are using Claude Code instead,
rename `AGENTS.md` to `CLAUDE.md` so Claude Code loads the same operating guidance
automatically.

## What You Can Ask

You can ask questions like:

- “Inspect my model in `models/` and explain the model structure.”
- “Run my model with default values and show me the results.”
- “What inputs can I change in this model?”
- “Create a scenario where Room Temperature is 60.”
- “Compare the baseline and scenario runs.”
- “Show me the plot.”

## What This Folder Contains

- `models/`: source XMILE and Vensim models
- `scenarios/`: optional scenario JSON files
- `outputs/`: generated run results
- `comparisons/`: generated comparison reports
- `run_model.py`: command-line runner used by the agent
- `AGENTS.md`: operating instructions for Codex and other agents

Runs produce CSV results, JSON summaries, and static PNG plots so the agent can show exact numbers and visuals.

Manual Python usage is documented in [`README-Human.md`](README-Human.md).

## Simulation Caveats

This workspace uses PySD to import and run XMILE (`.xmile`) and Vensim (`.mdl`) models. Import success depends on PySD's support for the specific XMILE/MDL features, functions, units, lookups, and constructs used by a model.

PySD's standard runner uses Euler integration. If a source model says it should use RK4 or another integration method, treat that as important model metadata: the current runner may still simulate it with Euler, so results can differ from the original Stella/Vensim behavior.

## License And Support

This project is provided as-is under the MIT License. There is no warranty, guarantee, support obligation, or promise that any particular System Dynamics model will import, run, or produce expected results.

This repository is not actively maintained. Issues and pull requests may not be reviewed or answered. See [`LICENSE`](LICENSE) and [`SUPPORT.md`](SUPPORT.md).
