import networkx as nx

from .validator import LexicographicGraphValidator


def _assert_cycle_output(graph, actual, expected_cycles):
    """Проверка поиска цикла с учётом циклических сдвигов и
    возможности выбрать любой цикл
    """
    assert isinstance(actual, list)
    assert len(actual) >= 2
    assert actual[0] == actual[-1]

    assert all(graph.has_edge(actual[i], actual[i + 1]) for i in range(len(actual) - 1))

    assert any(
        actual == expected[i:] + expected[: i + 1]
        for expected in expected_cycles
        for i in range(len(expected))
    )


def test_validator_returns_report_values():
    """Методы возвращают число компонентов, цикл и транзитивные дуги"""
    validator = LexicographicGraphValidator()
    graph = nx.DiGraph()
    assert isinstance(validator.component_count(graph), int)
    cycle = validator.cycle(graph)
    assert isinstance(cycle, list)
    value = validator.transitive_edges(graph)
    assert isinstance(value, list)


def test_no_edges():
    """Граф без рёбер - нет циклов, связей.
    Компонент столько же, сколько и вершин"""

    validator = LexicographicGraphValidator()
    graph = nx.DiGraph()
    assert validator.component_count(graph) == 0
    assert validator.cycle(graph) == []
    assert validator.transitive_edges(graph) == []
    graph.add_nodes_from("A")
    assert validator.component_count(graph) == 1
    assert validator.cycle(graph) == []
    assert validator.transitive_edges(graph) == []
    graph.add_nodes_from("BCDEFGH")
    assert validator.component_count(graph) == 8
    assert validator.cycle(graph) == []
    assert validator.transitive_edges(graph) == []


def test_component_count_components_simple():
    """Объединение изолированных вершин уменьшает число компонент"""

    validator = LexicographicGraphValidator()
    graph = nx.DiGraph()
    graph.add_nodes_from("ABC")
    assert validator.component_count(graph) == 3
    graph.add_edges_from([("A", "B")])
    assert validator.component_count(graph) == 2
    graph.add_edges_from([("B", "C")])
    assert validator.component_count(graph) == 1
    graph.add_edges_from([("C", "A")])
    assert validator.component_count(graph) == 1


def test_self_loop():
    """Нахождение цикла из одной вершины"""

    validator = LexicographicGraphValidator()
    graph = nx.DiGraph()
    graph.add_nodes_from(["A"])

    assert validator.component_count(graph) == 1
    assert validator.cycle(graph) == []

    graph.add_edge("A", "A")
    assert validator.component_count(graph) == 1
    assert validator.cycle(graph) == ["A", "A"]
    assert validator.transitive_edges(graph) == []


def test_simple_cycles():
    """Нахождение простых циклов"""

    validator = LexicographicGraphValidator()
    graph = nx.DiGraph()

    for size in [2, 3, 4, 10]:
        nodes = ["node_" + str(i) for i in range(size)]

        graph.clear()
        graph.add_nodes_from(nodes)
        graph.add_edges_from([(nodes[i], nodes[(i + 1) % size]) for i in range(size)])

        assert validator.component_count(graph) == 1
        _assert_cycle_output(graph, validator.cycle(graph), [nodes])
        assert validator.transitive_edges(graph) == []


def test_node_names():
    """Циклы и транзитные рёбра обнаружаются при любых идентификаторах вершин"""
    validator = LexicographicGraphValidator()
    graph = nx.DiGraph()

    for nodes in [
        ["A", "B", "C"],
        ["10", "2", "1"],
        [0, -10, 100],
        [(1, 2), (3, 4), (5, 6)],
        ["A", 0, (1, 2)],
        [-100, False, (2)],
    ]:
        a, b, c = nodes

        graph.clear()
        graph.add_nodes_from(nodes)
        graph.add_edges_from(
            [
                (a, b),
                (b, c),
                (c, a),
            ]
        )

        assert validator.component_count(graph) == 1
        _assert_cycle_output(graph, validator.cycle(graph), [nodes])
        assert validator.transitive_edges(graph) == []

        graph.add_edge(a, c)
        _assert_cycle_output(graph, validator.cycle(graph), [nodes, [a, c]])
        assert validator.transitive_edges(graph) == [(a, c)]


def test_cycle_and_transitivity_in_different_components():
    """Наличие цикла в одной компоненте не мешает поиску
    транзитных рёбер в других"""
    validator = LexicographicGraphValidator()
    graph = nx.DiGraph()
    graph.add_nodes_from(["A", "B", "C", "D", "E", "F"])
    graph.add_edges_from(
        [
            ("A", "B"),
            ("B", "A"),
            ("C", "D"),
            ("D", "E"),
            ("C", "E"),
        ]
    )

    assert validator.component_count(graph) == 3
    _assert_cycle_output(graph, validator.cycle(graph), [["A", "B"]])
    assert validator.transitive_edges(graph) == [("C", "E")]

    graph.add_edge("E", "C")

    _assert_cycle_output(
        graph,
        validator.cycle(graph),
        [
            ["A", "B"],
            ["C", "D", "E"],
            ["C", "E"],
        ],
    )
    assert validator.transitive_edges(graph) == [("C", "E")]


