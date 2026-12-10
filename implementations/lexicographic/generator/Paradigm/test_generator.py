"""Проверка генератора лексикографической стратегии"""

import networkx as nx
import pytest

from schedule_board.controller.requests.parameters.lexicographic_generation_parameters import (
    LexicographicGenerationParameters,
)
from schedule_board.domain.graph import GeneratedGraph

from .generator import GraphGenerator

PARAMETER_NAMES = "vertex_count, component_count, has_cycle_flag, has_transitive_edges_flag"

PARAMETER_CASES = [
    (1, 1, False, False),
    (1, 1, True, False),
    (2, 1, True, False),
    (3, 1, False, True),
    (3, 1, True, True),
    (5, 2, False, True),
    (10, 3, True, False),
    (10, 3, False, False),
    (50, 10, True, True),
    (50, 10, False, False),
    (50, 1, True, True),
    (50, 1, False, True),
    (50, 50, False, False),
    (50, 50, True, False),
    (10, 10, True, True),
    (10, 10, False, True),
    (3, 2, True, True),
]


def _is_acyclic(graph: nx.DiGraph) -> bool:
    return nx.is_directed_acyclic_graph(graph)


def _has_transitive_edge(graph: nx.DiGraph) -> bool:
    for start, end in graph.edges():
        if start == end:
            continue
        graph_copy = graph.copy()
        graph_copy.remove_edge(start, end)
        if nx.has_path(graph_copy, start, end):
            return True
    return False


def _weakly_connected_components_count(graph: nx.DiGraph) -> int:
    return len(list(nx.weakly_connected_components(graph)))


def _node_names_are_valid(graph: nx.DiGraph, vertex_count: int) -> bool:
    names = set(graph.nodes())
    if len(names) != vertex_count:
        return False
    for name in names:
        if not isinstance(name, str) or not name.isalpha() or not name.islower():
            return False
    return True


def _no_edges_between_components(graph: nx.DiGraph) -> bool:
    components = list(nx.weakly_connected_components(graph))
    component_map = {}
    for index, component in enumerate(components):
        for node in component:
            component_map[node] = index
    for start, end in graph.edges():
        if component_map[start] != component_map[end]:
            return False
    return True


@pytest.mark.parametrize(PARAMETER_NAMES, PARAMETER_CASES)
def test_generate_returns_expected_types(
    vertex_count: int,
    component_count: int,
    has_cycle_flag: bool,
    has_transitive_edges_flag: bool,
):
    """Генератор возвращает граф и изображение корректных типов"""
    parameters = LexicographicGenerationParameters(
        vertex_count=vertex_count,
        component_count=component_count,
        has_cycle=has_cycle_flag,
        has_transitive_edges=has_transitive_edges_flag,
    )
    generator = GraphGenerator()
    result = generator.generate(parameters)
    assert isinstance(result, GeneratedGraph)
    assert isinstance(result.graph, nx.DiGraph)
    assert isinstance(result.image, bytes)


@pytest.mark.parametrize(PARAMETER_NAMES, PARAMETER_CASES)
def test_vertex_count_matches(
    vertex_count: int,
    component_count: int,
    has_cycle_flag: bool,
    has_transitive_edges_flag: bool,
):
    """Число вершин графа совпадает с параметром vertex_count"""
    parameters = LexicographicGenerationParameters(
        vertex_count=vertex_count,
        component_count=component_count,
        has_cycle=has_cycle_flag,
        has_transitive_edges=has_transitive_edges_flag,
    )
    generator = GraphGenerator()
    result = generator.generate(parameters)
    assert result.graph.number_of_nodes() == vertex_count


@pytest.mark.parametrize(PARAMETER_NAMES, PARAMETER_CASES)
def test_component_count_matches(
    vertex_count: int,
    component_count: int,
    has_cycle_flag: bool,
    has_transitive_edges_flag: bool,
):
    """Число компонент слабой связности совпадает с параметром component_count"""
    parameters = LexicographicGenerationParameters(
        vertex_count=vertex_count,
        component_count=component_count,
        has_cycle=has_cycle_flag,
        has_transitive_edges=has_transitive_edges_flag,
    )
    generator = GraphGenerator()
    result = generator.generate(parameters)
    assert _weakly_connected_components_count(result.graph) == component_count


