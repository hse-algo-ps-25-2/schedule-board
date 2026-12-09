"""Валидатор метода критического пути"""

from collections import deque

import networkx as nx

from schedule_board.domain.roles import CriticalPathGraphValidator as CriticalPathGraphValidatorBase


def _adjacency_matrix(graph: nx.DiGraph) -> tuple[list[str], list[list[bool]]]:
    """Строка задаёт начало дуги, столбец — её конец."""
    names = list(graph)
    indices = {name: index for index, name in enumerate(names)}
    matrix = [[False] * len(names) for _ in names]
    for source, target in graph.edges():
        matrix[indices[source]][indices[target]] = True
    return names, matrix


def _find_cycle(
    vertex: int, matrix: list[list[bool]], finished: set[int], path: list[int]
) -> list[int]:
    """Ищет цикл обходом в глубину. В path лежит текущая ветвь обхода."""
    path.append(vertex)
    for neighbor, has_edge in enumerate(matrix[vertex]):
        if not has_edge or neighbor in finished:
            continue
        if neighbor in path:
            return path[path.index(neighbor) :] + [neighbor]
        cycle = _find_cycle(neighbor, matrix, finished, path)
        if cycle:
            return cycle
    finished.add(vertex)
    path.pop()
    return []


def _topological_order(matrix: list[list[bool]]) -> list[int]:
    """Алгоритм Кана. Если остался цикл, порядок будет короче числа вершин."""
    indegree = [sum(column) for column in zip(*matrix, strict=True)]
    ready = deque(vertex for vertex, degree in enumerate(indegree) if degree == 0)
    order = []
    while ready:
        vertex = ready.popleft()
        order.append(vertex)
        for neighbor, has_edge in enumerate(matrix[vertex]):
            if has_edge:
                indegree[neighbor] -= 1
                if indegree[neighbor] == 0:
                    ready.append(neighbor)
    return order


class CriticalPathGraphValidator(CriticalPathGraphValidatorBase):
    """Находит компоненты слабой связности, цикл и критический путь в графе работ."""

    def component_count(self, graph: nx.DiGraph) -> int:
        """Считает компоненты обходом в ширину по дугам в обоих направлениях."""
        names, matrix = _adjacency_matrix(graph)
        visited = set()
        count = 0
        for start in range(len(names)):
            if start in visited:
                continue
            count += 1
            visited.add(start)
            queue = deque([start])
            while queue:
                vertex = queue.popleft()
                for neighbor, outgoing in enumerate(matrix[vertex]):
                    if (outgoing or matrix[neighbor][vertex]) and neighbor not in visited:
                        visited.add(neighbor)
                        queue.append(neighbor)
        return count

    def cycle(self, graph: nx.DiGraph) -> list[str]:
        """Возвращает вершины цикла с повтором первой или пустой список."""
        names, matrix = _adjacency_matrix(graph)
        finished = set()
        for start in range(len(names)):
            if start not in finished:
                cycle = _find_cycle(start, matrix, finished, [])
                if cycle:
                    return [names[vertex] for vertex in cycle]
        return []

    def critical_path(self, graph: nx.DiGraph) -> tuple[list[str], float]:
        """Возвращает путь с наибольшей суммой длительностей работ и эту сумму.

        Для пустого графа или графа с циклом возвращает пустой путь и ноль.
        """
        names, matrix = _adjacency_matrix(graph)
        order = _topological_order(matrix)
        if not order or len(order) != len(names):
            return [], 0

        durations = [graph.nodes[name]["duration"] for name in names]
        finish_times = durations.copy()
        predecessors: dict[int, int] = {}
        for vertex in order:
            for successor, has_edge in enumerate(matrix[vertex]):
                if has_edge:
                    finish = finish_times[vertex] + durations[successor]
                    if finish > finish_times[successor]:
                        finish_times[successor] = finish
                        predecessors[successor] = vertex

        last_job = max(order, key=finish_times.__getitem__)
        path = [last_job]
        while path[-1] in predecessors:
            path.append(predecessors[path[-1]])
        return [names[vertex] for vertex in reversed(path)], finish_times[last_job]
