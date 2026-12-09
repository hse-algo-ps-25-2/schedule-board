import networkx as nx

from schedule_board.domain.roles import (
    LexicographicGraphValidator as LexicographicGraphValidatorBase,
)


class LexicographicGraphValidator(LexicographicGraphValidatorBase):
    """Валидатор графа для лексикографической стратегии"""

    def component_count(self, graph: nx.DiGraph) -> int:
        """Число компонентов слабой связности орграфа"""

        components = 0
        unopened_nodes = list(graph.nodes)

        while len(unopened_nodes) != 0:
            opened_nodes = [unopened_nodes.pop(0)]
            components += 1

            while len(opened_nodes) != 0:
                cur_node = opened_nodes.pop(0)

                for neighbour in list(graph.successors(cur_node)) + list(
                    graph.predecessors(cur_node)
                ):
                    if neighbour in unopened_nodes:
                        unopened_nodes.remove(neighbour)
                        opened_nodes.append(neighbour)

        return components

    def cycle(self, graph: nx.DiGraph) -> list[str]:
        """Имена вершин одного цикла в порядке обхода.

        Пустой список означает, что цикла нет.
        """

        unopened_nodes = list(graph.nodes)

        while len(unopened_nodes) != 0:
            opened_nodes = [unopened_nodes.pop(0)]

            while len(opened_nodes) != 0:
                cur_node = opened_nodes[-1]

                for child in graph.successors(cur_node):
                    if child in unopened_nodes:
                        unopened_nodes.remove(child)
                        opened_nodes.append(child)
                        break
                    elif child in opened_nodes:
                        cycle_first_index = opened_nodes.index(child)
                        return opened_nodes[cycle_first_index:] + [child]

                else:
                    opened_nodes.pop()

        return []

    def transitive_edges(self, graph: nx.DiGraph) -> list[tuple[str, str]]:
        """Пары имён транзитивных дуг.

        Пустой перечень означает, что таких дуг нет.
        """

        result = []

        for root in graph.nodes:
            have_single_path = {}
            opened_nodes = [(path_reason, path_reason) for path_reason in graph.successors(root)]

            while len(opened_nodes) != 0:
                cur_node, cur_path = opened_nodes.pop()
                if cur_node == root:
                    continue

                if cur_node in have_single_path:
                    prev_signle_path = have_single_path[cur_node]

                    if prev_signle_path is None or prev_signle_path == cur_path:
                        continue
                    else:
                        cur_path = None
                have_single_path[cur_node] = cur_path

                for child in graph.successors(cur_node):
                    opened_nodes.append((child, cur_path))

            for child in graph.successors(root):
                if child != root and have_single_path[child] is None:
                    result.append((root, child))

        return result
