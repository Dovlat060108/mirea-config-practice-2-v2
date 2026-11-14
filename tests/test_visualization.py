"""Check graph exports and the output configuration."""

from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from graph import Graph
from main import main
from visualization import graph_to_ascii, graph_to_dot, save_graph

EXAMPLES = Path(__file__).resolve().parents[1] / "examples"


class VisualizationTests(unittest.TestCase):
    """Check cycles, shared nodes and file handling."""

    def test_ascii_tree_marks_cycles_and_shared_nodes(self):
        """Expand a node once even if the graph has multiple paths to it."""
        graph = Graph(
            {"A": ["B", "C"], "B": ["D"], "C": ["D"], "D": ["A"]},
            [("D", "A")],
        )
        self.assertEqual(graph_to_ascii(graph).splitlines(), [
            "A", "|-- B", "|   `-- D", "|       `-- A [cycle]",
            "`-- C", "    `-- D [shared]",
        ])

    def test_dot_retains_leaf_and_cycle(self):
        """Represent a leaf and a back edge in valid quoted DOT."""
        graph = Graph({"g:a:1": ["B"], "B": ["B"], "X": []}, [("B", "B")])
        source = graph_to_dot(graph)
        self.assertIn('"g:a:1" -> "B";', source)
        self.assertIn('"B" -> "B" [style=dashed,', source)
        self.assertIn('"X";', source)

    def test_cli_obeys_xml_output_and_ascii_toggle(self):
        """Save both configured paths and honour the tree toggle each time."""
        with TemporaryDirectory() as folder:
            path = Path(folder)
            graph = EXAMPLES / "graph-cycles.json"
            template = (EXAMPLES / "viz-local.xml").read_text()
            template = template.replace("graph-cycles.json", str(graph))
            config = path / "config.xml"
            for enabled in ("true", "false"):
                with self.subTest(enabled=enabled):
                    config.write_text(template.replace(
                        "<ascii_tree>true", f"<ascii_tree>{enabled}",
                    ))
                    stream = StringIO()
                    with patch("visualization.render_svg",
                               return_value="<svg/>"):
                        with redirect_stdout(stream):
                            code = main([str(config), "--visualize"])
                    self.assertEqual(code, 0)
                    self.assertIn('"A" -> "B";',
                                  (path / "viz-local.dot").read_text())
                    self.assertEqual((path / "viz-local.svg").read_text(),
                                     "<svg/>")
                    self.assertEqual("[cycle]" in stream.getvalue(),
                                     enabled == "true")

    def test_failed_render_preserves_existing_output(self):
        """An unavailable renderer leaves the previous graph intact."""
        with TemporaryDirectory() as folder:
            path = Path(folder) / "graph.svg"
            path.write_text("old SVG")
            with patch("visualization.render_svg", side_effect=ValueError):
                with self.assertRaises(ValueError):
                    save_graph(Graph({"A": []}), path)
            self.assertEqual(path.read_text(), "old SVG")
            self.assertFalse(path.with_suffix(".dot").exists())
