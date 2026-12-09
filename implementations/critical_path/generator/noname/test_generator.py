"""Проверка генератора графа для метода критического пути"""

import networkx as nx
import pytest

from schedule_board.controller.requests.parameters.critical_path_generation_parameters import (
    CriticalPathGenerationParameters,
)
from schedule_board.domain.graph import GeneratedGraph

from .generator import GraphGenerator


def generate(
    vertex_count=10,
    component_count=3,
    has_cycle=False,
    min_duration=1,
    max_duration=20,
):
    generator = GraphGenerator()
    parameters = CriticalPathGenerationParameters(
        vertex_count=vertex_count,
        component_count=component_count,
        has_cycle=has_cycle,
        min_duration=min_duration,
        max_duration=max_duration,
    )
    return generator.generate(parameters)


def test_generator_returns_graph_and_image():
    """Генератор возвращает граф и изображение."""
    result = generate(
        vertex_count=1,
        component_count=1,
        min_duration=1,
        max_duration=1,
    )

    assert isinstance(result, GeneratedGraph)
    assert isinstance(result.graph, nx.DiGraph)
    assert isinstance(result.image, bytes)
    
    assert result.image.startswith(b"\x89PNG\r\n\x1a\n")


@pytest.mark.parametrize(
    "vertex_count, component_count",
    [
        (1, 1),
        (2, 1),
        (2, 2),
        (10, 3),
        (25, 5),
        (50, 10),
    ],
)
def test_vertex_and_component_counts(vertex_count, component_count):
    """Количество вершин и компонент соответствует параметрам."""
    result = generate(vertex_count, component_count)
    graph = result.graph

    assert graph.number_of_nodes() == vertex_count
    assert nx.number_weakly_connected_components(graph) == component_count


def test_vertex_names_are_unique_and_latin():
    """Имена вершин уникальны и состоят из латинских букв."""
    graph = generate(vertex_count=50, component_count=5).graph
    names = list(graph.nodes)

    assert len(names) == len(set(names))
    assert all(
        isinstance(name, str)
        and name
        and all("a" <= char <= "z" for char in name)
        for name in names
    )


@pytest.mark.parametrize(
    "min_duration, max_duration",
    [
        (1, 1),
        (1, 20),
        (5, 10),
        (20, 20),
    ],
)
def test_vertex_durations(min_duration, max_duration):
    """Длительность каждой работы находится в заданном диапазоне."""
    graph = generate(
        vertex_count=20,
        component_count=4,
        min_duration=min_duration,
        max_duration=max_duration,
    ).graph

    for _, attributes in graph.nodes(data=True):
        assert "duration" in attributes
        assert isinstance(attributes["duration"], int)
        assert min_duration <= attributes["duration"] <= max_duration


def test_each_component_has_one_color():
    """Все вершины одной компоненты имеют одинаковый цвет."""
    graph = generate(vertex_count=20, component_count=4).graph

    for component in nx.weakly_connected_components(graph):
        colors = {
            graph.nodes[vertex]["color"]
            for vertex in component
        }
        assert len(colors) == 1


def test_different_components_have_different_colors():
    """Разные компоненты имеют разные цвета."""
    graph = generate(vertex_count=20, component_count=4).graph

    component_colors = [
        next(iter({
            graph.nodes[vertex]["color"]
            for vertex in component
        }))
        for component in nx.weakly_connected_components(graph)
    ]

    assert len(component_colors) == len(set(component_colors))


def test_graph_without_cycle_is_acyclic():
    """Граф без запрошенного цикла является ациклическим."""
    graph = generate(
        vertex_count=20,
        component_count=4,
        has_cycle=False,
    ).graph

    assert nx.is_directed_acyclic_graph(graph)


def test_graph_with_cycle_contains_cycle():
    """Граф с запрошенным циклом действительно содержит цикл."""
    graph = generate(
        vertex_count=20,
        component_count=4,
        has_cycle=True,
    ).graph

    assert not nx.is_directed_acyclic_graph(graph)


@pytest.mark.parametrize(
    "vertex_count, component_count",
    [
        (1, 1),
        (2, 2),
        (5, 5),
        (10, 3),
    ],
)
def test_cycle_with_different_component_sizes(
    vertex_count,
    component_count,
):
    """Цикл создаётся даже при компонентах из одной вершины."""
    graph = generate(
        vertex_count=vertex_count,
        component_count=component_count,
        has_cycle=True,
    ).graph

    assert not nx.is_directed_acyclic_graph(graph)


def test_components_are_not_connected_to_each_other():
    """Между разными компонентами нет рёбер."""
    graph = generate(vertex_count=20, component_count=4).graph

    components = list(nx.weakly_connected_components(graph))
    component_by_vertex = {
        vertex: index
        for index, component in enumerate(components)
        for vertex in component
    }

    for source, target in graph.edges:
        assert component_by_vertex[source] == component_by_vertex[target]


def test_generator_produces_different_graphs():
    """Повторные вызовы генератора дают разные графы."""
    generator = GraphGenerator()
    parameters = CriticalPathGenerationParameters(
        vertex_count=20,
        component_count=4,
        has_cycle=False,
        min_duration=1,
        max_duration=20,
    )

    first = generator.generate(parameters).graph
    second = generator.generate(parameters).graph

    first_structure = (
        frozenset(first.nodes),
        frozenset(first.edges),
    )
    second_structure = (
        frozenset(second.nodes),
        frozenset(second.edges),
    )

    assert first_structure != second_structure
