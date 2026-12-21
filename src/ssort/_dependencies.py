from ssort._builtins import MODULE_BUILTINS
from ssort._graphs import Graph


def module_statements_graph(statements):
    """
    Constructs a graph of the interdependencies in a list of module level
    statements.

    :param statements:
        An ordered list of opaque `Statement` objects from which to construct
        the graph.

    :returns:
        A `Graph` mapping from statements to the set of statements that they
        depend on.
    """
    # A dictionary mapping from names to the statements which bind them.
    scope = {}

    all_requirements = []
    resolved = {}

    for statement in statements:
        for requirement in statement.requirements():
            all_requirements.append(requirement)

            if requirement.name in scope:
                resolved[requirement] = scope[requirement.name]
                continue

            if requirement.name in MODULE_BUILTINS:
                resolved[requirement] = None
                continue

        for name in statement.bindings():
            scope[name] = statement

    # Patch up dependencies that couldn't be resolved immediately.
    for requirement in all_requirements:
        if requirement in resolved:
            continue

        if requirement.name not in scope:
            continue

        resolved[requirement] = scope[requirement.name]

    graph = Graph()
    for statement in statements:
        graph.add_node(statement)

    for statement in statements:
        for requirement in statement.requirements():
            if resolved.get(requirement) is not None:
                graph.add_dependency(statement, resolved[requirement])

    # Make each binding depend on the statements that bound, used or deleted the
    # same name before it, so that they keep seeing the value they saw in the
    # original order.  Names that are neither bound yet nor builtins are left
    # out: they are forward references, and the loop above already puts their
    # binding first.
    scope = {}
    users = {}
    for statement in statements:
        for requirement in statement.requirements():
            if requirement.deferred or (
                requirement.name not in scope
                and requirement.name not in MODULE_BUILTINS
            ):
                continue

            users.setdefault(requirement.name, []).append(statement)

        for name in statement.bindings():
            earlier = users.pop(name, [])
            if name in scope:
                earlier.append(scope[name])
            for dependency in earlier:
                if dependency is not statement:
                    graph.add_dependency(statement, dependency)
            scope[name] = statement

    return graph


def class_statements_initialisation_graph(statements):
    """
    Constructs a graph of the hard dependencies within a list of class level
    statements.  These are dependencies that absolutely cannot be reordered
    without changing the semantics of the script.

    At inititialisation, class level statements can see earlier bindings in the
    class body.

    Note that this isn't a proper scope: variables from the containing scope are
    not shadowed until after a binding is actually made and, obviously from the
    need for a `self` argument, bindings are not captured.

    The following example demonstrates some of this behaviour:

    .. code:: python

        >>> r = 1
        >>> class A:
        ...     a = r
        ...     r = 2
        ...     b = r
        >>> r
        1
        >>> A.a
        1
        >>> A.b
        2

    If a name cannot be resolved at the class level we assume that it is
    resolved at the module level and don't emit any warning.

    :param statements:
        An ordered list of opaque `Statement` objects from which to construct
        the graph.

    :returns:
        A `Graph` mapping from statements to the set of statements that they
        depend on.
    """
    scope = {}

    # Statements that used a name, including in `del`, since it was last bound.
    users = {}

    graph = Graph()

    for statement in statements:
        graph.add_node(statement)

        for requirement in statement.requirements():
            if requirement.deferred:
                continue

            users.setdefault(requirement.name, []).append(statement)

            if requirement.name not in scope:
                continue

            graph.add_dependency(statement, scope[requirement.name])

        for name in statement.bindings():
            # A binding changes what the name refers to from then on, so it has
            # to stay after the statements that bound, used or deleted the name
            # before it.  This keeps `@overload` signatures ahead of their
            # implementation, for example.
            earlier = users.pop(name, [])
            if name in scope:
                earlier.append(scope[name])
            for dependency in earlier:
                if dependency is not statement:
                    graph.add_dependency(statement, dependency)
            scope[name] = statement

    return graph


def class_statements_runtime_graph(statements, *, ignore_public):
    """
    Attempts to construct a graph of the soft, runtime dependencies between the
    methods of a class.

    The graph is inferred by looking for attribute access on the `self` argument
    of methods.

    :param statements:
        An ordered list of opaque `Statement` objects from which to construct
        the graph.
    :param ignore_public:
        If true, the graph will only include references to private attributes,
        i.e attributes prefixed by `_`.  This leaves the sorting of public
        methods, which make up the interface of the class, to the programmer.

    :returns:
        A `Graph` mapping from statements to the set of statements that they
        depend on.
    """
    scope = {}

    graph = Graph()

    for statement in statements:
        graph.add_node(statement)

        for name in statement.bindings():
            scope[name] = statement

    for statement in statements:
        for name in statement.method_requirements():
            if ignore_public and not name.startswith("_"):
                continue
            if name not in scope:
                continue
            graph.add_dependency(statement, scope[name])

    overloads = {}
    for statement in statements:
        for name in statement.bindings():
            if name not in overloads:
                continue
            for overload in overloads[name]:
                for dependency in graph.dependencies[statement]:
                    graph.add_dependency(overload, dependency)
        if statement.is_overload():
            for name in statement.bindings():
                overloads.setdefault(name, []).append(statement)

    return graph
