"""Core procedural tilemap generation, pathfinding, and tick simulation."""

from __future__ import annotations

from dataclasses import asdict, dataclass
import heapq
import math
import random
import time

TILE_COSTS: dict[str, float] = {
    ".": 1.0,  # plains
    "T": 1.6,  # forest
    "^": 2.5,  # ridge
    "S": 1.0,  # spawn
    "G": 1.0,  # goal
    "~": math.inf,  # water (blocked)
    "#": math.inf,  # wall (blocked)
}


@dataclass(frozen=True)
class WorldConfig:
    """Parameters controlling procedural world generation and simulation."""

    width: int = 24
    height: int = 12
    seed: int = 42
    obstacle_density: float = 0.20
    agent_count: int = 4
    ticks: int = 20
    tick_budget_ms: float = 16.67


@dataclass
class WorldGrid:
    """2D tilemap with spawn/goal coordinates and traversal helpers."""

    width: int
    height: int
    tiles: list[list[str]]
    spawn: tuple[int, int]
    goal: tuple[int, int]

    def in_bounds(self, x: int, y: int) -> bool:
        return 0 <= x < self.width and 0 <= y < self.height

    def is_walkable(self, x: int, y: int) -> bool:
        return self.in_bounds(x, y) and math.isfinite(TILE_COSTS[self.tiles[y][x]])

    def neighbors(self, x: int, y: int) -> list[tuple[int, int]]:
        candidates = ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1))
        return [(nx, ny) for nx, ny in candidates if self.is_walkable(nx, ny)]

    def walkable_ratio(self) -> float:
        walkable = sum(
            1 for y in range(self.height) for x in range(self.width) if self.is_walkable(x, y)
        )
        return round(walkable / max(1, self.width * self.height), 4)


@dataclass(frozen=True)
class SimulationReport:
    """Summary metrics from a deterministic world-tick simulation."""

    width: int
    height: int
    seed: int
    walkable_ratio: float
    reachable: bool
    path_length: int
    path_cost: float
    agents: int
    ticks_completed: int
    unique_tiles_visited: int
    avg_tick_ms: float
    tick_budget_ms: float
    within_budget: bool

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


def _carve_corridor(tiles: list[list[str]], start: tuple[int, int], goal: tuple[int, int]) -> None:
    x, y = start
    gx, gy = goal
    while x != gx:
        if not math.isfinite(TILE_COSTS[tiles[y][x]]):
            tiles[y][x] = "."
        x += 1 if gx > x else -1
    while y != gy:
        if not math.isfinite(TILE_COSTS[tiles[y][x]]):
            tiles[y][x] = "."
        y += 1 if gy > y else -1


def generate_world(config: WorldConfig) -> WorldGrid:
    """Generate a deterministic 2D biome grid with guaranteed spawn-goal reachability."""
    if config.width < 4 or config.height < 4:
        raise ValueError("width and height must be at least 4")
    rng = random.Random(config.seed)
    tiles: list[list[str]] = []
    for y in range(config.height):
        row: list[str] = []
        for x in range(config.width):
            if x in (0, config.width - 1) or y in (0, config.height - 1):
                row.append("#")
            elif rng.random() < config.obstacle_density:
                row.append("~" if rng.random() < 0.55 else "#")
            else:
                roll = rng.random()
                row.append("T" if roll < 0.25 else ("^" if roll < 0.38 else "."))
        tiles.append(row)

    spawn = (1, 1)
    goal = (config.width - 2, config.height - 2)
    tiles[spawn[1]][spawn[0]] = "S"
    tiles[goal[1]][goal[0]] = "G"
    grid = WorldGrid(config.width, config.height, tiles, spawn, goal)
    if not find_shortest_path(grid, spawn, goal):
        _carve_corridor(tiles, spawn, goal)
        tiles[spawn[1]][spawn[0]] = "S"
        tiles[goal[1]][goal[0]] = "G"
    return grid


def find_shortest_path(
    grid: WorldGrid, start: tuple[int, int], goal: tuple[int, int]
) -> list[tuple[int, int]]:
    """Compute a minimum-cost path using A* with Manhattan heuristic."""
    if not (grid.is_walkable(*start) and grid.is_walkable(*goal)):
        return []
    frontier: list[tuple[float, tuple[int, int]]] = [(0.0, start)]
    came_from: dict[tuple[int, int], tuple[int, int] | None] = {start: None}
    cost_so_far: dict[tuple[int, int], float] = {start: 0.0}

    while frontier:
        _, current = heapq.heappop(frontier)
        if current == goal:
            break
        for nxt in grid.neighbors(*current):
            step_cost = TILE_COSTS[grid.tiles[nxt[1]][nxt[0]]]
            new_cost = cost_so_far[current] + step_cost
            if nxt not in cost_so_far or new_cost < cost_so_far[nxt]:
                cost_so_far[nxt] = new_cost
                heuristic = abs(goal[0] - nxt[0]) + abs(goal[1] - nxt[1])
                heapq.heappush(frontier, (new_cost + heuristic, nxt))
                came_from[nxt] = current

    if goal not in came_from:
        return []
    path: list[tuple[int, int]] = []
    node: tuple[int, int] | None = goal
    while node is not None:
        path.append(node)
        node = came_from[node]
    path.reverse()
    return path


def simulate_ticks(grid: WorldGrid, config: WorldConfig) -> SimulationReport:
    """Run a deterministic multi-agent occupancy and tick-budget simulation."""
    rng = random.Random(config.seed + 101)
    path = find_shortest_path(grid, grid.spawn, grid.goal)
    path_cost = round(sum(TILE_COSTS[grid.tiles[y][x]] for x, y in path[1:]), 2) if path else 0.0
    walkable_cells = [
        (x, y) for y in range(grid.height) for x in range(grid.width) if grid.is_walkable(x, y)
    ]
    agents = [rng.choice(walkable_cells) for _ in range(max(1, config.agent_count))]
    visited: set[tuple[int, int]] = set(agents)
    tick_durations: list[float] = []

    for _ in range(max(1, config.ticks)):
        t0 = time.perf_counter()
        occupied = set(agents)
        next_agents: list[tuple[int, int]] = []
        for pos in agents:
            options = [n for n in grid.neighbors(*pos) if n not in occupied]
            chosen = rng.choice(options) if options else pos
            occupied.discard(pos)
            occupied.add(chosen)
            visited.add(chosen)
            next_agents.append(chosen)
        agents = next_agents
        tick_durations.append((time.perf_counter() - t0) * 1000.0)

    avg_ms = round(sum(tick_durations) / len(tick_durations), 4)
    return SimulationReport(
        width=grid.width,
        height=grid.height,
        seed=config.seed,
        walkable_ratio=grid.walkable_ratio(),
        reachable=bool(path),
        path_length=len(path),
        path_cost=path_cost,
        agents=len(agents),
        ticks_completed=len(tick_durations),
        unique_tiles_visited=len(visited),
        avg_tick_ms=avg_ms,
        tick_budget_ms=config.tick_budget_ms,
        within_budget=avg_ms <= config.tick_budget_ms,
    )


def render_ascii(grid: WorldGrid, path: list[tuple[int, int]] | None = None) -> str:
    """Render the tilemap as ASCII, overlaying optional path markers."""
    path_set = set(path or ())
    lines: list[str] = []
    for y in range(grid.height):
        chars: list[str] = []
        for x in range(grid.width):
            ch = grid.tiles[y][x]
            if (x, y) in path_set and ch not in ("S", "G"):
                chars.append("*")
            else:
                chars.append(ch)
        lines.append("".join(chars))
    return "\n".join(lines)
