import networkx as nx

from schedule_board.domain.roles import LevelGraphValidator as LevelGraphValidatorBase


class LevelGraphValidator(LevelGraphValidatorBase):
    """Валидатор графа для уровневой стратегии"""

    def component_count(self, graph: nx.DiGraph) -> int:
        """Число деревьев леса, ориентированного к корню"""
        nodes = list(graph.nodes())
        if not nodes:
            return 0
        matrix = self._adjacency_matrix(graph, nodes)
        return len(self._weak_components(matrix))

    def cycle(self, graph: nx.DiGraph) -> list[str]:
        """Имена вершин одного цикла в порядке обхода.

        Пустой список означает, что цикла нет.
        """
        nodes = list(graph.nodes())
        if not nodes:
            return []
        matrix = self._adjacency_matrix(graph, nodes)
        cycle_indices = self._find_cycle(matrix)
        return [nodes[index] for index in cycle_indices]

    def has_structure_violation(self, graph: nx.DiGraph) -> bool:
        """Признак нарушения структуры обратно ориентированного дерева"""
        nodes = list(graph.nodes())
        if not nodes:
            return False
        matrix = self._adjacency_matrix(graph, nodes)
        if self._find_cycle(matrix):
            return True
        for row in matrix:
            if sum(row) > 1:
                return True
        for component in self._weak_components(matrix):
            sinks = [vertex for vertex in component if sum(matrix[vertex]) == 0]
            if len(sinks) != 1:
                return True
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

    def _find_cycle(self, matrix: list[list[int]]) -> list[int]:
        """Один цикл в виде последовательности индексов вершин."""
        size = len(matrix)
        state = [0] * size
        for start in range(size):
            if state[start] != 0:
                continue
            stack = [(start, 0)]
            state[start] = 1
            path = [start]
            while stack:
                vertex, next_neighbour = stack[-1]
                if next_neighbour < size:
                    stack[-1] = (vertex, next_neighbour + 1)
                    neighbour = next_neighbour
                    if matrix[vertex][neighbour]:
                        if state[neighbour] == 1:
                            position = path.index(neighbour)
                            return path[position:] + [neighbour]
                        if state[neighbour] == 0:
                            state[neighbour] = 1
                            path.append(neighbour)
                            stack.append((neighbour, 0))
                else:
                    state[vertex] = 2
                    stack.pop()
                    path.pop()
        return []
