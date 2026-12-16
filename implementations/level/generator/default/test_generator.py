import networkx as nx
import pytest

from schedule_board.controller.requests.parameters.level_generation_parameters import (
    LevelGenerationParameters,
)
from schedule_board.domain.graph import GeneratedGraph

from .generator import GraphGenerator


def _assert_valid_graph_metadata(
    result: GeneratedGraph,
    vertex_count: int,
    component_count: int,
) -> None:
    assert isinstance(result, GeneratedGraph)
    assert isinstance(result.graph, nx.DiGraph)
    assert isinstance(result.image, bytes)
    assert result.image.startswith(b"\x89PNG\r\n\x1a\n")
    assert result.graph.number_of_nodes() == vertex_count
    assert nx.number_weakly_connected_components(result.graph) == component_count
    assert all(
        isinstance(node, str) and node.isalpha() and node.isascii()
        for node in result.graph.nodes
    )
    assert all(
        result.graph.nodes[node].get("duration") == 1 for node in result.graph.nodes
    )


@pytest.mark.parametrize(
    ("vertex_count", "component_count"),
    [
        (1, 1),
        (6, 1),
        (6, 3),
        (10, 10),
        (50, 5),
    ],
)
def test_generate_valid_in_tree_forest(
    vertex_count: int,
    component_count: int,
) -> None:
    """Корректный граф: ациклический лес, ориентированный к корню."""
    generator = GraphGenerator()
    parameters = LevelGenerationParameters(
        vertex_count=vertex_count,
        component_count=component_count,
        has_cycle=False,
        has_structure_violation=False,
    )

    result = generator.generate(parameters)
    graph = result.graph

    _assert_valid_graph_metadata(result, vertex_count, component_count)
    assert nx.is_directed_acyclic_graph(graph)
    assert all(out_deg <= 1 for _, out_deg in graph.out_degree())


@pytest.mark.parametrize(
    ("vertex_count", "component_count", "has_structure_violation"),
    [
        (1, 1, False),
        (2, 1, False),
        (6, 2, False),
        (5, 1, True),
    ],
)
def test_generate_graph_with_cycle(
    vertex_count: int,
    component_count: int,
    has_structure_violation: bool,
) -> None:
    """Граф с циклом при заданном числе вершин и компонентов."""
    generator = GraphGenerator()
    parameters = LevelGenerationParameters(
        vertex_count=vertex_count,
        component_count=component_count,
        has_cycle=True,
        has_structure_violation=has_structure_violation,
    )

    result = generator.generate(parameters)
    graph = result.graph

    _assert_valid_graph_metadata(result, vertex_count, component_count)
    assert not nx.is_directed_acyclic_graph(graph)


@pytest.mark.parametrize(
    ("vertex_count", "component_count"),
    [
        (3, 1),
        (6, 1),
        (8, 4),
    ],
)
def test_generate_acyclic_graph_with_structure_violation(
    vertex_count: int,
    component_count: int,
) -> None:
    """Граф без цикла с нарушением структуры (вершина с полустепенью исхода > 1)."""
    generator = GraphGenerator()
    parameters = LevelGenerationParameters(
        vertex_count=vertex_count,
        component_count=component_count,
        has_cycle=False,
        has_structure_violation=True,
    )

    result = generator.generate(parameters)
    graph = result.graph

    _assert_valid_graph_metadata(result, vertex_count, component_count)
    assert nx.is_directed_acyclic_graph(graph)
    assert any(out_deg > 1 for _, out_deg in graph.out_degree())


@pytest.mark.parametrize(
    ("vertex_count", "component_count", "has_cycle", "has_structure_violation"),
    [
        (0, 1, False, False),
        (51, 1, False, False),
        (5, 0, False, False),
        (5, 6, False, False),
        (12, 11, False, False),
        (2, 1, False, True),
        (4, 3, False, True),
    ],
)
def test_generate_invalid_parameters_raise_value_error(
    vertex_count: int,
    component_count: int,
    has_cycle: bool,
    has_structure_violation: bool,
) -> None:
    """Некорректные комбинации параметров вызывают ValueError."""
    generator = GraphGenerator()
    parameters = LevelGenerationParameters(
        vertex_count=vertex_count,
        component_count=component_count,
        has_cycle=has_cycle,
        has_structure_violation=has_structure_violation,
    )

    with pytest.raises(ValueError):
        generator.generate(parameters)
