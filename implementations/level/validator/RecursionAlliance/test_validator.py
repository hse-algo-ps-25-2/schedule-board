import networkx as nx

from .validator import LevelGraphValidator


def test_validator_returns_report_values():
    """Методы возвращают число компонентов, цикл и признак нарушения структуры"""
    validator = LevelGraphValidator()
    graph = nx.DiGraph()
    assert isinstance(validator.component_count(graph), int)
    cycle = validator.cycle(graph)
    assert isinstance(cycle, list)
    value = validator.has_structure_violation(graph)
    assert isinstance(value, bool)


def _build_graph(edges, nodes=None):
    """Собрать орграф из списка дуг и, при необходимости, изолированных вершин."""
    graph = nx.DiGraph()
    if nodes is not None:
        graph.add_nodes_from(nodes)
    graph.add_edges_from(edges)
    return graph


def test_component_count_empty_graph():
    """Проверка числа компонент слабой связности для пустого графа."""
    validator = LevelGraphValidator()
    assert validator.component_count(nx.DiGraph()) == 0


def test_component_count_single_vertex():
    """Проверка числа компонент слабой связности для изолированной вершины."""
    validator = LevelGraphValidator()
    graph = _build_graph([], nodes=["A"])
    assert validator.component_count(graph) == 1


def test_component_count_isolated_vertices():
    """Проверка числа компонент слабой связности для трёх изолированных вершин."""
    validator = LevelGraphValidator()
    graph = _build_graph([], nodes=["A", "B", "C"])
    assert validator.component_count(graph) == 3


def test_component_count_weakly_connected_chain():
    """Проверка числа компонент слабой связности для цепочки дуг."""
    validator = LevelGraphValidator()
    graph = _build_graph([("A", "B"), ("B", "C")])
    assert validator.component_count(graph) == 1


def test_component_count_ignores_direction():
    """Проверка игнорирования направления дуг при подсчёте компонент слабой связности."""
    validator = LevelGraphValidator()
    graph = _build_graph([("A", "B"), ("C", "B")])
    assert validator.component_count(graph) == 1


def test_component_count_two_components():
    """Проверка числа компонент слабой связности для двух независимых дуг."""
    validator = LevelGraphValidator()
    graph = _build_graph([("A", "B"), ("C", "D")])
    assert validator.component_count(graph) == 2


def test_cycle_empty_graph():
    """Проверка поиска цикла в пустом орграфе."""
    validator = LevelGraphValidator()
    assert validator.cycle(nx.DiGraph()) == []


def test_cycle_acyclic_graph():
    """Проверка поиска цикла в ациклическом орграфе."""
    validator = LevelGraphValidator()
    graph = _build_graph([("A", "B"), ("B", "C")])
    assert validator.cycle(graph) == []


def test_cycle_simple_cycle():
    """Проверка поиска простого цикла в орграфе."""
    validator = LevelGraphValidator()
    graph = _build_graph([("A", "B"), ("B", "C"), ("C", "A")])
    cycle = validator.cycle(graph)
    assert cycle[0] == cycle[-1]
    assert set(cycle) == {"A", "B", "C"}
    assert len(cycle) == 4


def test_cycle_self_loop():
    """Проверка поиска петли в орграфе."""
    validator = LevelGraphValidator()
    graph = _build_graph([("A", "A")])
    assert validator.cycle(graph) == ["A", "A"]


def test_cycle_in_one_of_two_components():
    """Проверка поиска цикла во второй компоненте слабой связности."""
    validator = LevelGraphValidator()
    graph = _build_graph([("A", "B"), ("B", "A"), ("C", "D")])
    cycle = validator.cycle(graph)
    assert cycle[0] == cycle[-1]
    assert set(cycle) == {"A", "B"}


def test_structure_violation_empty_graph():
    """Проверка признака нарушения структуры для пустого графа."""
    validator = LevelGraphValidator()
    assert validator.has_structure_violation(nx.DiGraph()) is False


def test_structure_violation_single_vertex():
    """Проверка признака нарушения структуры для графа из одной вершины."""
    validator = LevelGraphValidator()
    graph = _build_graph([], nodes=["A"])
    assert validator.has_structure_violation(graph) is False


def test_structure_violation_valid_tree():
    """Проверка признака нарушения структуры для дерева, ориентированного к корню."""
    validator = LevelGraphValidator()
    graph = _build_graph([("A", "B"), ("C", "B")])
    assert validator.has_structure_violation(graph) is False


def test_structure_violation_valid_forest():
    """Проверка признака нарушения структуры для леса из двух деревьев."""
    validator = LevelGraphValidator()
    graph = _build_graph([("A", "B"), ("C", "D")])
    assert validator.has_structure_violation(graph) is False


def test_structure_violation_more_than_one_outgoing_edge():
    """Проверка признака нарушения структуры при двух исходящих дугах из вершины."""
    validator = LevelGraphValidator()
    graph = _build_graph([("A", "B"), ("A", "C")])
    assert validator.has_structure_violation(graph) is True


def test_structure_violation_cycle():
    """Проверка признака нарушения структуры при наличии цикла."""
    validator = LevelGraphValidator()
    graph = _build_graph([("A", "B"), ("B", "C"), ("C", "A")])
    assert validator.has_structure_violation(graph) is True


def test_structure_violation_self_loop():
    """Проверка признака нарушения структуры при наличии петли."""
    validator = LevelGraphValidator()
    graph = _build_graph([("A", "A")])
    assert validator.has_structure_violation(graph) is True


def test_structure_violation_valid_chain():
    """Проверка признака нарушения структуры для линейной цепочки."""
    validator = LevelGraphValidator()
    graph = _build_graph([("A", "B"), ("B", "C")])
    assert validator.has_structure_violation(graph) is False
