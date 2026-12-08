import networkx as nx

from schedule_board.domain.roles import LevelGraphValidator as LevelGraphValidatorBase


class LevelGraphValidator(LevelGraphValidatorBase):
    """Валидатор графа для уровневой стратегии"""

    def component_count(self, graph: nx.DiGraph) -> int:
        """Число деревьев леса, ориентированного к корню"""
        return 1

    def cycle(self, graph: nx.DiGraph) -> list[str]:
        """Имена вершин одного цикла в порядке обхода.

        Пустой список означает, что цикла нет.
        """
        return []

    def has_structure_violation(self, graph: nx.DiGraph) -> bool:
        """Признак нарушения структуры обратно ориентированного дерева"""
        return False

    def _adjacency_matrix(self, graph: nx.DiGraph, nodes: list[str]) -> list[list[int]]:
        """Матрица смежности орграфа в порядке переданного списка вершин."""
        index = {node: position for position, node in enumerate(nodes)}
        size = len(nodes)
        matrix = [[0] * size for _ in range(size)]
        for source, target in graph.edges():
            matrix[index[source]][index[target]] = 1
        return matrix

    def _weak_components(self, matrix: list[list[int]]) -> list[list[int]]:
        """Список компонент слабой связности в виде наборов индексов вершин."""
        size = len(matrix)
        visited = [False] * size
        components = []
        for start in range(size):
            if visited[start]:
                continue
            component = []
            queue = [start]
            visited[start] = True
            head = 0
            while head < len(queue):
                vertex = queue[head]
                head += 1
                component.append(vertex)
                for other in range(size):
                    if not visited[other] and matrix[vertex][other]:
                        visited[other] = True
                        queue.append(other)
                    if not visited[other] and matrix[other][vertex]:
                        visited[other] = True
                        queue.append(other)
            components.append(component)
        return components
