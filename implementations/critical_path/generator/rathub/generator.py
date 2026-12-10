"""Генератор команды rathub для задачи на метод критического пути."""

from io import BytesIO
from itertools import pairwise
from random import randint, sample

import networkx as nx
from matplotlib.axes import Axes
from matplotlib.colors import TABLEAU_COLORS, to_rgb
from matplotlib.figure import Figure

from schedule_board.controller.requests.parameters.critical_path_generation_parameters import (
    CriticalPathGenerationParameters,
)
from schedule_board.controller.requests.parameters.generation_parameters import (
    GenerationParameters,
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
    """Размещает компоненты по рядам в зависимости от размеров и возвращает PNG."""
    interval = 0.28
    margin = 0.25
    component_areas = []
    for component_nodes in nx.weakly_connected_components(graph):
        vertex_count = len(component_nodes)
        side_length = max(0.155 * vertex_count, min(3.0, 1.15 + 0.38 * vertex_count))
        component_areas.append((graph.subgraph(component_nodes), side_length))

    side_lengths = [side_length for _, side_length in component_areas]
    single_row_width = sum(side_lengths) + interval * (len(side_lengths) - 1)
    max_row_width = max(12.0, (single_row_width + max(side_lengths, default=0.0)) / 2)
    rows: list[list[tuple[nx.DiGraph, float]]] = [[]]
    row_width = 0.0

    for component, side_length in component_areas:
        if row_width + side_length > max_row_width:
            rows.append([])
            row_width = 0.0
        rows[-1].append((component, side_length))
        row_width += side_length + interval

    row_widths = [
        sum(side_length for _, side_length in row) + interval * (len(row) - 1) for row in rows
    ]
    row_heights = [max((side_length for _, side_length in row), default=0.0) for row in rows]
    canvas_width = max(2.0, max(row_widths) + 2 * margin)
    canvas_height = max(2.0, sum(row_heights) + interval * (len(rows) - 1) + 2 * margin)
    canvas = Figure(figsize=(canvas_width, canvas_height), facecolor="white")

    row_top = canvas_height - margin
    for row, row_width, row_height in zip(rows, row_widths, row_heights, strict=True):
        component_left = (canvas_width - row_width) / 2
        for component, side_length in row:
            component_bottom = row_top - (row_height + side_length) / 2
            component_axes = canvas.add_axes(
                (
                    component_left / canvas_width,
                    component_bottom / canvas_height,
                    side_length / canvas_width,
                    side_length / canvas_height,
                )
            )
            _draw_component(component_axes, component)
            component_left += side_length + interval
        row_top -= row_height + interval

    with BytesIO() as png_buffer:
        canvas.savefig(png_buffer, format="png", dpi=135)
        return png_buffer.getvalue()


def _draw_component(axes: Axes, graph: nx.DiGraph) -> None:
    """Отрисовка одной компоненты с именами работ."""
    component_color = graph.nodes[next(iter(graph))]["color"]
    red, green, blue = to_rgb(component_color)
    vertex_fill = (0.81 + 0.19 * red, 0.81 + 0.19 * green, 0.81 + 0.19 * blue)
    work_names = sorted(graph, key=lambda name: (len(name), name))
    ordered_vertices = nx.empty_graph(work_names)
    vertex_positions = nx.circular_layout(ordered_vertices)
    vertex_area = 500
    nx.draw_networkx_edges(
        graph,
        vertex_positions,
        ax=axes,
        node_size=vertex_area,
        edge_color="#53687e",
        width=1.2,
        arrowsize=12,
        connectionstyle="arc3,rad=0.12",
    )
    nx.draw_networkx_nodes(
        graph,
        vertex_positions,
        ax=axes,
        node_size=vertex_area,
        node_color=[vertex_fill],
        edgecolors=component_color,
        linewidths=1.6,
    )
    nx.draw_networkx_labels(
        graph,
        vertex_positions,
        ax=axes,
        font_size=10,
        font_weight="bold",
        font_color="#17263c",
    )
    axes.set(xlim=(-1.28, 1.28), ylim=(-1.28, 1.28))
    axes.set_aspect("equal", adjustable="box")
    axes.set_axis_off()


class GraphGenerator(GraphGeneratorBase):
    """Генератор графа для задачи на метод критического пути"""

    def generate(self, parameters: GenerationParameters) -> GeneratedGraph:
        """Возвращает граф и его изображение в формате PNG.

        В ``parameters`` приходят поля этой задачи. ``vertex_count`` — целое число
        вершин от 1 до 50. ``component_count`` — целое число компонентов связности
        от 1 до 10 и не больше числа вершин. ``has_cycle`` — признак цикла.
        ``min_duration`` и ``max_duration`` — целые границы длительности работы
        от 1 до 20, минимум не превосходит максимум. Имя вершины — одна латинская
        буква или последовательность латинских букв; имена одного графа различны.
        Длительность каждой работы генератор записывает в атрибут вершины
        ``duration``. Значение лежит внутри переданных границ.
        """
        if not isinstance(parameters, CriticalPathGenerationParameters):
            raise TypeError("Нужны параметры генерации для метода критического пути.")

        graph = nx.DiGraph()
        for vertex_index in range(parameters.vertex_count):
            work_name = _job_name(vertex_index)
            graph.add_node(
                work_name, duration=randint(parameters.min_duration, parameters.max_duration)
            )

        work_names = list(graph)
        cut_positions = sorted(sample(range(1, len(work_names)), parameters.component_count - 1))
        slice_bounds = [0, *cut_positions, len(work_names)]
        component_names = [
            work_names[slice_start:slice_end] for slice_start, slice_end in pairwise(slice_bounds)
        ]
        component_palette = tuple(TABLEAU_COLORS.values())
        for component_index, work_group in enumerate(component_names):
            for work_name in work_group:
                graph.nodes[work_name]["color"] = component_palette[component_index]
            graph.add_edges_from(pairwise(work_group))

        if parameters.has_cycle:
            cycle_group = max(component_names, key=len)
            graph.add_edge(cycle_group[-1], cycle_group[0])

        return GeneratedGraph(graph, _image(graph))
