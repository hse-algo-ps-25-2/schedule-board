"""Тесты генератора команды rathub для метода критического пути"""

from io import BytesIO
from string import ascii_lowercase

import networkx as nx
import pytest
from matplotlib.colors import to_rgba
from PIL import Image

from schedule_board.controller.requests.parameters.critical_path_generation_parameters import (
    CriticalPathGenerationParameters,
)
from schedule_board.controller.requests.parameters.generation_parameters import (
    GenerationParameters,
)
from schedule_board.domain.graph import GeneratedGraph

from . import generator
from .generator import GraphGenerator


def test_demo_generator_returns_graph_and_image():
    """Проверка возвращаемого графа и изображения."""
    generator = GraphGenerator()
    parameters = CriticalPathGenerationParameters(
        vertex_count=1,
        component_count=1,
        has_cycle=False,
        min_duration=1,
        max_duration=1,
    )
    result = generator.generate(parameters)
    assert isinstance(result, GeneratedGraph)
    assert isinstance(result.graph, nx.DiGraph)
    assert isinstance(result.image, bytes)


@pytest.fixture
def graph_generator(monkeypatch):
    """Подмена отрисовки при переборе параметров графа."""
    monkeypatch.setattr(generator, "_image", lambda graph: b"")
    return GraphGenerator()


@pytest.mark.parametrize("has_cycle", [False, True])
@pytest.mark.parametrize("vertex_count", range(1, 51))
def test_graph_topology(graph_generator, vertex_count, has_cycle):
    """Проверка имен, связности, цикличности и цвета для всех размеров."""
    names = list(ascii_lowercase) + [f"a{letter}" for letter in ascii_lowercase]
    for component_count in range(1, min(vertex_count, 10) + 1):
        parameters = CriticalPathGenerationParameters(
            vertex_count=vertex_count,
            component_count=component_count,
            has_cycle=has_cycle,
            min_duration=1,
            max_duration=20,
        )

        graph = graph_generator.generate(parameters).graph

        assert isinstance(graph, nx.DiGraph)
        assert len(graph) == vertex_count
        assert set(graph) == set(names[:vertex_count])
        components = list(nx.weakly_connected_components(graph))
        assert len(components) == component_count, parameters

        component_colors = set()
        for component in components:
            colors = {to_rgba(graph.nodes[name]["color"]) for name in component}
            assert len(colors) == 1, parameters
            component_colors.update(colors)
        assert len(component_colors) == component_count, parameters
        assert nx.is_directed_acyclic_graph(graph) is (not has_cycle), parameters


@pytest.mark.parametrize("min_duration", range(1, 21))
def test_duration_bounds(graph_generator, min_duration):
    """Проверка целочисленной длительности на всех допустимых интервалах."""
    for max_duration in range(min_duration, 21):
        parameters = CriticalPathGenerationParameters(
            vertex_count=50,
            component_count=1,
            has_cycle=False,
            min_duration=min_duration,
            max_duration=max_duration,
        )

        graph = graph_generator.generate(parameters).graph

        for attributes in graph.nodes.values():
            duration = attributes["duration"]
            assert type(duration) is int
            assert min_duration <= duration <= max_duration, parameters


def assert_decodable_png(data):
    """Проверка формата PNG и декодирования изображения."""
    assert isinstance(data, bytes)
    with Image.open(BytesIO(data)) as image:
        assert image.format == "PNG"
        assert image.width > 0 and image.height > 0
        image.load()


@pytest.mark.parametrize(
    ("vertex_count", "component_count"),
    [(1, 1), (2, 1), (10, 10), (14, 1), (15, 1), (50, 1), (50, 10)],
)
def test_generated_png_is_decodable(vertex_count, component_count):
    """Проверка PNG для петель, больших графов и нескольких компонент."""
    parameters = CriticalPathGenerationParameters(
        vertex_count=vertex_count,
        component_count=component_count,
        has_cycle=True,
        min_duration=1,
        max_duration=20,
    )

    assert_decodable_png(GraphGenerator().generate(parameters).image)


def test_generation_requires_critical_path_parameters():
    """Проверка отказа при передаче параметров без границ длительности."""
    parameters = GenerationParameters(vertex_count=1, component_count=1, has_cycle=False)

    with pytest.raises(TypeError, match="Нужны параметры генерации для метода критического пути"):
        GraphGenerator().generate(parameters)
