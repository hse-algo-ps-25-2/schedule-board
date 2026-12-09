import random
from io import BytesIO

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import networkx as nx

from schedule_board.controller.requests.parameters.level_generation_parameters import (
    LevelGenerationParameters,
)
from schedule_board.domain.graph import GeneratedGraph
from schedule_board.domain.roles import GraphGenerator as GraphGeneratorBase


def _job_name(index: int) -> str:
    """Имя работы по номеру вершины: a, b, …, z, aa, …"""
    letters = []
    number = index + 1
    while number:
        number, remainder = divmod(number - 1, 26)
        letters.append(chr(ord("a") + remainder))
    return "".join(reversed(letters))


def _image(graph: nx.DiGraph) -> bytes:
    """Рисует переданный граф и возвращает байты PNG"""
    count = graph.number_of_nodes()
    side = 8 if count <= 12 else 11 if count <= 24 else 14
    figure, axes = plt.subplots(figsize=(side, side))
    if count:
        colors = [graph.nodes[node]["color"] for node in graph]
        nx.draw_networkx(
            graph,
            nx.circular_layout(graph),
            ax=axes,
            node_color=colors,
            edgecolors="#1d1a16",
            node_size=1800 if count <= 12 else 1100 if count <= 24 else 700,
            font_size=14 if count <= 12 else 12,
        )
    axes.set_axis_off()
    buffer = BytesIO()
    figure.savefig(buffer, format="png", bbox_inches="tight", dpi=120)
    plt.close(figure)
    return buffer.getvalue()



_component_colors = [
    "#685180",
    "#D40BB2",
    "#1F2ECE",
    "#47BCFF",
    "#00FFAA",
    "#005A23",
    "#FAFF6A",
    "#E09601",
    "#D45353",
    "#7E8A59",
]


def _would_create_cycle(graph: nx.DiGraph, leaf: str, child: str) -> bool:
    stack = [child]
    seen = {child}
    while stack:
        node = stack.pop()
        if node == leaf:
            return True
        for nxt in graph.successors(node):
            if nxt not in seen:
                seen.add(nxt)
                stack.append(nxt)
    return False
    

def _treesmaker (total: int, parts: int) -> list[int]:
    base = total // parts
    remain = total % parts
    return [base + (1 if i < remain else 0) for i in range(parts)]



class GraphGenerator(GraphGeneratorBase):
    """Генератор графа для уровневой стратегии"""

    def generate(self, parameters: LevelGenerationParameters) -> GeneratedGraph:
        """Возвращает граф и его изображение в формате PNG.

        В ``parameters`` приходят поля этой задачи. ``vertex_count`` — целое число
        вершин от 1 до 50. ``component_count`` — целое число компонентов связности
        от 1 до 10 и не больше числа вершин. ``has_cycle`` — признак цикла.
        ``has_structure_violation`` — признак нарушения структуры обратно
        ориентированного дерева. Имя вершины — латинские буквы, имена одного графа
        различны. Длительность каждой работы равна 1.
        """
        vertex_count = parameters.vertex_count
        component_count = parameters.component_count

        names = [_job_name(i) for i in range(vertex_count)]
        sizes = _treesmaker(vertex_count, component_count)

        components: list[list[str]] = []
        idx = 0
        for size in sizes:
            component = names[idx: idx + size]
            idx += size
            components.append(component)


        graph = nx.DiGraph()
        for component, chosen_color in zip(components, _component_colors):
            for name in component:
                graph.add_node(name, color = chosen_color)


        for component in components:
            for child_idx in range(1, len(component)):
                parent = component[random.randrange(child_idx)]
                graph.add_edge(component[child_idx], parent)


        if parameters.has_cycle:
            self._add_cycle(graph, components)
        elif parameters.has_structure_violation:
            self._add_violation(graph, components)

        return GeneratedGraph(graph, _image(graph))


    @staticmethod
    def _add_cycle (graph: nx.DiGraph, components: list[list[str]]) -> None:
        target_component = next((component for component in components if len(component) >= 2), None)
        if target_component is None:
            return
        
        root = target_component[0]
        child = target_component[random.randrange(1, len(target_component))]
        graph.add_edge(root, child)

    @staticmethod
    def _add_violation (graph: nx.DiGraph, components: list[list[str]]) -> None:
        target_component = next((component for component in components if len(component) >= 2), None)
        if target_component is None:
            return
        
        for parent in target_component:
            for child in target_component:
                if parent == child:
                    continue
                if graph.has_edge(parent, child):
                    continue
                if _would_create_cycle(graph, parent, child):
                    continue
                graph.add_edge(parent, child)
                return

