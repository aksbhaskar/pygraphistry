from unittest.mock import patch

import pytest

from graphistry.layout.graph import Edge, Graph, GraphBase, Vertex
from graphistry.layout.utils import Poset


def test_tree_construction_skips_component_set_comparisons():
    nodes = {i: Vertex(i) for i in range(63)}
    edges = [Edge(nodes[(i - 1) // 2], nodes[i]) for i in range(1, len(nodes))]
    with patch.object(Poset, "__eq__", side_effect=AssertionError("compared component sets")), \
            patch.object(Poset, "__ne__", side_effect=AssertionError("compared component sets")):
        graph = Graph(nodes.values(), edges)
    assert list(graph.vertices()) == list(nodes.values())
    assert set(graph.edges()) == set(edges)


def test_component_and_vertex_order_follow_merge_direction():
    a, b, c, d, e, f, g = [Vertex(i) for i in range(7)]
    edges = [Edge(b, a), Edge(g, f), Edge(e, d), Edge(e, b), Edge(a, d), Edge(d, e), Edge(b, a), Edge(d, d)]
    graph = Graph([a, b, c, d, e, f, g], edges, directed=False)
    assert [list(component.verticesPoset) for component in graph.components] == [[c], [e, d, b, a], [g, f]]
    assert set(graph.edges()) == set(edges)
    assert graph.components[1].loops == {edges[-1]}
    for component in graph.components:
        assert not component.directed
        assert all(v.component is component for v in component.verticesPoset)


def test_repeated_vertex_and_distinct_vertices_with_equal_data():
    a, b = Vertex("same"), Vertex("same")
    graph = Graph([a, b, a])
    assert list(graph.vertices()) == [a, b, a]
    assert len(graph.components) == 3


def test_custom_vertex_equality_keeps_equivalent_components_separate():
    class LabelVertex(Vertex):
        def __hash__(self):
            return hash(self.data)

        def __eq__(self, other):
            return isinstance(other, LabelVertex) and self.data == other.data

    a, b = LabelVertex("same"), LabelVertex("same")
    graph = Graph([a, b], [Edge(a, b)])
    assert len(graph.components) == 2
    assert graph.components[0].verticesPoset[0] is a
    assert graph.components[1].verticesPoset[0] is b


def test_endpoint_must_belong_to_input_even_if_it_points_to_a_live_component():
    a, b, outsider = Vertex("a"), Vertex("b"), Vertex("b")

    def edges():
        outsider.component = b.component
        yield Edge(a, outsider)

    with pytest.raises(AssertionError):
        Graph([a, b], edges())


def test_direct_component_check_accepts_equivalent_sets():
    a, b, c = Vertex("a"), Vertex("b"), Vertex("c")
    a.component = b.component = Poset([a, b, c])
    c.component = a.component.copy()
    graph = GraphBase([a, b, c], [Edge(a, b)])
    assert all(v.component is graph for v in (a, b, c))
