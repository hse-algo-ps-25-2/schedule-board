from io import BytesIO

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import networkx as nx

from schedule_board.controller.requests.parameters.lexicographic_generation_parameters import (
    LexicographicGenerationParameters,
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


class GraphGenerator(GraphGeneratorBase):
    """Генератор графа для лексикографической стратегии"""

    def generate(self, parameters: LexicographicGenerationParameters) -> GeneratedGraph:
        """Возвращает граф и его изображение в формате PNG."""
        vertex_count = parameters.vertex_count
        component_count = parameters.component_count

        all_names = [_job_name(index) for index in range(vertex_count)]
        graph = nx.DiGraph()
        for name in all_names:
            graph.add_node(name, color="#3d6f9c")

        main_size = vertex_count - (component_count - 1)
        main_names = all_names[:main_size]

        for source, target in zip(main_names, main_names[1:]):
            graph.add_edge(source, target)

        if parameters.has_transitive_edges and main_size >= 3:
            graph.add_edge(main_names[0], main_names[2])

        if parameters.has_cycle:
            graph.add_edge(main_names[-1], main_names[0])

        return GeneratedGraph(graph, _image(graph))