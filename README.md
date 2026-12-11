# worldgrid-sim

A lightweight, zero-dependency Python 3.11+ procedural worldbuilding tilemap generator, weighted terrain pathfinder, and deterministic frame-budget occupancy simulator.

Inspired by level blockout, world-partition occupancy grids, and tick-budget diagnostics in game engines.

## Features

- **Deterministic Procedural Worldbuilding**: Generates seeded 2D biome grids (`PLAINS`, `FOREST`, `RIDGE`, `WATER`, `WALL`) with cellular smoothing and guaranteed spawn-to-goal reachability.
- **Weighted Terrain Pathfinding**: Pure-stdlib `heapq` A* solver respecting per-biome traversal costs.
- **Tick & Frame-Budget Diagnostics**: Simulates multi-agent movement across walkable tiles, tracks spatial occupancy coverage, and measures tick execution against a configurable frame budget (default `16.67 ms` for 60 FPS).
- **Zero Dependencies**: 100% Python 3.11+ standard library.

## Quickstart

Run the 1-command interactive demo:

```bash
python3 -m worldgrid_sim.cli demo
```

Run a custom simulation with JSON output:

```bash
python3 -m worldgrid_sim.cli run --width 32 --height 16 --seed 7 --agents 6 --ticks 30 --json
```

## Run Tests

```bash
python3 -m unittest discover -s tests -v
```