@pytest.mark.parametrize(PARAMETER_NAMES, PARAMETER_CASES)
def test_cycle_presence(
    vertex_count: int,
    component_count: int,
    has_cycle_flag: bool,
    has_transitive_edges_flag: bool,
):
    """Наличие цикла соответствует флагу has_cycle с учётом возможности построения"""
    parameters = LexicographicGenerationParameters(
        vertex_count=vertex_count,
        component_count=component_count,
        has_cycle=has_cycle_flag,
        has_transitive_edges=has_transitive_edges_flag,
    )
    generator = GraphGenerator()
    result = generator.generate(parameters)
    graph = result.graph

    if has_cycle_flag:
        assert not _is_acyclic(graph), "Ожидался цикл"
    else:
        assert _is_acyclic(graph), "Цикл не ожидался"


@pytest.mark.parametrize(PARAMETER_NAMES, PARAMETER_CASES)
def test_transitive_edges_presence(
    vertex_count: int,
    component_count: int,
    has_cycle_flag: bool,
    has_transitive_edges_flag: bool,
):
    """Наличие транзитивной дуги соответствует флагу has_transitive_edges с учётом возможности построения"""
    parameters = LexicographicGenerationParameters(
        vertex_count=vertex_count,
        component_count=component_count,
        has_cycle=has_cycle_flag,
        has_transitive_edges=has_transitive_edges_flag,
    )
    generator = GraphGenerator()
    result = generator.generate(parameters)
    graph = result.graph

    max_component_size = vertex_count - (component_count - 1)
    if has_transitive_edges_flag and max_component_size >= 3:
        assert _has_transitive_edge(graph), "Ожидалась транзитивная дуга"
    else:
        assert not _has_transitive_edge(graph), "Транзитивная дуга не ожидалась"


@pytest.mark.parametrize(PARAMETER_NAMES, PARAMETER_CASES)
def test_node_names_are_unique_and_valid(
    vertex_count: int,
    component_count: int,
    has_cycle_flag: bool,
    has_transitive_edges_flag: bool,
):
    """Имена вершин уникальны и состоят из строчных латинских букв"""
    parameters = LexicographicGenerationParameters(
        vertex_count=vertex_count,
        component_count=component_count,
        has_cycle=has_cycle_flag,
        has_transitive_edges=has_transitive_edges_flag,
    )
    generator = GraphGenerator()
    result = generator.generate(parameters)
    assert _node_names_are_valid(result.graph, vertex_count)


@pytest.mark.parametrize(PARAMETER_NAMES, PARAMETER_CASES)
def test_no_edges_between_components(
    vertex_count: int,
    component_count: int,
    has_cycle_flag: bool,
    has_transitive_edges_flag: bool,
):
    """Между компонентами слабой связности нет дуг"""
    parameters = LexicographicGenerationParameters(
        vertex_count=vertex_count,
        component_count=component_count,
        has_cycle=has_cycle_flag,
        has_transitive_edges=has_transitive_edges_flag,
    )
    generator = GraphGenerator()
    result = generator.generate(parameters)
    assert _no_edges_between_components(result.graph)


@pytest.mark.parametrize(PARAMETER_NAMES, PARAMETER_CASES)
def test_image_is_valid_png(
    vertex_count: int,
    component_count: int,
    has_cycle_flag: bool,
    has_transitive_edges_flag: bool,
):
    """Изображение является корректным PNG-файлом"""
    parameters = LexicographicGenerationParameters(
        vertex_count=vertex_count,
        component_count=component_count,
        has_cycle=has_cycle_flag,
        has_transitive_edges=has_transitive_edges_flag,
    )
    generator = GraphGenerator()
    result = generator.generate(parameters)
    assert result.image.startswith(b"\x89PNG\r\n\x1a\n")