"""Unit tests for worldgrid_sim."""

from contextlib import redirect_stdout
import io
import json
import unittest

from worldgrid_sim.cli import main
from worldgrid_sim.engine import (
    WorldConfig,
    WorldGrid,
    find_shortest_path,
    generate_world,
    simulate_ticks,
)


class WorldGridTests(unittest.TestCase):
    def test_deterministic_generation(self) -> None:
        cfg = WorldConfig(width=16, height=10, seed=99)
        g1 = generate_world(cfg)
        g2 = generate_world(cfg)
        g3 = generate_world(WorldConfig(width=16, height=10, seed=100))
        self.assertEqual(g1.tiles, g2.tiles)
        self.assertNotEqual(g1.tiles, g3.tiles)

    def test_pathfinding_finds_valid_walkable_path(self) -> None:
        grid = generate_world(WorldConfig(width=18, height=10, seed=7))
        path = find_shortest_path(grid, grid.spawn, grid.goal)
        self.assertTrue(path)
        self.assertEqual(path[0], grid.spawn)
        self.assertEqual(path[-1], grid.goal)
        for idx, (x, y) in enumerate(path):
            self.assertTrue(grid.is_walkable(x, y))
            if idx > 0:
                px, py = path[idx - 1]
                self.assertEqual(abs(x - px) + abs(y - py), 1)

    def test_pathfinding_blocked_returns_empty(self) -> None:
        tiles = [
            ["#", "#", "#", "#", "#"],
            ["#", "S", "#", "G", "#"],
            ["#", "#", "#", "#", "#"],
        ]
        grid = WorldGrid(width=5, height=3, tiles=tiles, spawn=(1, 1), goal=(3, 1))
        self.assertEqual(find_shortest_path(grid, grid.spawn, grid.goal), [])

    def test_simulate_ticks_report_fields(self) -> None:
        cfg = WorldConfig(width=16, height=10, seed=12, agent_count=3, ticks=10)
        grid = generate_world(cfg)
        report = simulate_ticks(grid, cfg)
        payload = report.to_dict()
        self.assertTrue(payload["reachable"])
        self.assertEqual(payload["ticks_completed"], 10)
        self.assertGreater(payload["walkable_ratio"], 0.0)
        self.assertIsInstance(payload["within_budget"], bool)
        json.dumps(payload)

    def test_cli_demo_exits_zero(self) -> None:
        buf = io.StringIO()
        with redirect_stdout(buf):
            code = main(["demo"])
        self.assertEqual(code, 0)
        output = buf.getvalue()
        self.assertIn("S", output)
        self.assertIn("G", output)
        self.assertIn("ticks_completed", output)


if __name__ == "__main__":
    unittest.main()
