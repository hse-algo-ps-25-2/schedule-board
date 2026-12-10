"""Тесты уровневой стратегии команды DEKtop"""

from string import ascii_letters

import networkx as nx
import pytest

from schedule_board.controller.role import Role
from schedule_board.controller.scheduling_model import SchedulingModel
from schedule_board.domain.schedule import Schedule
from schedule_board.graph_codec import GraphCodec
from schedule_board.importer import ImplementationImporter
from schedule_board.step_process import execute

from .strategy import LevelScheduleBuilder


def _lane(schedule: Schedule, executor: int) -> list[tuple[str | None, float, float]]:
    """Для каждого участка ленты возвращает имя работы, начало и длительность.

    Простой обозначается ``None`` вместо имени работы.
    """
    return [
        (None if item.is_downtime else item.task_name, item.start, item.duration)
        for item in schedule.get_schedule_for_executor(executor)
    ]


@pytest.mark.parametrize("reverse_insertion", [False, True])
def test_priorities_span_all_components(reverse_insertion):
    """У B и C общий потомок D. Приоритет сначала получает B, потом C."""
    edges = [("B", "D"), ("C", "D"), ("A", "E")]
    graph = nx.DiGraph(reversed(edges) if reverse_insertion else edges)
    graph.add_node("F")
    schedule = LevelScheduleBuilder().build(graph, 2)

    assert schedule.duration == 3
    assert schedule.executor_count == 2
    assert _lane(schedule, 0) == [("A", 0, 1), ("B", 1, 1), ("E", 2, 1)]
    assert _lane(schedule, 1) == [("C", 0, 1), ("F", 1, 1), ("D", 2, 1)]


def test_priorities_follow_successor_order():
    graph = nx.DiGraph([("B", "D"), ("D", "F"), ("A", "C"), ("C", "E")])
    schedule = LevelScheduleBuilder().build(graph, 1)
    expected_order = ("B", "A", "D", "C", "F", "E")

    assert schedule.duration == 6
    assert _lane(schedule, 0) == [(name, time, 1) for time, name in enumerate(expected_order)]


def test_single_job_has_unit_duration():
    graph = nx.DiGraph()
    graph.add_node("A", duration=9)
    schedule = LevelScheduleBuilder().build(graph, 1)

    assert schedule.duration == 1
    assert schedule.executor_count == 1
    assert _lane(schedule, 0) == [("A", 0, 1)]


def test_chain_starts_one_job_per_tick():
    graph = nx.DiGraph([("A", "B"), ("B", "C")])
    schedule = LevelScheduleBuilder().build(graph, 3)

    assert schedule.duration == 3
    assert schedule.executor_count == 3
    assert _lane(schedule, 0) == [("A", 0, 1), ("B", 1, 1), ("C", 2, 1)]
    assert _lane(schedule, 1) == _lane(schedule, 2) == [(None, 0, 3)]


def test_branching_graph_records_initial_idle_time():
    graph = nx.DiGraph([("A", "C"), ("A", "B")])
    schedule = LevelScheduleBuilder().build(graph, 2)

    assert schedule.duration == 2
    assert _lane(schedule, 0) == [("A", 0, 1), ("C", 1, 1)]
    assert _lane(schedule, 1) == [(None, 0, 1), ("B", 1, 1)]


@pytest.mark.parametrize("executor_count", [1, 50])
def test_independent_jobs_run_in_priority_order(executor_count):
    graph = nx.DiGraph()
    graph.add_nodes_from(ascii_letters[:50])
    schedule = LevelScheduleBuilder().build(graph, executor_count)
    names = sorted(graph, reverse=True)

    assert schedule.executor_count == executor_count
    assert schedule.duration == len(graph) // executor_count
    for executor in range(executor_count):
        assert _lane(schedule, executor) == [
            (name, time, 1) for time, name in enumerate(names[executor::executor_count])
        ]


@pytest.mark.parametrize("edges", [[("A", "B"), ("B", "A")], [("A", "A")]])
def test_cycle_in_one_component_prevents_scheduling(edges):
    graph = nx.DiGraph(edges)
    graph.add_edge("C", "D")

    with pytest.raises(ValueError) as error:
        LevelScheduleBuilder().build(graph, 1)
    assert str(error.value) == "В орграфе есть цикл, расписания нет."


@pytest.mark.parametrize("executor_count", [0, 3, True, 1.0])
def test_invalid_executor_count(executor_count):
    graph = nx.DiGraph([("A", "B")])

    with pytest.raises(ValueError, match="Укажите целое число исполнителей"):
        LevelScheduleBuilder().build(graph, executor_count)


def test_step_process_loads_team_and_serializes_schedule():
    assert "DEKtop" in ImplementationImporter().team_names(SchedulingModel.level, Role.strategy)

    graph = nx.MultiDiGraph([("A", "C"), ("A", "C"), ("B", "C")])
    result = execute(
        {
            "operation": "build_schedule",
            "model": "level",
            "team": "DEKtop",
            "graph": GraphCodec().serialize(graph).root,
            "executor_count": 2,
        }
    )

    assert result == {
        "duration": 2,
        "executor_count": 2,
        "lanes": [
            [
                {"task_name": "B", "start": 0, "duration": 1, "is_downtime": False},
                {"task_name": "C", "start": 1, "duration": 1, "is_downtime": False},
            ],
            [
                {"task_name": "A", "start": 0, "duration": 1, "is_downtime": False},
                {"task_name": "downtime", "start": 1, "duration": 1, "is_downtime": True},
            ],
        ],
    }
