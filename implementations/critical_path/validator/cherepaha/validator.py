"""Валидатор метода критического пути"""

import networkx as nx

from schedule_board.domain.roles import CriticalPathGraphValidator as CriticalPathGraphValidatorBase


class CriticalPathGraphValidator(CriticalPathGraphValidatorBase):
    """Находит компоненты слабой связности, цикл и критический путь в графе работ."""

    def component_count(self, graph: nx.DiGraph) -> int:
        """Возвращает число компонент слабой связности."""
        return nx.number_weakly_connected_components(graph)

    def cycle(self, graph: nx.DiGraph) -> list[str]:
        """Возвращает вершины цикла с повтором первой или пустой список."""
        try:
            edges = nx.find_cycle(graph)
        except nx.NetworkXNoCycle:
            return []
        return [edges[0][0]] + [target for _, target in edges]

    def critical_path(self, graph: nx.DiGraph) -> tuple[list[str], float]:
        """Возвращает путь с наибольшей суммой длительностей работ и эту сумму.

        Для пустого графа или графа с циклом возвращает пустой путь и ноль.
        """
        try:
            order = list(nx.topological_sort(graph))
        except nx.NetworkXUnfeasible:
            return [], 0
        if not order:
            return [], 0

        # К моменту обработки работы уже известны сроки окончания всех предшественников.
        finish_times: dict[str, float] = {}
        predecessors: dict[str, str] = {}
        for job_name in order:
            predecessor = max(graph.predecessors(job_name), key=finish_times.get, default=None)
            start = 0
            if predecessor is not None:
                predecessors[job_name] = predecessor
                start = finish_times[predecessor]
            finish_times[job_name] = start + graph.nodes[job_name]["duration"]

        last_job = max(order, key=finish_times.get)
        path = [last_job]
        while path[-1] in predecessors:
            path.append(predecessors[path[-1]])
        path.reverse()
        return path, finish_times[last_job]
