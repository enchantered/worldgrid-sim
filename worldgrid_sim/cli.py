"""Command-line interface for worldgrid-sim."""

from __future__ import annotations

import argparse
import json

from worldgrid_sim.engine import (
    WorldConfig,
    find_shortest_path,
    generate_world,
    render_ascii,
    simulate_ticks,
)


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="worldgrid-sim", description="Procedural worldgrid simulator.")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("demo", help="Run a built-in 24x12 worldbuilding and frame-budget demo.")

    run_p = sub.add_parser("run", help="Run a custom worldgrid simulation.")
    run_p.add_argument("--width", type=int, default=24)
    run_p.add_argument("--height", type=int, default=12)
    run_p.add_argument("--seed", type=int, default=42)
    run_p.add_argument("--agents", type=int, default=4)
    run_p.add_argument("--ticks", type=int, default=20)
    run_p.add_argument("--json", action="store_true", dest="as_json")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = _build_parser().parse_args(argv)
    if args.command == "demo":
        cfg = WorldConfig()
        as_json = False
    else:
        cfg = WorldConfig(
            width=args.width,
            height=args.height,
            seed=args.seed,
            agent_count=args.agents,
            ticks=args.ticks,
        )
        as_json = args.as_json

    grid = generate_world(cfg)
    path = find_shortest_path(grid, grid.spawn, grid.goal)
    report = simulate_ticks(grid, cfg)

    if as_json:
        print(json.dumps(report.to_dict(), indent=2))
    else:
        print(render_ascii(grid, path))
        print(json.dumps(report.to_dict(), indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
