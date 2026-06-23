#!/usr/bin/env python3
"""Run, inspect, list, and compare PySD-compatible System Dynamics models."""

from __future__ import annotations

import argparse
import csv
import json
import os
import re
import shutil
import sys
import traceback
import xml.etree.ElementTree as ET
from datetime import datetime
from importlib import metadata
from pathlib import Path
from typing import Any


SUPPORTED_EXTENSIONS = {".xmile", ".mdl"}
CONSTANT_COLUMNS = {"INITIAL TIME", "FINAL TIME", "TIME STEP", "SAVEPER"}

os.environ.setdefault("XDG_CACHE_HOME", str(Path(".cache").resolve()))
os.environ.setdefault("MPLCONFIGDIR", str(Path(".matplotlib-cache").resolve()))


def add_run_arguments(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("model", nargs="?", help="Path to a .xmile or .mdl model file.")
    parser.add_argument("--all", action="store_true", help="Run all supported models.")
    parser.add_argument(
        "--models-dir",
        default="models",
        help="Directory searched by --all. Default: models",
    )
    parser.add_argument("--scenario", help="Optional scenario JSON file.")
    parser.add_argument("--name", help="Optional run name.")
    parser.add_argument(
        "--output-dir",
        default="outputs",
        help="Base directory for run outputs. Default: outputs",
    )
    parser.add_argument("--no-plots", action="store_true", help="Skip plots.")
    parser.add_argument(
        "--return-columns",
        help="Comma-separated output columns. Overrides scenario run.return_columns.",
    )


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="System Dynamics model intelligence CLI."
    )
    subparsers = parser.add_subparsers(dest="command")

    run_parser = subparsers.add_parser("run", help="Run one model or all models.")
    add_run_arguments(run_parser)

    compare_parser = subparsers.add_parser("compare", help="Compare two or more runs.")
    compare_parser.add_argument("runs", nargs="+", help="Run folders to compare.")
    compare_parser.add_argument("--name", help="Optional comparison name.")
    compare_parser.add_argument(
        "--columns", help="Comma-separated columns to compare and plot."
    )
    compare_parser.add_argument(
        "--output-dir",
        default="comparisons",
        help="Base directory for comparisons. Default: comparisons",
    )

    list_runs_parser = subparsers.add_parser("list-runs", help="List saved runs.")
    list_runs_parser.add_argument(
        "--output-dir", default="outputs", help="Run output directory."
    )
    list_runs_parser.add_argument("--model", help="Filter by model name.")
    list_runs_parser.add_argument("--status", help="Filter by status.")
    list_runs_parser.add_argument(
        "--latest", type=int, help="Show only the latest N runs."
    )

    list_scenarios_parser = subparsers.add_parser(
        "list-scenarios", help="List scenario JSON files."
    )
    list_scenarios_parser.add_argument(
        "--scenarios-dir", default="scenarios", help="Scenario directory."
    )

    clear_runs_parser = subparsers.add_parser(
        "clear-runs", help="Delete saved run folders."
    )
    clear_runs_parser.add_argument(
        "--output-dir", default="outputs", help="Run output directory."
    )
    clear_runs_parser.add_argument(
        "--confirm",
        action="store_true",
        help="Required. Confirms deletion of saved run folders.",
    )

    clear_comparisons_parser = subparsers.add_parser(
        "clear-comparisons", help="Delete saved comparison folders."
    )
    clear_comparisons_parser.add_argument(
        "--comparisons-dir", default="comparisons", help="Comparison output directory."
    )
    clear_comparisons_parser.add_argument(
        "--confirm",
        action="store_true",
        help="Required. Confirms deletion of saved comparison folders.",
    )

    inspect_parser = subparsers.add_parser("inspect", help="Inspect a model file.")
    inspect_parser.add_argument("model", help="Path to a model file.")

    if len(sys.argv) > 1 and sys.argv[1] not in {
        "run",
        "compare",
        "list-runs",
        "list-scenarios",
        "clear-runs",
        "clear-comparisons",
        "inspect",
        "-h",
        "--help",
    }:
        args = parser.parse_args(["run", *sys.argv[1:]])
        args.legacy_run = True
        return args

    args = parser.parse_args()
    args.legacy_run = False
    return args


