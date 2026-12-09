"""Построение орграфа с заданными компонентами, циклом и транзитивной дугой."""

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
    """Нумерация латинскими буквами: a, ..., z, aa, ..., ax."""
    letters = []
    number = index + 1
    while number:
        number, remainder = divmod(number - 1, 26)
        letters.append(chr(ord("a") + remainder))
    return "".join(reversed(letters))


def _image(graph: nx.DiGraph) -> bytes:
    """Рисует граф без окна и возвращает PNG, закрывая фигуру даже при ошибке."""
    count = graph.number_of_nodes()
    side = 8 if count <= 12 else 11 if count <= 24 else 14
    figure, axes = plt.subplots(figsize=(side, side))
    try:
        nx.draw_networkx(
            graph,
            nx.circular_layout(graph),
            ax=axes,
            node_color="#d7e9f7",
            edgecolors="#1d4365",
            node_size=1100 if count <= 24 else 650,
            font_size=12 if count <= 24 else 10,
            arrows=True,
            arrowsize=18,
            connectionstyle="arc3,rad=0.08",
        )
        axes.margins(0.18)
        axes.set_axis_off()
        buffer = BytesIO()
        figure.savefig(buffer, format="png", bbox_inches="tight", dpi=120)
        return buffer.getvalue()
    finally:
        plt.close(figure)


class GraphGenerator(GraphGeneratorBase):
    """Детерминированный генератор; конструктор не требует аргументов."""

    def generate(self, parameters: LexicographicGenerationParameters) -> GeneratedGraph:
        """Возвращает граф и PNG в формате оболочки schedule-board.

        Первый компонент содержит n-k+1 вершин, остальные k-1 — одиночные.
        Так компонент из трёх вершин существует всегда, когда это возможно.
        Цикл замыкает цепочку первого компонента; для одиночной вершины — петля.
        Транзитивная дуга соединяет первую и третью вершины цепочки.
        """
        count = parameters.vertex_count
        components = parameters.component_count
        if type(count) is not int or not 1 <= count <= 50:
            raise ValueError("Число вершин должно быть целым числом от 1 до 50.")
        if type(components) is not int or not 1 <= components <= min(10, count):
            raise ValueError("Число компонент должно быть от 1 до min(10, числа вершин).")
        if (
            type(parameters.has_cycle) is not bool
            or type(parameters.has_transitive_edges) is not bool
        ):
            raise ValueError("Признаки цикла и транзитивных дуг должны быть логическими.")

        names = [_job_name(index) for index in range(count)]
        graph = nx.DiGraph()
        graph.add_nodes_from((name, {"duration": 1, "color": "#d7e9f7"}) for name in names)
        main_size = count - components + 1
        graph.add_edges_from((names[index], names[index + 1]) for index in range(main_size - 1))

        if parameters.has_cycle:
            graph.add_edge(names[main_size - 1], names[0])
        if parameters.has_transitive_edges and main_size >= 3:
            graph.add_edge(names[0], names[2])

        return GeneratedGraph(graph, _image(graph))
