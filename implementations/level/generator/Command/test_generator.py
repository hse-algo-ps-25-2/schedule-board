import random
import networkx as nx

from schedule_board.controller.requests.parameters.level_generation_parameters import (
    LevelGenerationParameters,
)
from schedule_board.domain.graph import GeneratedGraph

from .generator import (
    GraphGenerator, 
    _job_name, 
    _treesmaker, 
    _would_create_cycle,
    )


def _parameters_maker(
        vertex_count: int,
        component_count: int = 1,
        has_cycle: bool = False,
        has_structure_violation: bool = False,
) -> LevelGenerationParameters:
    return LevelGenerationParameters(
        vertex_count=vertex_count,
        component_count=component_count,
        has_cycle=has_cycle,
        has_structure_violation=has_structure_violation,
    )

def _components_of(graph: nx.DiGraph) -> list[set]:
    return [set(component) for component in nx.weakly_connected_components(graph)]



def test_job_names():
    """Проверка генерации уникальных имен: a, b ... z, aa, ab ..."""
    assert _job_name(0) == "a"
    assert _job_name(25) == "z"
    assert _job_name(26) == "aa"
    assert _job_name(27) == "ab"

    names = [_job_name(i) for i in range(100)]
    assert len(names) == len(set(names))

def test_treesmaker():
    """Распределение вершин по деревьям с разницей не более 1"""
    cases = [
        (10, 1, [10]),
        (10, 3, [4, 3, 3])
    ]
    for nodes, trees, expected in cases:
        result = _treesmaker(nodes, trees)
        assert result == expected, (nodes, trees)
        assert sum(result) == nodes
        assert len(result) == trees

def test_would_create_cycle():
    """Ребро, замыкающее путь, распознаётся как цикл; ребро в новую вершину - нет"""
    graph = nx.DiGraph()
    graph.add_edges_from([("b", "c"), ("c", "a")])
    graph.add_node("d")
    assert _would_create_cycle(graph, leaf="a", child="b") is True
    assert _would_create_cycle(graph, leaf="a", child="d") is False



def test_generator_returns_graph_and_image():
    """Генератор возвращает граф и изображение"""
    result = GraphGenerator().generate(_parameters_maker(1, 1))
    assert isinstance(result, GeneratedGraph)
    assert isinstance(result.graph, nx.DiGraph)
    assert isinstance(result.image, bytes)
    assert result.image.startswith(b"\x89PNG")



def test_vertex_count_and_components():
    """Число вершин и компонент совпадает с параметрами"""
    for vertex_count, component_count in [(1, 1), (10, 3), (50, 10)]:
        graph = GraphGenerator().generate(
            _parameters_maker(vertex_count, component_count)
        ).graph
        assert graph.number_of_nodes() == vertex_count
        assert len(_components_of(graph)) == component_count

def test_forest_structure():
    """Каждая компонента - обратно ориентированное дерево с одним корнем"""
    for vertex_count, component_count in [(1, 1), (10, 3)]:
        random.seed(0)
        graph = GraphGenerator().generate(
            _parameters_maker(vertex_count, component_count)
        ).graph

        components = _components_of(graph)
        assert len(components) == component_count

        for component in components:
            tree = graph.subgraph(component)

            assert nx.is_directed_acyclic_graph(tree)
            assert tree.number_of_edges() == tree.number_of_nodes() - 1

            roots_in = [n for n in tree if tree.in_degree(n) == 0]
            roots_out = [n for n in tree if tree.out_degree(n) == 0]
            is_from_root = len(roots_in) == 1 and len(roots_out) >= 1
            is_to_root = len(roots_out) == 1 and len(roots_in) >= 1

            assert is_from_root or is_to_root, (
                vertex_count, component_count, component,
                roots_in, roots_out,
            )

def test_components_are_colored_differently():
    """Вершины одной компоненты одного цвета, разные компоненты - разных цветов"""
    graph = GraphGenerator().generate(_parameters_maker(10, 3)).graph
    color_by_component = []
    for component in _components_of(graph):
        colors = {graph.nodes[n]["color"] for n in component}
        assert len(colors) == 1
        color_by_component.append(next(iter(colors)))
    assert len(color_by_component) == len(set(color_by_component))


def test_has_cycle_creates_cycle():
    """При has_cycle=True в графе появляется цикл внутри компоненты"""
    random.seed(0)
    graph = GraphGenerator().generate(_parameters_maker(10, 3, has_cycle=True)).graph
    assert not nx.is_directed_acyclic_graph(graph)
    assert len(_components_of(graph)) == 3

def test_has_cycle_noop_without_pair():
    """Если во всех компонентах по одной вершине, цикл не добавляется"""
    graph = GraphGenerator().generate(_parameters_maker(3, 3, has_cycle=True)).graph
    assert graph.number_of_edges() == 0    

def test_structure_violation_adds_extra_edge():
    """При нарушении структуры появляется вершина с двумя родителями, без циклов"""
    for seed in range(5):
        random.seed(seed)
        graph = GraphGenerator().generate(
            _parameters_maker(10, 3, has_structure_violation=True)
        ).graph
        assert graph.number_of_edges() > 10 - 3, seed
        assert any(graph.in_degree(n) >= 2 for n in graph), seed
        assert nx.is_directed_acyclic_graph(graph), seed
    
def test_flags_priority():
    """Если выставлены оба флага, срабатывает ветка с циклом"""
    random.seed(42)
    graph = GraphGenerator().generate(
        _parameters_maker(10, 3, has_cycle=True, has_structure_violation=True)
    ).graph
    assert not nx.is_directed_acyclic_graph(graph)

