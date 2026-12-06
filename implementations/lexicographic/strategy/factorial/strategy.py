"""Реализация лексикографической стратегии от factorial."""

import networkx as nx

from schedule_board.domain.roles import (
    LexicographicScheduleBuilder as LexicographicScheduleBuilderBase,
)
from schedule_board.domain.schedule import Schedule
from schedule_board.domain.schedule_item import ScheduleItem
from schedule_board.domain.task import Task


class LexicographicScheduleBuilder(LexicographicScheduleBuilderBase):
    """Стратегия лексикографической стратегии"""

    def build(
        self, graph: nx.DiGraph, transitive_edges: list[tuple[str, str]]
    ) -> Schedule:
        """Возвращает расписание.

        ``transitive_edges`` — пары имён транзитивных дуг, которые передаёт оболочка.
        """
        self._validate_graph(graph, transitive_edges)
        names, adjacency_matrix = self._prepare_adjacency_matrix(graph)
        adjacency_matrix = self._remove_transitive_edges(
            names, adjacency_matrix, transitive_edges
        )
        priorities = self._calculate_priorities(adjacency_matrix)
        return None

    @staticmethod
    def _validate_graph(
        graph: nx.DiGraph,
        transitive_edges: list[tuple[str, str]],
    ) -> None:
        """Проверяет типы и формат параметров."""
        if not isinstance(graph, nx.DiGraph):
            raise ValueError("Граф должен быть ориентированным графом.")
        if not all(isinstance(name, str) and name for name in graph.nodes):
            raise ValueError("Имена работ должны быть непустыми строками.")
        if not isinstance(transitive_edges, list):
            raise ValueError("Список транзитивных дуг должен быть списком пар.")

        seen_edges: set[tuple[str, str]] = set()
        for edge in transitive_edges:
            if (
                not isinstance(edge, tuple)
                or len(edge) != 2
                or not all(isinstance(name, str) and name for name in edge)
            ):
                raise ValueError(
                    "Каждая транзитивная дуга должна быть парой непустых имён работ."
                )

            if edge in seen_edges:
                raise ValueError("Список транзитивных дуг содержит повторяющуюся дугу.")
            seen_edges.add(edge)

        if not nx.is_directed_acyclic_graph(graph):
            raise ValueError("В графе есть цикл.")

    @staticmethod
    def _prepare_adjacency_matrix(
        graph: nx.DiGraph,
    ) -> tuple[list[str], list[list[int]]]:
        """Строит матрицу смежности графа."""
        names = list(graph.nodes)
        # Сортируем имена вершин чтобы в матрице они были сразу в корректном порядке
        # это позволит не учитывать строковые номера при вычислении приоритетов
        names.sort()
        name_indices = {name: index for index, name in enumerate(names)}
        adjacency_matrix = [[0] * len(names) for _ in names]
        for source_name, target_name in graph.edges:
            source_index = name_indices[source_name]
            target_index = name_indices[target_name]
            adjacency_matrix[source_index][target_index] = 1

        return names, adjacency_matrix

    @staticmethod
    def _remove_transitive_edges(
        names: list[str],
        adjacency_matrix: list[list[int]],
        transitive_edges: list[tuple[str, str]],
    ) -> list[list[int]]:
        """Возвращает копию матрицы без указанных транзитивных дуг."""
        name_indices = {name: index for index, name in enumerate(names)}
        result = [row.copy() for row in adjacency_matrix]

        for source_name, target_name in transitive_edges:
            if source_name not in name_indices or target_name not in name_indices:
                raise ValueError(
                    f"Транзитивная дуга «{source_name} → {target_name}» "
                    "ссылается на вершины вне графа."
                )

            source_index = name_indices[source_name]
            target_index = name_indices[target_name]
            if not result[source_index][target_index]:
                raise ValueError(
                    f"Транзитивная дуга «{source_name} → {target_name}» отсутствует в графе."
                )
            result[source_index][target_index] = 0

        return result

    @staticmethod
    def _calculate_priorities(
        adjacency_matrix: list[list[int]],
    ) -> list[int]:
        """Вычисляет приоритеты работ по лексикографической стратегии."""
        node_count = len(adjacency_matrix)
        priorities = [0] * node_count
        assigned_count = 0

        for source_index in range(node_count):
            if not any(adjacency_matrix[source_index]):
                assigned_count += 1
                priorities[source_index] = assigned_count

        while assigned_count < node_count:
            candidates: list[tuple[list[int], int]] = []

            for source_index in range(node_count):
                if priorities[source_index] != 0:
                    continue

                child_priorities = []
                is_ready = True
                for target_index in range(node_count):
                    if not adjacency_matrix[source_index][target_index]:
                        continue
                    if priorities[target_index] == 0:
                        is_ready = False
                        break
                    child_priorities.append(priorities[target_index])

                if not is_ready:
                    continue

                child_priorities.sort(reverse=True)
                candidates.append((child_priorities, source_index))

            if not candidates:
                raise ValueError(
                    "В орграфе есть цикл, невозможно вычислить приоритеты."
                )

            _, selected_index = min(candidates)
            assigned_count += 1
            priorities[selected_index] = assigned_count

        return priorities
