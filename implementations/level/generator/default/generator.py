from io import BytesIO

import networkx as nx
from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.figure import Figure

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
    figure = Figure(figsize=(side, side))
    FigureCanvasAgg(figure)
    axes = figure.subplots()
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
    return buffer.getvalue()


class GraphGenerator(GraphGeneratorBase):
    """Генератор графа для уровневой стратегии"""

    def generate(self, parameters: LevelGenerationParameters) -> GeneratedGraph:
        vertex_count = parameters.vertex_count
        component_count = parameters.component_count
        if not 1 <= vertex_count <= 50:
            raise ValueError("Число вершин должно быть от 1 до 50.")
        if not 1 <= component_count <= min(10, vertex_count):
            raise ValueError("Недопустимое число компонентов.")

        # Собираем один связный компонент и нужное число отдельных вершин.
        component_size = vertex_count - component_count + 1
        if parameters.has_structure_violation and not parameters.has_cycle and component_size < 3:
            raise ValueError("Для нарушения структуры без цикла нужны три вершины в компоненте.")

        names = [_job_name(index) for index in range(vertex_count)]
        graph = nx.DiGraph()
        graph.add_nodes_from(names, color="#3d6f9c", duration=1)
        graph.add_edges_from(zip(names[:component_size - 1], names[1:component_size], strict=True))

        if parameters.has_cycle:
            graph.add_edge(names[component_size - 1], names[0])
        if parameters.has_structure_violation and component_size >= 3:
            graph.add_edge(names[0], names[2])

        return GeneratedGraph(graph, _image(graph))
