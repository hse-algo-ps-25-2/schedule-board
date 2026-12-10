"""Тесты валидатора метода критического пути команды cherepaha"""

import networkx as nx
import pytest

from .validator import CriticalPathGraphValidator


def test_empty_graph():
    graph = nx.DiGraph()
    validator = CriticalPathGraphValidator()
    assert validator.component_count(graph) == 0
    assert validator.cycle(graph) == []
    assert validator.critical_path(graph) == ([], 0)


def test_longest_duration_across_components():
    """Путь D - E дольше цепочки A - B - C - E, пока работа F не станет длиннее обоих."""
    graph = nx.DiGraph([("A", "B"), ("B", "C"), ("C", "E"), ("D", "E")])
    graph.add_node("F")
    nx.set_node_attributes(graph, dict(A=1, B=1, C=1, D=7, E=2, F=8), "duration")
    validator = CriticalPathGraphValidator()
    assert validator.component_count(graph) == 2
    assert validator.cycle(graph) == []
    assert validator.critical_path(graph) == (["D", "E"], 9)

    graph.nodes["F"]["duration"] = 10
    assert validator.critical_path(graph) == (["F"], 10)


def test_equal_critical_paths():
    graph = nx.DiGraph([("A", "B"), ("A", "C"), ("B", "D"), ("C", "D")])
    nx.set_node_attributes(graph, 2, "duration")
    path, duration = CriticalPathGraphValidator().critical_path(graph)
    assert path in (["A", "B", "D"], ["A", "C", "D"])
    assert duration == 6


@pytest.mark.parametrize("vertices", [("X",), ("X", "Y", "Z")])
def test_cycle_in_separate_component(vertices):
    graph = nx.DiGraph([("A", "B")])
    nx.add_cycle(graph, vertices)
    nx.set_node_attributes(graph, 1, "duration")

    validator = CriticalPathGraphValidator()
    assert validator.component_count(graph) == 2
    cycle = validator.cycle(graph)
    assert len(cycle) == len(vertices) + 1
    assert cycle[0] == cycle[-1]
    assert set(cycle) == set(vertices)
    assert all(graph.has_edge(a, b) for a, b in zip(cycle, cycle[1:], strict=False))
    assert validator.critical_path(graph) == ([], 0)


def test_cycle_in_main_component():
    graph = nx.DiGraph([("A", "B"), ("B", "C"), ("C", "B"), ("C", "D")])
    nx.set_node_attributes(graph, 1, "duration")
    validator = CriticalPathGraphValidator()
    assert validator.component_count(graph) == 1
    assert validator.cycle(graph) in (["B", "C", "B"], ["C", "B", "C"])
    assert validator.critical_path(graph) == ([], 0)


def test_multiple_cycles():
    graph = nx.DiGraph([("A", "B"), ("B", "A"), ("B", "C"), ("C", "B")])
    nx.set_node_attributes(graph, 1, "duration")
    validator = CriticalPathGraphValidator()
    cycle = validator.cycle(graph)
    assert len(cycle) == 3
    assert cycle[0] == cycle[-1]
    assert graph.has_edge(cycle[0], cycle[1])
    assert graph.has_edge(cycle[1], cycle[2])
    assert validator.critical_path(graph) == ([], 0)


def test_diamond_with_unequal_branches():
    graph = nx.DiGraph([("A", "B"), ("A", "C"), ("B", "D"), ("C", "D")])
    nx.set_node_attributes(graph, dict(A=2, B=3, C=7, D=1), "duration")
    validator = CriticalPathGraphValidator()
    assert validator.cycle(graph) == []
    assert validator.critical_path(graph) == (["A", "C", "D"], 10)