def test_cycle_with_transitive_edges():
    """Транзитные рёбра находятся в графе с циклом"""
    validator = LexicographicGraphValidator()
    graph = nx.DiGraph()
    graph.add_nodes_from(["A", "B", "C", "D", "E", "F", "G", "H", "I"])
    graph.add_edges_from(
        [
            ("A", "C"),
            ("A", "E"),
            ("A", "G"),
            ("B", "G"),
            ("B", "I"),
            ("C", "D"),
            ("D", "E"),
            ("D", "G"),
            ("E", "F"),
            ("F", "D"),
            ("G", "H"),
        ]
    )

    _assert_cycle_output(graph, validator.cycle(graph), [["E", "F", "D"]])
    assert validator.transitive_edges(graph) == [("A", "E"), ("A", "G")]

    graph.add_edge("F", "C")

    _assert_cycle_output(
        graph,
        validator.cycle(graph),
        [["E", "F", "D"], ["C", "D", "E", "F"]],
    )
    assert sorted(validator.transitive_edges(graph)) == [
        ("A", "C"),
        ("A", "E"),
        ("A", "G"),
        ("F", "D"),
    ]

    graph.remove_edge("F", "C")
    graph.add_edge("E", "D")

    _assert_cycle_output(graph, validator.cycle(graph), [["E", "F", "D"], ["E", "D"]])
    assert sorted(validator.transitive_edges(graph)) == [("A", "E"), ("A", "G"), ("E", "D")]


def test_mutually_redundant_edges():
    """Находятся все взаимозаменяемые транзитивные рёбра"""
    validator = LexicographicGraphValidator()
    graph = nx.DiGraph()
    graph.add_nodes_from(["A", "B", "C"])
    graph.add_edges_from(
        [
            ("A", "B"),
            ("B", "A"),
            ("A", "C"),
            ("B", "C"),
        ]
    )

    _assert_cycle_output(graph, validator.cycle(graph), [["A", "B"]])
    assert (validator.transitive_edges(graph)) == [("A", "C"), ("B", "C")] or (
        validator.transitive_edges(graph)
    ) == [("B", "C"), ("A", "C")]

    graph.remove_edge("A", "C")

    _assert_cycle_output(graph, validator.cycle(graph), [["A", "B"]])
    assert validator.transitive_edges(graph) == []

    graph.add_edge("A", "C")
    graph.remove_edge("B", "C")

    _assert_cycle_output(graph, validator.cycle(graph), [["A", "B"]])
    assert validator.transitive_edges(graph) == []


def test_validation_does_not_mutate_graph():
    """Повторные проверки не меняют исходный граф"""
    validator = LexicographicGraphValidator()
    graph = nx.DiGraph()
    graph.add_nodes_from(["A", "B", "C", "D", "E", "F", "G", "H", "I", "J", "K"])
    graph.add_edges_from(
        [
            ("A", "C"),
            ("A", "E"),
            ("A", "G"),
            ("B", "G"),
            ("B", "I"),
            ("C", "D"),
            ("D", "E"),
            ("D", "G"),
            ("E", "F"),
            ("F", "D"),
            ("G", "H"),
            ("J", "K"),
        ]
    )
    original = graph.copy()

    for i in range(3):
        assert validator.component_count(graph) == 2
        _assert_cycle_output(graph, validator.cycle(graph), [["E", "F", "D"]])
        assert validator.transitive_edges(graph) == [("A", "E"), ("A", "G")]
        assert nx.utils.graphs_equal(graph, original)


def test_large_cycle():
    """Обнаружение длинного цикла"""
    validator = LexicographicGraphValidator()
    graph = nx.DiGraph()

    size = 10000
    nodes = list(range(size))

    graph.add_nodes_from(nodes)
    graph.add_edges_from([(i, i + 1) for i in range(size - 1)])

    assert validator.component_count(graph) == 1
    assert validator.cycle(graph) == []

    graph.add_edge(size - 1, 0)

    assert validator.component_count(graph) == 1
    _assert_cycle_output(graph, validator.cycle(graph), [nodes])

    graph.remove_edge(size // 3, size // 3 + 1)

    assert validator.component_count(graph) == 1
    assert validator.cycle(graph) == []

    graph.add_edge(size // 3, 2 * (size // 3) + 1)

    assert validator.component_count(graph) == 1
    _assert_cycle_output(
        graph, validator.cycle(graph), [nodes[: (size // 3) + 1] + nodes[2 * (size // 3) + 1 :]]
    )
