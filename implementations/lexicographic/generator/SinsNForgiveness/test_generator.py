"""Проверки свойств графа, реального PNG и подключения к оболочке."""

from io import BytesIO
from pathlib import Path

import networkx as nx
import pytest
from PIL import Image
from schedule_board.controller.requests.parameters.lexicographic_generation_parameters import (
    LexicographicGenerationParameters,
)
from schedule_board.controller.role import Role
from schedule_board.controller.scheduling_model import SchedulingModel
from schedule_board.graph_codec import GraphCodec
from schedule_board.importer import ImplementationImporter

from . import generator as implementation


def parameters(count, components, cycle=False, transitive=False):
    return LexicographicGenerationParameters(
        vertex_count=count,
        component_count=components,
        has_cycle=cycle,
        has_transitive_edges=transitive,
    )


def transitive_edges(graph):
    """Независимая проверка: удалить дугу и искать альтернативный путь."""
    result = []
    for source, target in list(graph.edges):
        reduced = graph.copy()
        reduced.remove_edge(source, target)
        if source == target:
            alternative = any(source in cycle for cycle in nx.simple_cycles(reduced))
        else:
            alternative = nx.has_path(reduced, source, target)
        if alternative:
            result.append((source, target))
    return result


CASES = [
    (count, components, cycle, transitive)
    for count in range(1, 51)
    for components in range(1, min(10, count) + 1)
    for cycle in (False, True)
    for transitive in (False, True)
]


@pytest.mark.parametrize("count,components,cycle,transitive", CASES)
def test_all_valid_parameters(monkeypatch, count, components, cycle, transitive):
    # Массовый перебор проверяет граф; реальные PNG проверяются отдельно ниже.
    monkeypatch.setattr(implementation, "_image", lambda graph: b"image")
    result = implementation.GraphGenerator().generate(
        parameters(count, components, cycle, transitive)
    )
    graph = result.graph
    assert type(graph) is nx.DiGraph
    assert len(graph) == count
    assert nx.number_weakly_connected_components(graph) == components
    assert all(name.isascii() and name.isalpha() for name in graph)
    assert len(set(graph)) == count
    assert all(data["duration"] == 1 for _, data in graph.nodes(data=True))
    assert (not nx.is_directed_acyclic_graph(graph)) == cycle
    possible = any(len(component) >= 3 for component in nx.weakly_connected_components(graph))
    assert bool(transitive_edges(graph)) == (transitive and possible)
    assert result.image == b"image"


@pytest.mark.parametrize("count,components", [(1, 1), (12, 3), (24, 4), (50, 10)])
@pytest.mark.parametrize(
    "cycle,transitive", [(False, False), (False, True), (True, False), (True, True)]
)
def test_real_png(count, components, cycle, transitive):
    before = implementation.plt.get_fignums()
    result = implementation.GraphGenerator().generate(
        parameters(count, components, cycle, transitive)
    )
    assert result.image.startswith(b"\x89PNG\r\n\x1a\n")
    with Image.open(BytesIO(result.image)) as image:
        assert image.format == "PNG"
        assert min(image.size) > 100
        image.verify()
    assert implementation.plt.get_fignums() == before


@pytest.mark.parametrize(
    "field,value",
    [
        ("vertex_count", 0),
        ("vertex_count", 51),
        ("vertex_count", 2.5),
        ("vertex_count", True),
        ("component_count", 0),
        ("component_count", 11),
        ("component_count", 7),
        ("component_count", 1.5),
        ("component_count", True),
        ("has_cycle", 1),
        ("has_transitive_edges", "yes"),
    ],
)
def test_invalid_parameters(field, value):
    values = parameters(6, 2).model_dump()
    values[field] = value
    # model_construct не приводит значения: проверяем защиту самого генератора.
    invalid = LexicographicGenerationParameters.model_construct(**values)
    with pytest.raises(ValueError, match="."):
        implementation.GraphGenerator().generate(invalid)


def test_figure_closed_after_save_error(monkeypatch):
    from matplotlib.figure import Figure

    def fail(*args, **kwargs):
        raise OSError("save failed")

    before = implementation.plt.get_fignums()
    monkeypatch.setattr(Figure, "savefig", fail)
    with pytest.raises(OSError, match="save failed"):
        implementation.GraphGenerator().generate(parameters(3, 1))
    assert implementation.plt.get_fignums() == before


def test_names_after_z():
    assert implementation._job_name(0) == "a"
    assert implementation._job_name(25) == "z"
    assert implementation._job_name(26) == "aa"
    assert implementation._job_name(49) == "ax"


def test_repeated_calls_do_not_share_state(monkeypatch):
    monkeypatch.setattr(implementation, "_image", lambda graph: b"image")
    generator = implementation.GraphGenerator()
    first = generator.generate(parameters(5, 1, True, True))
    second = generator.generate(parameters(5, 5))
    assert len(first.graph.edges) > 0
    assert len(second.graph.edges) == 0
    assert first.graph is not second.graph


def test_importer_and_serialization(monkeypatch):
    # Путь вычисляется и для пакета в архиве, и для папки внутри учебного проекта.
    root = Path(__file__).resolve().parents[3]
    monkeypatch.setenv("SCHEDULE_BOARD_IMPLEMENTATIONS", str(root))
    importer = ImplementationImporter()
    loaded = importer.load(SchedulingModel.lexicographic, Role.generator, "SinsNForgiveness")
    assert loaded is not None
    generated = loaded.generate(parameters(5, 2, True, True))
    codec = GraphCodec()
    restored = codec.restore(codec.serialize(generated.graph))
    assert nx.utils.graphs_equal(restored, generated.graph)
