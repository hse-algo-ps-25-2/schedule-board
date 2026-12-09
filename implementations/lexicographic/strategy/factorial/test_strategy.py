"""Проверка стратегии лексикографической стратегии от factorial."""

import unittest

import networkx as nx

from schedule_board.domain.schedule import Schedule

from .strategy import LexicographicScheduleBuilder


class TestLexicographicScheduleBuilder(unittest.TestCase):
    """Тесты стратегии лексикографической стратегии"""

    def setUp(self):
        self.builder = LexicographicScheduleBuilder()

    def assert_lexicographic_schedule(self, schedule, first_lane, second_lane):
        """Сравнивает построенное расписание с ожидаемым"""
        self.assertIsInstance(schedule, Schedule)
        self.assertEqual(schedule.executor_count, 2)
        self.assertEqual(schedule.duration, len(first_lane))

        expected_lanes = (first_lane, second_lane)

        for executor, expected_lane in enumerate(expected_lanes):
            schedule_lane = schedule.get_schedule_for_executor(executor)
            lane = [
                (None if item.is_downtime else item.task_name, item.start, item.duration)
                for item in schedule_lane
            ]

            self.assertEqual(lane, [(name, start, 1) for start, name in enumerate(expected_lane)])

        self.assertCountEqual(
            [(task.name, task.duration) for task in schedule.tasks],
            [(name, 1) for lane in expected_lanes for name in lane if name is not None],
        )

    def test_empty_graph(self):
        """Для пустого графа обе ленты содержат только завершающий простой"""
        schedule = self.builder.build(nx.DiGraph(), [])

        self.assert_lexicographic_schedule(schedule, [None], [None])

    def test_single_task(self):
        """Единственная работа занимает один такт на первой ленте"""
        graph = nx.DiGraph()
        graph.add_node(
            "A",
        )

        schedule = self.builder.build(graph, [])

        self.assert_lexicographic_schedule(schedule, ["A", None], [None, None])

    def test_four_independent_tasks(self):
        """Четыре независимые работы выполняются попарно в порядке приоритетов"""
        graph = nx.DiGraph()
        graph.add_nodes_from(
            [
                "A",
                "B",
                "C",
                "D",
            ]
        )

        schedule = self.builder.build(graph, [])

        self.assert_lexicographic_schedule(schedule, ["D", "B", None], ["C", "A", None])

    def test_chain(self):
        """Работы в цепи выполняются последовательно одним исполнителем"""
        graph = nx.DiGraph([("C", "B"), ("B", "A")])

        schedule = self.builder.build(graph, [])

        self.assert_lexicographic_schedule(
            schedule, ["C", "B", "A", None], [None, None, None, None]
        )

    def test_waits_for_all_predecessors(self):
        """Работе E предшествуют B и D"""
        graph = nx.DiGraph([("A", "B"), ("A", "C"), ("C", "D"), ("B", "E"), ("D", "E")])

        schedule = self.builder.build(graph, [])

        self.assert_lexicographic_schedule(
            schedule, ["A", "C", "D", "E", None], [None, "B", None, None, None]
        )

    def test_transitive_edges(self):
        """Транзитивные дуги удаляются до вычисления приоритетов"""
        graph_without_transitive_edges = nx.DiGraph(
            [("A", "B"), ("C", "B"), ("E", "B"), ("B", "D")]
        )
        graph = graph_without_transitive_edges.copy()
        graph.add_edge("A", "D")

        transitive_edges = [("A", "D")]

        first_lane = ["E", "A", "B", "D", None]
        second_lane = ["C", None, None, None, None]

        schedule = self.builder.build(graph, transitive_edges)

        self.assert_lexicographic_schedule(schedule, first_lane, second_lane)
        self.assert_lexicographic_schedule(
            self.builder.build(graph_without_transitive_edges, []), first_lane, second_lane
        )
        self.assert_lexicographic_schedule(
            self.builder.build(graph, []),
            ["A", "C", "B", "D", None],
            ["E", None, None, None, None],
        )

    def test_optimal_duration(self):
        """Шесть работ требуют минимум трех тактов"""
        graph = nx.DiGraph([("A", "E"), ("B", "E"), ("E", "F")])
        graph.add_nodes_from(["C", "D"])

        schedule = self.builder.build(graph, [])

        self.assert_lexicographic_schedule(schedule, ["B", "E", "F", None], ["A", "D", "C", None])

    def test_invalid_graph(self):
        """Для построения расписания нужен ориентированный граф"""
        for graph in (nx.Graph(), None):
            with self.subTest(graph=graph):
                with self.assertRaisesRegex(ValueError, "Граф должен быть ориентированным графом."):
                    self.builder.build(graph, [])

    def test_invalid_task_name(self):
        """Имя работы должно быть непустой строкой"""
        for name in ("", 0):
            with self.subTest(name=name):
                graph = nx.DiGraph()
                graph.add_node(name)

                with self.assertRaisesRegex(
                    ValueError, "Имена работ должны быть непустыми строками."
                ):
                    self.builder.build(graph, [])

    def test_invalid_transitive_edges_list(self):
        """Транзитивные дуги передаются списком пар"""
        for transitive_edges in ((), None):
            with self.subTest(transitive_edges=transitive_edges):
                with self.assertRaisesRegex(
                    ValueError, "Список транзитивных дуг должен быть списком пар."
                ):
                    self.builder.build(nx.DiGraph(), transitive_edges)

    def test_invalid_transitive_edge(self):
        """Каждая транзитивная дуга задается кортежем из двух непустых имен работ"""
        graph = nx.DiGraph([("A", "B"), ("B", "C"), ("A", "C")])

        for edge in (["A", "C"], "AC", ("A",), ("A", "C", "B"), ("", "C"), ("A", 0)):
            with self.subTest(edge=edge):
                with self.assertRaisesRegex(
                    ValueError, "Каждая транзитивная дуга должна быть парой непустых имён работ."
                ):
                    self.builder.build(graph, [edge])

    def test_duplicate_transitive_edge(self):
        """В списке транзитивных дуг не должно быть повторов"""
        graph = nx.DiGraph([("A", "B"), ("B", "C"), ("A", "C")])

        with self.assertRaisesRegex(
            ValueError, "Список транзитивных дуг содержит повторяющуюся дугу."
        ):
            self.builder.build(graph, [("A", "C"), ("A", "C")])

    def test_unknown_vertex_in_transitive_edge(self):
        """Оба конца транзитивной дуги должны быть вершинами графа"""
        graph = nx.DiGraph([("A", "B")])

        for edge in (("X", "B"), ("A", "X")):
            with self.subTest(edge=edge):
                with self.assertRaisesRegex(ValueError, "ссылается на вершины вне графа."):
                    self.builder.build(graph, [edge])

    def test_missing_transitive_edge(self):
        """Каждая транзитивная дуга должна присутствовать в графе"""
        graph = nx.DiGraph([("A", "B")])

        with self.assertRaisesRegex(ValueError, "отсутствует в графе."):
            self.builder.build(graph, [("B", "A")])

    def test_loop(self):
        """В графе не должно быть петель"""
        graph = nx.DiGraph([("A", "A")])

        with self.assertRaisesRegex(ValueError, "В графе есть цикл."):
            self.builder.build(graph, [])

    def test_cycle(self):
        """В графе не должно быть циклов"""
        graph = nx.DiGraph([("A", "B"), ("B", "A")])

        for transitive_edges in ([], [("A", "B")]):
            with self.subTest(transitive_edges=transitive_edges):
                with self.assertRaisesRegex(ValueError, "В графе есть цикл."):
                    self.builder.build(graph, transitive_edges)


if __name__ == "__main__":
    unittest.main()
