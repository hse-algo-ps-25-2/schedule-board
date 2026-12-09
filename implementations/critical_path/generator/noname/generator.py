"""Генератор метода критического пути"""
import random
from io import BytesIO

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import networkx as nx

from schedule_board.controller.requests.parameters.critical_path_generation_parameters import (
    CriticalPathGenerationParameters,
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


class GraphGenerator(GraphGeneratorBase):
    """Генератор графа для задачи на метод критического пути"""

    def generate(self, parameters: CriticalPathGenerationParameters) -> GeneratedGraph:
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
        """Генерирует случайный ориентированный граф."""

        graph = nx.DiGraph()
        vertex_count = parameters.vertex_count
        component_count = parameters.component_count

        vertices = [_job_name(i) for i in range(vertex_count)]

        for vertex in vertices:
            graph.add_node(
                vertex,
                color="#3d6f9c",
                duration=random.randint(
                    parameters.min_duration,
                    parameters.max_duration,
                ),
            )

        random.shuffle(vertices)

        components = [[vertices[i]] for i in range(component_count)]

        for vertex in vertices[component_count:]:
            random.choice(components).append(vertex)

        for component in components:
            color = "#{:06x}".format(random.randint(0, 0xFFFFFF))

            for vertex in component:
                graph.nodes[vertex]["color"] = color

            random.shuffle(component)

            for index in range(1, len(component)):
                parent = random.choice(component[:index])
                graph.add_edge(parent, component[index])

            for source_index in range(len(component)):
                for target_index in range(source_index + 1, len(component)):
                    if random.random() < 0.3:
                        graph.add_edge(
                            component[source_index],
                            component[target_index],
                        )

        if parameters.has_cycle:
            component = random.choice(components)

            if len(component) == 1:
                graph.add_edge(component[0], component[0])
            else:
                component = random.choice(components)

                cycle_size = random.randint(2, len(component))
                cycle_vertices = random.sample(component, cycle_size)

                for index in range(cycle_size):
                    source = cycle_vertices[index]
                    target = cycle_vertices[(index + 1) % cycle_size]
                    graph.add_edge(source, target)
        
        return GeneratedGraph(graph, _image(graph))