def load_json(path: Path | None) -> dict[str, Any]:
    if not path:
        return {}
    with path.open("r", encoding="utf-8") as file:
        data = json.load(file)
    if not isinstance(data, dict):
        raise ValueError(f"Scenario must be a JSON object: {path}")
    return data


def write_json(path: Path, data: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def slugify(value: str) -> str:
    slug = re.sub(r"[^A-Za-z0-9._-]+", "_", value.strip())
    slug = re.sub(r"_+", "_", slug).strip("._-")
    return slug or "run"


def split_csv(value: str | None) -> list[str] | None:
    if not value:
        return None
    return [item.strip() for item in value.split(",") if item.strip()]


def discover_models(models_dir: Path) -> list[Path]:
    if not models_dir.exists():
        raise FileNotFoundError(f"Models directory not found: {models_dir}")
    models = [
        path
        for path in models_dir.rglob("*")
        if path.is_file() and path.suffix.lower() in SUPPORTED_EXTENSIONS
    ]
    return sorted(models, key=lambda path: str(path).lower())


def package_versions() -> dict[str, str | None]:
    packages = {}
    for package in ["pysd", "pandas", "matplotlib", "numpy", "xarray"]:
        try:
            packages[package] = metadata.version(package)
        except metadata.PackageNotFoundError:
            packages[package] = None
    return packages


def build_effective_scenario(
    scenario: dict[str, Any],
    scenario_path: Path | None,
    cli_return_columns: str | None,
) -> dict[str, Any]:
    effective = {
        "name": scenario.get("name"),
        "description": scenario.get("description"),
        "source": str(scenario_path) if scenario_path else None,
        "params": scenario.get("params", {}),
        "initial_condition": scenario.get("initial_condition", "original"),
        "run": scenario.get("run", {}),
    }

    if cli_return_columns:
        effective["run"]["return_columns"] = split_csv(cli_return_columns)

    if not isinstance(effective["params"], dict):
        raise ValueError("scenario.params must be an object")
    if not isinstance(effective["run"], dict):
        raise ValueError("scenario.run must be an object")
    return effective


def normalize_initial_condition(value: Any) -> Any:
    if value in (None, "", "original"):
        return "original"
    if isinstance(value, str):
        return value
    if isinstance(value, dict):
        time = value.get("time", 0)
        stocks = value.get("stocks", {})
        if not isinstance(stocks, dict):
            raise ValueError("initial_condition.stocks must be an object")
        return (time, stocks)
    raise ValueError("initial_condition must be a string or object")


def prepare_run_kwargs(effective_scenario: dict[str, Any]) -> dict[str, Any]:
    run_options = effective_scenario["run"]
    allowed_run_keys = {
        "return_columns",
        "return_timestamps",
        "final_time",
        "time_step",
        "saveper",
    }
    unknown = sorted(set(run_options) - allowed_run_keys)
    if unknown:
        raise ValueError(f"Unsupported scenario.run keys: {', '.join(unknown)}")

    kwargs = {
        "params": effective_scenario["params"] or None,
        "initial_condition": normalize_initial_condition(
            effective_scenario["initial_condition"]
        ),
    }
    for key in allowed_run_keys:
        if key in run_options and run_options[key] is not None:
            kwargs[key] = run_options[key]
    return kwargs


def load_model(model_path: Path):
    import pysd

    suffix = model_path.suffix.lower()
    if suffix == ".xmile":
        return pysd.read_xmile(model_path)
    if suffix == ".mdl":
        return pysd.read_vensim(model_path)
    raise ValueError(f"Unsupported model extension: {model_path.suffix}")


def numeric_columns(dataframe) -> list[str]:
    return [
        column
        for column in dataframe.columns
        if column != "time"
        and getattr(dataframe[column], "dtype", None) is not None
        and dataframe[column].dtype.kind in "biufc"
    ]


def select_plot_columns(results, max_columns: int = 8) -> list[str]:
    columns = numeric_columns(results)
    varying = [
        column
        for column in columns
        if column not in CONSTANT_COLUMNS and results[column].dropna().nunique() > 1
    ]
    return (varying or columns)[:max_columns]


def write_plot(results, plots_dir: Path) -> Path | None:
    columns = select_plot_columns(results)
    if not columns:
        return None

    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    plots_dir.mkdir(parents=True, exist_ok=True)
    plot_path = plots_dir / "key_variables.png"

    axis = results[columns].plot(figsize=(11, 6), linewidth=1.8)
    axis.set_xlabel("Time")
    axis.set_ylabel("Value")
    axis.set_title("Key Variables")
    axis.grid(True, alpha=0.3)
    axis.legend(loc="best")
    plt.tight_layout()
    plt.savefig(plot_path, dpi=150)
    plt.close()
    return plot_path


def dataframe_summary(results) -> dict[str, Any]:
    columns = list(results.columns)
    final_values = {}
    if len(results.index) > 0:
        final_row = results.iloc[-1]
        for column in columns:
            value = final_row[column]
            if hasattr(value, "item"):
                value = value.item()
            final_values[str(column)] = value

    return {
        "rows": int(len(results.index)),
        "columns": [str(column) for column in columns],
        "time_start": float(results.index[0]) if len(results.index) else None,
        "time_end": float(results.index[-1]) if len(results.index) else None,
        "final_values": final_values,
    }


def make_timestamped_dir(base_dir: Path, stem: str, name: str | None = None) -> Path:
    timestamp = datetime.now().strftime("%Y-%m-%d_%H%M%S")
    slug = timestamp if not name else f"{timestamp}_{slugify(name)}"
    candidate = base_dir / stem / slug
    counter = 2
    while candidate.exists():
        candidate = base_dir / stem / f"{slug}_{counter}"
        counter += 1
    candidate.mkdir(parents=True, exist_ok=False)
    return candidate


def make_run_dir(
    output_dir: Path,
    model_path: Path,
    run_name: str | None,
    scenario: dict[str, Any],
) -> Path:
    return make_timestamped_dir(
        output_dir, slugify(model_path.stem), run_name or scenario.get("name")
    )


def print_success(summary: dict[str, Any]) -> None:
    model = summary["model"]
    output = summary["outputs"]
    result = summary["result"]
    print(f"\nSUCCESS: {model['name']}")
    print(f"  Format: {model['format']}")
    print(f"  Time: {result['time_start']} to {result['time_end']}")
    print(f"  Rows: {result['rows']}")
    print(f"  Columns: {len(result['columns'])}")
    print(f"  Results: {output['results_csv']}")
    if output.get("plot"):
        print(f"  Plot: {output['plot']}")


def print_failure(summary: dict[str, Any]) -> None:
    print(f"\nFAILED: {summary['model']['name']}")
    print(f"  Error: {summary['error']['message']}")
    print(f"  Summary: {summary['outputs']['summary_json']}")


def run_one_model(
    model_path: Path,
    output_dir: Path,
    scenario_path: Path | None,
    run_name: str | None,
    cli_return_columns: str | None,
    make_plots: bool,
) -> bool:
    model_path = model_path.resolve()
    scenario = load_json(scenario_path)
    effective_scenario = build_effective_scenario(
        scenario,
        scenario_path.resolve() if scenario_path else None,
        cli_return_columns,
    )
    run_dir = make_run_dir(output_dir, model_path, run_name, effective_scenario)
    snapshot_path = run_dir / f"model_snapshot{model_path.suffix.lower()}"
    scenario_output_path = run_dir / "scenario.json"
    summary_path = run_dir / "summary.json"
    results_path = run_dir / "results.csv"
    plots_dir = run_dir / "plots"

    shutil.copy2(model_path, snapshot_path)
    write_json(scenario_output_path, effective_scenario)

    started_at = datetime.now().isoformat(timespec="seconds")
    summary: dict[str, Any] = {
        "status": "running",
        "started_at": started_at,
        "model": {
            "name": model_path.stem,
            "source_path": str(model_path),
            "snapshot_path": str(snapshot_path),
            "format": model_path.suffix.lower().lstrip("."),
        },
        "scenario": {
            "path": str(scenario_path.resolve()) if scenario_path else None,
            "name": effective_scenario.get("name"),
        },
        "environment": {"python": sys.version, "packages": package_versions()},
        "outputs": {
            "run_dir": str(run_dir),
            "scenario_json": str(scenario_output_path),
            "summary_json": str(summary_path),
            "results_csv": str(results_path),
            "plot": None,
        },
    }

    try:
        run_kwargs = prepare_run_kwargs(effective_scenario)
        model = load_model(snapshot_path)
        results = model.run(**run_kwargs)
        results.to_csv(results_path, index_label="time")

        plot_path = write_plot(results, plots_dir) if make_plots else None

        summary["status"] = "success"
        summary["finished_at"] = datetime.now().isoformat(timespec="seconds")
        summary["run_kwargs"] = {
            key: value for key, value in run_kwargs.items() if key != "initial_condition"
        }
        summary["run_kwargs"]["initial_condition"] = effective_scenario[
            "initial_condition"
        ]
        summary["result"] = dataframe_summary(results)
        if plot_path:
            summary["outputs"]["plot"] = str(plot_path)
        write_json(summary_path, summary)
        print_success(summary)
        return True
    except Exception as error:
        summary["status"] = "failed"
        summary["finished_at"] = datetime.now().isoformat(timespec="seconds")
        summary["error"] = {
            "type": type(error).__name__,
            "message": str(error),
            "traceback": traceback.format_exc(),
        }
        write_json(summary_path, summary)
        print_failure(summary)
        return False


def command_run(args: argparse.Namespace) -> int:
    if args.all and args.model:
        print("Use either a model path or --all, not both.", file=sys.stderr)
        return 2
    if not args.all and not args.model:
        print("Provide a model path or use --all.", file=sys.stderr)
        return 2

    if args.all:
        models = discover_models(Path(args.models_dir))
    else:
        models = [Path(args.model)]
    if not models:
        print("No supported models found.", file=sys.stderr)
        return 1

    successes = 0
    for model_path in models:
        ok = run_one_model(
            model_path=model_path,
            output_dir=Path(args.output_dir),
            scenario_path=Path(args.scenario) if args.scenario else None,
            run_name=args.name,
            cli_return_columns=args.return_columns,
            make_plots=not args.no_plots,
        )
        successes += int(ok)

    failures = len(models) - successes
    print(f"\nCompleted {len(models)} run(s): {successes} succeeded, {failures} failed.")
    return 0 if failures == 0 else 1


def find_run_summaries(output_dir: Path) -> list[Path]:
    return sorted(output_dir.glob("*/*/summary.json"), key=lambda path: str(path))


def load_run_summary(run_dir: Path) -> dict[str, Any]:
    summary_path = run_dir / "summary.json"
    if not summary_path.exists():
        raise FileNotFoundError(f"Missing summary.json in {run_dir}")
    return load_json(summary_path)


def command_list_runs(args: argparse.Namespace) -> int:
    rows = []
    for summary_path in find_run_summaries(Path(args.output_dir)):
        try:
            summary = load_json(summary_path)
        except Exception:
            continue
        model = summary.get("model", {}).get("name", "")
        status = summary.get("status", "")
        if args.model and model != args.model:
            continue
        if args.status and status != args.status:
            continue
        result = summary.get("result") or {}
        rows.append(
            {
                "created": summary.get("started_at", ""),
                "model": model,
                "status": status,
                "scenario": summary.get("scenario", {}).get("name") or "",
                "rows": result.get("rows", ""),
                "time": format_range(result.get("time_start"), result.get("time_end")),
                "run_dir": str(summary_path.parent),
            }
        )
    rows.sort(key=lambda row: row["created"], reverse=True)
    if args.latest:
        rows = rows[: args.latest]
    print_table(rows, ["created", "model", "status", "scenario", "rows", "time", "run_dir"])
    return 0


def command_list_scenarios(args: argparse.Namespace) -> int:
    rows = []
    for path in sorted(Path(args.scenarios_dir).rglob("*.json")):
        try:
            scenario = load_json(path)
        except Exception as error:
            rows.append(
                {
                    "path": str(path),
                    "name": "",
                    "params": "",
                    "run": "",
                    "description": f"ERROR: {error}",
                }
            )
            continue
        params = scenario.get("params") or {}
        run = scenario.get("run") or {}
        rows.append(
            {
                "path": str(path),
                "name": scenario.get("name") or "",
                "params": ",".join(params.keys()) if isinstance(params, dict) else "",
                "run": ",".join(run.keys()) if isinstance(run, dict) else "",
                "description": scenario.get("description") or "",
            }
        )
    print_table(rows, ["path", "name", "params", "run", "description"])
    return 0


def command_clear_runs(args: argparse.Namespace) -> int:
    output_dir = Path(args.output_dir)
    if not args.confirm:
        print("Refusing to delete runs without --confirm.", file=sys.stderr)
        print(f"Target directory: {output_dir}", file=sys.stderr)
        return 2
    deleted = clear_child_directories(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    print(f"Deleted {deleted} run folder(s) from {output_dir}.")
    return 0


def command_clear_comparisons(args: argparse.Namespace) -> int:
    comparisons_dir = Path(args.comparisons_dir)
    if not args.confirm:
        print("Refusing to delete comparisons without --confirm.", file=sys.stderr)
        print(f"Target directory: {comparisons_dir}", file=sys.stderr)
        return 2
    deleted = clear_child_directories(comparisons_dir)
    comparisons_dir.mkdir(parents=True, exist_ok=True)
    print(f"Deleted {deleted} comparison folder(s) from {comparisons_dir}.")
    return 0


def clear_child_directories(base_dir: Path) -> int:
    if not base_dir.exists():
        return 0
    deleted = 0
    for child in sorted(base_dir.iterdir()):
        if child.is_dir():
            shutil.rmtree(child)
            deleted += 1
    return deleted


def format_range(start: Any, end: Any) -> str:
    if start is None or end is None:
        return ""
    return f"{start}..{end}"


def print_table(rows: list[dict[str, Any]], columns: list[str]) -> None:
    if not rows:
        print("No rows.")
        return
    widths = {
        column: min(
            max(len(column), *(len(str(row.get(column, ""))) for row in rows)), 60
        )
        for column in columns
    }
    print("  ".join(column.ljust(widths[column]) for column in columns))
    print("  ".join("-" * widths[column] for column in columns))
    for row in rows:
        values = []
        for column in columns:
            value = str(row.get(column, ""))
            if len(value) > widths[column]:
                value = value[: widths[column] - 1] + "…"
            values.append(value.ljust(widths[column]))
        print("  ".join(values))


def command_inspect(args: argparse.Namespace) -> int:
    model_path = Path(args.model)
    suffix = model_path.suffix.lower()
    if suffix == ".xmile":
        inspect_xmile(model_path)
    elif suffix == ".mdl":
        inspect_vensim(model_path)
    else:
        print(f"Unsupported model extension: {model_path.suffix}", file=sys.stderr)
        return 1
    return 0


def local_name(tag: str) -> str:
    return tag.rsplit("}", 1)[-1]


def child_text(element: ET.Element, name: str) -> str:
    for child in element:
        if local_name(child.tag) == name:
            return (child.text or "").strip()
    return ""


def inspect_xmile(model_path: Path) -> None:
    tree = ET.parse(model_path)
    root = tree.getroot()
    print(f"Model: {model_path}")
    print("Format: xmile")
    for element in root.iter():
        if local_name(element.tag) == "sim_specs":
            print(
                "Simulation:",
                f"start={child_text(element, 'start')}",
                f"stop={child_text(element, 'stop')}",
                f"dt={child_text(element, 'dt')}",
            )
            break
    variables = []
    for element in root.iter():
        kind = local_name(element.tag)
        if kind in {"stock", "flow", "aux"}:
            equation = child_text(element, "eqn")
            if not equation:
                continue
            variables.append(
                {
                    "kind": kind,
                    "name": element.attrib.get("name", ""),
                    "eqn": equation,
                    "units": child_text(element, "units"),
                }
            )
    print_model_variables(variables)


def inspect_vensim(model_path: Path) -> None:
    text = model_path.read_text(encoding="utf-8", errors="replace")
    print(f"Model: {model_path}")
    print("Format: mdl")
    controls = {}
    for name in ["INITIAL TIME", "FINAL TIME", "TIME STEP", "SAVEPER"]:
        match = re.search(
            rf"^\s*{re.escape(name)}\s*=\s*([^~|]+)", text, re.MULTILINE
        )
        if match:
            controls[name] = " ".join(match.group(1).split())
    if controls:
        print("Simulation:", ", ".join(f"{key}={value}" for key, value in controls.items()))

    variables = []
    for block in text.split("|"):
        lines = [line.rstrip() for line in block.strip().splitlines() if line.strip()]
        if not lines or "=" not in lines[0]:
            continue
        name, eqn_start = lines[0].split("=", 1)
        if name.strip() in {"INITIAL TIME", "FINAL TIME", "TIME STEP", "SAVEPER"}:
            continue
        equation_lines = [eqn_start.strip()]
        for line in lines[1:]:
            if line.strip().startswith("~"):
                break
            equation_lines.append(line.strip())
        equation = " ".join(part for part in equation_lines if part)
        kind = "stock" if "INTEG" in equation.upper() else "aux"
        variables.append({"kind": kind, "name": name.strip(), "eqn": equation, "units": ""})
    print_model_variables(variables)


def print_model_variables(variables: list[dict[str, str]]) -> None:
    for kind in ["stock", "flow", "aux"]:
        rows = [variable for variable in variables if variable["kind"] == kind]
        print(f"\n{kind.title()}s ({len(rows)}):")
        for variable in rows:
            units = f" [{variable['units']}]" if variable.get("units") else ""
            print(f"  - {variable['name']}{units}: {variable['eqn']}")


def command_compare(args: argparse.Namespace) -> int:
    run_dirs = [Path(run) for run in args.runs]
    if len(run_dirs) < 2:
        print("Compare requires at least two run folders.", file=sys.stderr)
        return 2

    try:
        runs = [load_comparable_run(run_dir) for run_dir in run_dirs]
    except Exception as error:
        print(f"Cannot compare runs: {error}", file=sys.stderr)
        return 1
    model_names = {run["summary"].get("model", {}).get("name", "") for run in runs}
    model_slug = slugify(next(iter(model_names)) if len(model_names) == 1 else "mixed_models")
    comparison_dir = make_timestamped_dir(Path(args.output_dir), model_slug, args.name)

    columns = split_csv(args.columns) or choose_common_columns(runs)
    if not columns:
        print("No common numeric columns to compare.", file=sys.stderr)
        return 1
    missing = {
        run["label"]: sorted(set(columns) - set(run["dataframe"].columns))
        for run in runs
        if set(columns) - set(run["dataframe"].columns)
    }
    if missing:
        print(f"Requested columns missing from runs: {missing}", file=sys.stderr)
        return 1

    metrics_rows = build_comparison_metrics(runs, columns)
    comparison = {
        "status": "success",
        "created_at": datetime.now().isoformat(timespec="seconds"),
        "columns": columns,
        "runs": [comparison_run_metadata(run) for run in runs],
        "scenario_differences": scenario_differences(runs),
        "outputs": {
            "comparison_dir": str(comparison_dir),
            "comparison_csv": str(comparison_dir / "comparison.csv"),
            "comparison_json": str(comparison_dir / "comparison.json"),
            "comparison_md": str(comparison_dir / "comparison.md"),
            "plot": str(comparison_dir / "plots" / "comparison_key_variables.png"),
        },
    }

    write_metrics_csv(comparison_dir / "comparison.csv", metrics_rows)
    write_json(comparison_dir / "comparison.json", comparison | {"metrics": metrics_rows})
    write_comparison_markdown(comparison_dir / "comparison.md", comparison, metrics_rows)
    write_comparison_plot(runs, columns, comparison_dir / "plots" / "comparison_key_variables.png")

    print(f"Comparison: {comparison_dir}")
    print(f"  CSV: {comparison_dir / 'comparison.csv'}")
    print(f"  Report: {comparison_dir / 'comparison.md'}")
    print(f"  Plot: {comparison_dir / 'plots' / 'comparison_key_variables.png'}")
    return 0


def load_comparable_run(run_dir: Path) -> dict[str, Any]:
    import pandas as pd

    summary = load_run_summary(run_dir)
    if summary.get("status") != "success":
        raise ValueError(f"Run is not successful: {run_dir}")
    results_path = Path(summary.get("outputs", {}).get("results_csv", run_dir / "results.csv"))
    if not results_path.exists():
        results_path = run_dir / "results.csv"
    dataframe = pd.read_csv(results_path)
    label = run_dir.name
    scenario_name = summary.get("scenario", {}).get("name")
    if scenario_name:
        label = f"{label} ({scenario_name})"
    return {"run_dir": run_dir, "summary": summary, "dataframe": dataframe, "label": label}


def choose_common_columns(runs: list[dict[str, Any]], max_columns: int = 8) -> list[str]:
    common = set(numeric_columns(runs[0]["dataframe"]))
    for run in runs[1:]:
        common &= set(numeric_columns(run["dataframe"]))
    ordered = [column for column in runs[0]["dataframe"].columns if column in common]
    varying = []
    for column in ordered:
        if column in CONSTANT_COLUMNS:
            continue
        if any(run["dataframe"][column].dropna().nunique() > 1 for run in runs):
            varying.append(column)
    return (varying or ordered)[:max_columns]


def build_comparison_metrics(
    runs: list[dict[str, Any]], columns: list[str]
) -> list[dict[str, Any]]:
    rows = []
    for run in runs:
        dataframe = run["dataframe"]
        for column in columns:
            series = dataframe[column]
            max_index = series.idxmax()
            min_index = series.idxmin()
            first_value = series.iloc[0]
            final_value = series.iloc[-1]
            rows.append(
                {
                    "run": run["run_dir"].name,
                    "label": run["label"],
                    "column": column,
                    "first_value": float(first_value),
                    "final_value": float(final_value),
                    "net_change": float(final_value - first_value),
                    "min_value": float(series.iloc[min_index]),
                    "min_time": float(dataframe.iloc[min_index]["time"]),
                    "max_value": float(series.iloc[max_index]),
                    "max_time": float(dataframe.iloc[max_index]["time"]),
                }
            )
    return rows


def comparison_run_metadata(run: dict[str, Any]) -> dict[str, Any]:
    summary = run["summary"]
    return {
        "label": run["label"],
        "run_dir": str(run["run_dir"]),
        "model": summary.get("model", {}).get("name"),
        "status": summary.get("status"),
        "scenario": summary.get("scenario"),
        "results_csv": summary.get("outputs", {}).get("results_csv"),
        "summary_json": summary.get("outputs", {}).get("summary_json"),
    }


def scenario_differences(runs: list[dict[str, Any]]) -> dict[str, Any]:
    scenarios = {}
    for run in runs:
        scenario_path = run["run_dir"] / "scenario.json"
        scenarios[run["run_dir"].name] = load_json(scenario_path) if scenario_path.exists() else {}
    return scenarios


def write_metrics_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if not rows:
        path.write_text("", encoding="utf-8")
        return
    with path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)


def write_comparison_markdown(
    path: Path, comparison: dict[str, Any], rows: list[dict[str, Any]]
) -> None:
    lines = [
        "# Run Comparison",
        "",
        f"Created: `{comparison['created_at']}`",
        "",
        "## Runs",
        "",
    ]
    for run in comparison["runs"]:
        lines.append(f"- `{run['run_dir']}` — model `{run['model']}`")
    lines.extend(["", "## Metrics", ""])
    for row in rows:
        lines.append(
            "- "
            f"`{row['run']}` `{row['column']}`: "
            f"final={row['final_value']:.6g}, "
            f"max={row['max_value']:.6g} at t={row['max_time']:.6g}, "
            f"min={row['min_value']:.6g} at t={row['min_time']:.6g}"
        )
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def write_comparison_plot(
    runs: list[dict[str, Any]], columns: list[str], plot_path: Path
) -> None:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    plot_path.parent.mkdir(parents=True, exist_ok=True)
    figure, axes = plt.subplots(len(columns), 1, figsize=(12, max(4, 3 * len(columns))))
    if len(columns) == 1:
        axes = [axes]
    for axis, column in zip(axes, columns):
        for run in runs:
            dataframe = run["dataframe"]
            axis.plot(dataframe["time"], dataframe[column], label=run["label"], linewidth=1.8)
        axis.set_title(column)
        axis.set_xlabel("Time")
        axis.set_ylabel("Value")
        axis.grid(True, alpha=0.3)
        axis.legend(loc="best")
    figure.tight_layout()
    figure.savefig(plot_path, dpi=150)
    plt.close(figure)


def main() -> int:
    args = parse_args()
    command = args.command or "run"
    if command == "run":
        return command_run(args)
    if command == "compare":
        return command_compare(args)
    if command == "list-runs":
        return command_list_runs(args)
    if command == "list-scenarios":
        return command_list_scenarios(args)
    if command == "clear-runs":
        return command_clear_runs(args)
    if command == "clear-comparisons":
        return command_clear_comparisons(args)
    if command == "inspect":
        return command_inspect(args)
    print("Provide a command. Use --help for options.", file=sys.stderr)
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
