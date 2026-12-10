"""Уровневая стратегия"""

from collections import deque
from heapq import heapify, heappop, heappush

import networkx as nx

from schedule_board.domain.roles import LevelScheduleBuilder as LevelScheduleBuilderBase
from schedule_board.domain.schedule import Schedule
from schedule_board.domain.schedule_item import ScheduleItem
from schedule_board.domain.task import Task


class LevelScheduleBuilder(LevelScheduleBuilderBase):
    """Распределяет работы по исполнителям. Каждая работа занимает один такт."""

    def build(self, graph: nx.DiGraph, executor_count: int) -> Schedule:
        """Возвращает расписание с лентой для каждого исполнителя.

        Исполнителей должно быть от одного до числа работ в графе.
        Если в графе есть цикл, выбрасывает ``ValueError``.
        """
        if not nx.is_directed_acyclic_graph(graph):
            raise ValueError("В орграфе есть цикл, расписания нет.")
        if (
            isinstance(executor_count, bool)
            or not isinstance(executor_count, int)
            or not 1 <= executor_count <= len(graph)
        ):
            raise ValueError("Укажите целое число исполнителей от 1 до количества работ.")

        priorities = _priorities(graph)
        remaining_predecessors = {name: len(graph.pred[name]) for name in graph}
        # heapq берёт наименьший ключ, поэтому меняем знак приоритета.
        ready_jobs = [
            (-priorities[name], name)
            for name, count in remaining_predecessors.items()
            if count == 0
        ]
        heapify(ready_jobs)

        lanes: list[list[ScheduleItem]] = [[] for _ in range(executor_count)]
        lane_ends = [0] * executor_count
        tick = 0
        while ready_jobs:
            # Работы, которые станут готовы в этом такте, можно начать со следующего.
            job_count = min(executor_count, len(ready_jobs))
            jobs_this_tick = [heappop(ready_jobs)[1] for _ in range(job_count)]
            for executor, job_name in enumerate(jobs_this_tick):
                lane = lanes[executor]
                lane_end = lane_ends[executor]
                if lane_end < tick:
                    lane.append(ScheduleItem(None, lane_end, tick - lane_end))
                lane.append(ScheduleItem(Task(job_name, 1), tick, 1))
                lane_ends[executor] = tick + 1

                for successor in graph.successors(job_name):
                    remaining_predecessors[successor] -= 1
                    if remaining_predecessors[successor] == 0:
                        heappush(ready_jobs, (-priorities[successor], successor))
            tick += 1

        for lane, lane_end in zip(lanes, lane_ends, strict=True):
            if lane_end < tick:
                lane.append(ScheduleItem(None, lane_end, tick - lane_end))

        return Schedule(tick, executor_count, lanes)


def _priorities(graph: nx.DiGraph) -> dict[str, int]:
    """Назначает приоритеты всему лесу, начиная со стоков.

    Стоки получают приоритеты по имени. Затем берём из очереди вершину
    с наименьшим приоритетом и по имени нумеруем её предшественников без номера.
    """
    sinks = sorted(name for name, degree in graph.out_degree() if degree == 0)
    priorities = {name: priority for priority, name in enumerate(sinks, start=1)}
    queue = deque(sinks)

    while queue:
        successor = queue.popleft()
        for predecessor in sorted(graph.predecessors(successor)):
            if predecessor in priorities:
                continue
            priorities[predecessor] = len(priorities) + 1
            queue.append(predecessor)

    return priorities
