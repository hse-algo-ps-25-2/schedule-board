"""Тесты стратегии метода критического пути."""

import networkx as nx
import pytest

from schedule_board.domain.abstract_schedule import AbstractSchedule

from .strategy import ScheduleBuilder, demoucron


def make_graph(durations, edges=()):
    """Создаёт граф работ с заданными длительностями."""
    graph = nx.DiGraph()
    for name, duration in durations.items():
        graph.add_node(name, duration=duration)
    graph.add_edges_from(edges)
    return graph


def get_intervals(schedule):
    """Возвращает интервалы выполнения работ без простоев."""
    return {
        item.task_name: (item.start, item.start + item.duration)
        for executor in range(schedule.executor_count)
        for item in schedule.get_schedule_for_executor(executor)
        if not item.is_downtime
    }


def test_demoucron():
    """Проверяет последовательное выделение уровней графа."""
    matrix = [
        [0, 0, 1, 0],
        [0, 0, 1, 0],
        [0, 0, 0, 1],
        [0, 0, 0, 0],
    ]
    assert demoucron(matrix) == [0, 1, 2, 3]


def test_demoucron_empty():
    """Пустая матрица не содержит вершин."""
    assert demoucron([]) == []


def test_demoucron_cycle():
    """Алгоритм обнаруживает цикл."""
    with pytest.raises(ValueError, match="В орграфе есть цикл, расписания нет"):
        demoucron([[0, 1], [1, 0]])


def test_empty_graph():
    """Пустой граф не требует исполнителей."""
    schedule = ScheduleBuilder().build(nx.DiGraph())
    assert schedule.duration == 0
    assert schedule.executor_count == 0


def test_single_task():
    """Одна работа начинается в нулевой момент."""
    schedule = ScheduleBuilder().build(make_graph({"A": 4}))
    assert isinstance(schedule, AbstractSchedule)
    assert schedule.duration == 4
    assert schedule.executor_count == 1
    assert get_intervals(schedule) == {"A": (0, 4)}


def test_chain():
    """Последовательные работы выполняет один исполнитель."""
    graph = make_graph(
        {"A": 2, "B": 3, "C": 4},
        [("A", "B"), ("B", "C")],
    )
    schedule = ScheduleBuilder().build(graph)

    assert schedule.duration == 9
    assert schedule.executor_count == 1
    assert get_intervals(schedule) == {
        "A": (0, 2),
        "B": (2, 5),
        "C": (5, 9),
    }


def test_independent_tasks():
    """Независимые работы выполняются одновременно."""
    schedule = ScheduleBuilder().build(make_graph({"A": 2, "B": 5, "C": 3}))

    assert schedule.duration == 5
    assert schedule.executor_count == 3
    assert get_intervals(schedule) == {
        "A": (0, 2),
        "B": (0, 5),
        "C": (0, 3),
    }


def test_multiple_predecessors():
    """Работа ожидает окончания последнего предшественника."""
    graph = make_graph(
        {"A": 2, "B": 5, "C": 3},
        [("A", "C"), ("B", "C")],
    )
    schedule = ScheduleBuilder().build(graph)

    assert schedule.duration == 8
    assert schedule.executor_count == 2
    assert get_intervals(schedule)["C"] == (5, 8)

    first = schedule.get_schedule_for_executor(0)
    assert first[1].is_downtime
    assert first[1].start == 2
    assert first[1].duration == 3

    second = schedule.get_schedule_for_executor(1)
    assert second[-1].is_downtime
    assert second[-1].start == 5
    assert second[-1].duration == 3


def test_parallel_branches():
    """Проверяет разветвление и последующее объединение работ."""
    graph = make_graph(
        {"A": 2, "B": 3, "C": 5, "D": 1},
        [("A", "B"), ("A", "C"), ("B", "D"), ("C", "D")],
    )
    schedule = ScheduleBuilder().build(graph)

    assert schedule.duration == 8
    assert schedule.executor_count == 2
    assert get_intervals(schedule) == {
        "A": (0, 2),
        "B": (2, 5),
        "C": (2, 7),
        "D": (7, 8),
    }

    second = schedule.get_schedule_for_executor(1)
    assert second[0].is_downtime
    assert second[0].start == 0
    assert second[0].duration == 2


def test_disconnected_graph():
    """Независимые компоненты графа не задерживают друг друга."""
    graph = make_graph(
        {"A": 2, "B": 3, "C": 4, "D": 2},
        [("A", "B"), ("C", "D")],
    )
    schedule = ScheduleBuilder().build(graph)

    assert schedule.duration == 6
    assert schedule.executor_count == 2
    assert get_intervals(schedule) == {
        "A": (0, 2),
        "B": (2, 5),
        "C": (0, 4),
        "D": (4, 6),
    }


def test_fractional_durations():
    """Дробные длительности не создают ложную занятость исполнителя."""
    graph = make_graph(
        {"A": 0.1, "B": 0.2, "C": 0.3, "D": 0.4},
        [("A", "B"), ("C", "D")],
    )
    schedule = ScheduleBuilder().build(graph)

    assert schedule.duration == pytest.approx(0.7)
    assert schedule.executor_count == 2
    assert get_intervals(schedule)["D"][0] == pytest.approx(0.3)


@pytest.mark.parametrize(
    "edges",
    [
        [("A", "B"), ("B", "A")],
        [("A", "A")],
        [("A", "B"), ("B", "C"), ("C", "B")],
    ],
)
def test_cycle(edges):
    """Циклический граф не допускает построения расписания."""
    graph = make_graph({"A": 1, "B": 2, "C": 3}, edges)

    with pytest.raises(ValueError) as error:
        ScheduleBuilder().build(graph)

    assert str(error.value) == "В орграфе есть цикл, расписания нет."


def test_task_10():
    """Проверяет граф из десятого задания команды."""
    graph = make_graph(
        dict.fromkeys("ABCDEFGHIJKL", 2),
        [
            ("A", "C"),
            ("A", "J"),
            ("B", "H"),
            ("C", "H"),
            ("F", "K"),
            ("I", "D"),
            ("I", "E"),
            ("K", "G"),
            ("L", "A"),
            ("L", "B"),
            ("L", "I"),
        ],
    )
    schedule = ScheduleBuilder().build(graph)

    assert schedule.duration == 8
    assert schedule.executor_count == 5
    assert get_intervals(schedule) == {
        "F": (0, 2),
        "L": (0, 2),
        "A": (2, 4),
        "B": (2, 4),
        "I": (2, 4),
        "K": (2, 4),
        "C": (4, 6),
        "D": (4, 6),
        "E": (4, 6),
        "G": (4, 6),
        "J": (4, 6),
        "H": (6, 8),
    }

    for executor in range(schedule.executor_count):
        current_time = 0
        for item in schedule.get_schedule_for_executor(executor):
            assert item.start == current_time
            current_time += item.duration
        assert current_time == schedule.duration


def test_graph_is_not_modified():
    """Построение расписания не изменяет исходный граф."""
    graph = make_graph({"A": 2, "B": 3}, [("A", "B")])
    original = graph.copy()

    ScheduleBuilder().build(graph)

    assert nx.utils.graphs_equal(graph, original)
