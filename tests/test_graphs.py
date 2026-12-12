import itertools
import random

from ssort._graphs import Graph, replace_cycles, topological_sort
from ssort._utils import sort_key_from_iter


def test_topological_sort_chain():
    graph = Graph()

    graph.add_node(1)
    graph.add_node(2)
    graph.add_node(3)
    graph.add_node(4)

    graph.add_dependency(2, 1)
    graph.add_dependency(3, 2)
    graph.add_dependency(4, 3)

    assert topological_sort(graph) == [1, 2, 3, 4]


def test_topological_sort_reversed_chain():
    graph = Graph()

    graph.add_node(1)
    graph.add_node(2)
    graph.add_node(3)
    graph.add_node(4)

    graph.add_dependency(1, 2)
    graph.add_dependency(2, 3)
    graph.add_dependency(3, 4)

    assert topological_sort(graph) == [4, 3, 2, 1]


def test_topological_sort_root():
    graph = Graph()

    graph.add_node(1)
    graph.add_node(2)
    graph.add_node(3)
    graph.add_node(4)

    graph.add_dependency(1, 4)
    graph.add_dependency(2, 4)
    graph.add_dependency(3, 4)

    assert topological_sort(graph) == [4, 1, 2, 3]


def test_topological_sort_tree():
    graph = Graph()

    graph.add_node(1)
    graph.add_node(2)
    graph.add_node(3)
    graph.add_node(4)
    graph.add_node(5)

    graph.add_dependency(3, 2)
    graph.add_dependency(5, 4)
    graph.add_dependency(5, 3)

    assert topological_sort(graph) == [1, 2, 3, 4, 5]


def test_unconnected_stable():
    nodes = list(range(1, 100))
    random.shuffle(nodes)

    graph = Graph()
    for node in nodes:
        graph.add_node(node)

    assert topological_sort(graph) == nodes


def test_random_stable():
    nodes = list(range(100))
    random.shuffle(nodes)

    graph = Graph()

    for node in nodes:
        graph.add_node(node)

    for _ in range(200):
        src_index = random.randrange(1, 100)
        tgt_index = random.randrange(src_index)
        graph.add_dependency(nodes[src_index], nodes[tgt_index])

    assert topological_sort(graph) == nodes


class _Node:
    """A node with a chosen hash, to control its position in a set."""

    def __init__(self, name, hash_value):
        self.name = name
        self.hash_value = hash_value

    def __hash__(self):
        return self.hash_value


def _replace_cycles_and_sort(hash_values):
    a, b, c = (_Node(name, value) for name, value in zip("abc", hash_values))

    graph = Graph()

    graph.add_node(a)
    graph.add_node(b)
    graph.add_node(c)

    # The cycle a -> b -> c -> a shares the edge a -> b with a -> b -> a, so
    # the result depends on which of the two is found first.
    graph.add_dependency(a, b)
    graph.add_dependency(b, c)
    graph.add_dependency(b, a)
    graph.add_dependency(c, a)

    replace_cycles(graph, key=sort_key_from_iter(graph.nodes))
    return tuple(node.name for node in topological_sort(graph))


def test_replace_cycles_independent_of_hashes():
    results = {
        _replace_cycles_and_sort(hash_values)
        for hash_values in itertools.permutations([1, 2, 3])
    }
    assert len(results) == 1
