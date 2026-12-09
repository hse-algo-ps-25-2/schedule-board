"""Стратегия построения расписания методом критического пути."""

from fractions import Fraction

import networkx as nx

from schedule_board.domain.roles import ScheduleBuilder as ScheduleBuilderBase
from schedule_board.domain.schedule import Schedule
from schedule_board.domain.schedule_item import ScheduleItem
from schedule_board.domain.task import Task


def demoucron(matrix: list[list[int]]) -> list[int]:
    """Выполняет топологическую сортировку алгоритмом Демокрона."""
    size = len(matrix)
    degrees = [sum(matrix[i][j] for i in range(size)) for j in range(size)]
    order = []

    while len(order) < size:
        level = [i for i in range(size) if degrees[i] == 0]

        if not level:
            raise ValueError("В орграфе есть цикл, расписания нет.")

        for i in level:
            degrees[i] = -1
            order.append(i)

        for i in level:
            for j in range(size):
                if matrix[i][j]:
                    degrees[j] -= 1

    return order


class ScheduleBuilder(ScheduleBuilderBase):
    """Строит оптимальное расписание методом критического пути."""

    def build(self, graph: nx.DiGraph) -> Schedule:
        """Вычисляет ранние сроки работ и распределяет их по исполнителям."""
        names = list(graph.nodes)
        size = len(names)

        if not names:
            return Schedule(0, 0, [])

        matrix = nx.to_numpy_array(graph, nodelist=names, dtype=int, weight=None).tolist()

        order = demoucron(matrix)
        tasks = [Task(name, graph.nodes[name]["duration"]) for name in names]
        durations = [Fraction(str(task.duration)) for task in tasks]

        starts = [Fraction(0)] * size
        finishes = [Fraction(0)] * size

        for i in order:
            starts[i] = max(
                (finishes[j] for j in range(size) if matrix[j][i]),
                default=Fraction(0),
            )
            finishes[i] = starts[i] + durations[i]

        duration = max(finishes)

        lanes: list[list[ScheduleItem]] = []
        executor_finishes: list[Fraction] = []

        for i in sorted(order, key=lambda i: starts[i]):
            start = starts[i]

            # Ищем первого свободного исполнителя.
            for executor, finish in enumerate(executor_finishes):
                if finish <= start:
                    break
            else:
                executor = len(lanes)
                lanes.append([])
                executor_finishes.append(Fraction(0))

            previous_finish = executor_finishes[executor]

            # Заполняем простой перед очередной работой.
            if previous_finish < start:
                lanes[executor].append(
                    ScheduleItem(
                        None,
                        float(previous_finish),
                        float(start - previous_finish),
                    )
                )

            lanes[executor].append(ScheduleItem(tasks[i], float(start), float(durations[i])))
            executor_finishes[executor] = finishes[i]

        # Дополняем каждую ленту до общей длительности расписания.
        for executor, finish in enumerate(executor_finishes):
            if finish < duration:
                lanes[executor].append(
                    ScheduleItem(
                        None,
                        float(finish),
                        float(duration - finish),
                    )
                )

        return Schedule(float(duration), len(lanes), lanes)
