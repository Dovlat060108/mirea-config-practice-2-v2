"""Export a dependency graph as DOT, SVG and an optional ASCII tree."""

import json
import os
from pathlib import Path
from shutil import which
import subprocess
from tempfile import NamedTemporaryFile

RENDER_TIMEOUT = 30
NODE_RENDERER = Path(__file__).with_name("render_graph.cjs")


def graph_to_dot(graph):
    """Write DOT with explicit nodes and dashed edges that close cycles."""
    lines = [
        "digraph dependencies {",
        "  rankdir=LR;",
        '  node [shape=box, style="rounded,filled", fillcolor="#ecf3fc"];',
    ]
    cycles = set(graph.cycles)
    for node, targets in graph.edges.items():
        source = json.dumps(node, ensure_ascii=False)
        lines.append(f"  {source};")
        for target in targets:
            dest = json.dumps(target, ensure_ascii=False)
            style = ' [style=dashed, color="#ad302d"]'
            suffix = style if (node, target) in cycles else ""
            lines.append(f"  {source} -> {dest}{suffix};")
    return "\n".join([*lines, "}", ""])


def tree_lines(node, edges, prefix, expanded, active):
    """Draw ASCII branches and stop at repeated nodes or cycles."""
    expanded.add(node)
    active.add(node)
    targets = edges[node]
    for index, target in enumerate(targets, start=1):
        tail = index == len(targets)
        branch = "`-- " if tail else "|-- "
        line = prefix + branch + target
        if target in active:
            yield line + " [cycle]"
        elif target in expanded:
            yield line + " [shared]"
        else:
            yield line
            indent = "    " if tail else "|   "
            yield from tree_lines(target, edges, prefix + indent,
                                  expanded, active)
    active.remove(node)


def graph_to_ascii(graph):
    """Format the reachable graph with ASCII-only branch characters."""
    if not graph.edges:
        return "(пакет исключён фильтром)"
    root = next(iter(graph.edges))
    rows = tree_lines(root, graph.edges, "", set(), set())
    return "\n".join([root, *rows])


def renderer_command():
    """Prefer native Graphviz, then the Node.js Graphviz build."""
    dot = which("dot")
    if dot:
        return [dot, "-Tsvg"]
    node = os.environ.get("GRAPHVIZ_NODE") or which("node")
    if node:
        return [node, str(NODE_RENDERER)]
    raise ValueError("Установите Graphviz (dot) или Node.js с @viz-js/viz")


def render_svg(dot_source):
    """Convert DOT to SVG, with a bounded subprocess and clean errors."""
    try:
        result = subprocess.run(
            renderer_command(), input=dot_source, encoding="utf-8",
            capture_output=True, timeout=RENDER_TIMEOUT, check=True,
        )
    except subprocess.TimeoutExpired as error:
        raise ValueError("Graphviz не успел построить граф") from error
    except subprocess.CalledProcessError as error:
        message = error.stderr.strip()
        raise ValueError(f"Ошибка Graphviz: {message}") from error
    except OSError as error:
        raise ValueError(f"Не удалось запустить Graphviz: {error}") from error
    return result.stdout


def write_output(path, content):
    """Replace an output file after successfully writing its contents."""
    staged = None
    try:
        with NamedTemporaryFile(
            mode="w", encoding="utf-8", dir=path.parent, delete=False,
        ) as stream:
            staged = Path(stream.name)
            stream.write(content)
        staged.replace(path)
    finally:
        if staged is not None:
            staged.unlink(missing_ok=True)


def save_graph(graph, filename):
    """Write the SVG and its matching DOT source beside it."""
    svg_path = Path(filename)
    dot_path = svg_path.with_suffix(".dot")
    source = graph_to_dot(graph)
    svg = render_svg(source)
    try:
        write_output(dot_path, source)
        write_output(svg_path, svg)
    except OSError as error:
        raise ValueError(f"Не удалось сохранить граф: {error}") from error
    return dot_path, svg_path
