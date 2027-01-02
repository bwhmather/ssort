import sys
import textwrap

import pytest

from ssort import ssort

type_parameter_syntax = pytest.mark.skipif(
    sys.version_info < (3, 12),
    reason="type parameter syntax was introduced in python 3.12",
)
template_syntax = pytest.mark.skipif(
    sys.version_info < (3, 14),
    reason="template string syntax was introduced in python 3.14",
)
lazy_import_syntax = pytest.mark.skipif(
    sys.version_info < (3, 15),
    reason="lazy import syntax was introduced in python 3.15",
)
comprehension_unpacking = pytest.mark.skipif(
    sys.version_info < (3, 15),
    reason="unpacking in comprehensions was introduced in python 3.15",
)


def _clean(text):
    return textwrap.dedent(text).strip() + "\n"


def test_empty():
    original = ""
    expected = ""
    actual = ssort(original)
    assert actual == expected


def test_no_trailing_newline():
    original = "a = 1"
    expected = "a = 1\n"
    actual = ssort(original)
    assert actual == expected


def test_trailing_newline():
    original = "b = 2\n"
    expected = "b = 2\n"
    actual = ssort(original)
    assert actual == expected


def test_cycle():
    original = _clean("""
        def a():
            return b()
        def b():
            return c()
        def c():
            return a()
        """)
    expected = _clean("""
        def a():
            return b()
        def b():
            return c()
        def c():
            return a()
        """)
    actual = ssort(original)
    assert actual == expected


def test_cycle_reversed():
    original = _clean("""
        def a():
            return c()
        def b():
            return a()
        def c():
            return b()
        """)
    expected = _clean("""
        def a():
            return c()
        def b():
            return a()
        def c():
            return b()
        """)
    actual = ssort(original)
    assert actual == expected


def test_cycle_with_dependant():
    original = _clean("""
        def c():
            return a()
        def a():
            return b()
        def b():
            return a()
        """)
    expected = _clean("""
        def a():
            return b()
        def c():
            return a()
        def b():
            return a()
        """)
    actual = ssort(original)
    assert actual == expected


def test_depencency_order():
    # TODO We previously tried to reorder dependencies to match the order they
    # were required in.
    original = _clean("""
        def _step2():
            ...
        def _step1():
            ...
        def main():
            _step1()
            _step2()
        """)
    expected = _clean("""
        def _step2():
            ...
        def _step1():
            ...
        def main():
            _step1()
            _step2()
        """)
    actual = ssort(original)
    assert actual == expected


def test_isort_finders():
    original = _clean("""
        class Base:
            pass

        def a():
            pass

        class A(Base):
            def method():
                a()

        class B(Base):
            pass

        def something():
            return [A, B]
        """)
    expected = _clean("""
        class Base:
            pass

        def a():
            pass

        class A(Base):
            def method():
                a()

        class B(Base):
            pass

        def something():
            return [A, B]
        """)
    actual = ssort(original)
    assert actual == expected


def test_single_dispatch():
    original = _clean("""
        import functools

        @functools.singledispatch
        def fun(x):
            ...

        @fun.register(str)
        def _fun_str(x):
            ...

        @fun.register(int)
        def _fun_int(x):
            ...

        if __name__ == "__main__":
            fun()
        """)
    expected = _clean("""
        import functools

        @functools.singledispatch
        def fun(x):
            ...

        @fun.register(str)
        def _fun_str(x):
            ...

        @fun.register(int)
        def _fun_int(x):
            ...

        if __name__ == "__main__":
            fun()
        """)
    actual = ssort(original)
    assert actual == expected


def test_slots():
    original = _clean("""
        class Struct:
            int_attr: int
            __slots__ = ("int_attr", "str_attr")
            str_attr: str
        """)
    expected = _clean("""
        class Struct:
            __slots__ = ("int_attr", "str_attr")
            int_attr: int
            str_attr: str
        """)
    actual = ssort(original)
    assert actual == expected


def test_pretend_dunder_properties():
    original = _clean("""
        class Table:
            column = None
            __tablename__ = "table"
            __slots__ = ("column", "other_column")
            other_column = None
        """)
    expected = _clean("""
        class Table:
            __slots__ = ("column", "other_column")
            column = None
            __tablename__ = "table"
            other_column = None
        """)
    actual = ssort(original)
    assert actual == expected


def test_mixed_runtime_initialisation():
    original = _clean("""
        class Loopy:

            def method(self):
                return self._method()

            attr = method

            def _method(self):
                pass
        """)

    expected = _clean("""
        class Loopy:

            def _method(self):
                pass

            def method(self):
                return self._method()

            attr = method
        """)
    actual = ssort(original)
    assert actual == expected


def test_walrus():
    original = _clean("""
        def fun():
            if (a := nofun()):
                return a
            else:
                return True
        def nofun():
            return False
        """)
    expected = _clean("""
        def nofun():
            return False
        def fun():
            if (a := nofun()):
                return a
            else:
                return True
        """)
    actual = ssort(original)
    assert actual == expected


def test_attribute_assign_class_example():
    original = _clean("""
        import admin
        class TestAdmin(admin.ModelAdmin):
            list_filter = ("foo_method",)
            def foo_method(self, obj):
                return "something"
            foo_method.short_description = "Foo method"
        """)
    expected = _clean("""
        import admin
        class TestAdmin(admin.ModelAdmin):
            list_filter = ("foo_method",)
            def foo_method(self, obj):
                return "something"
            foo_method.short_description = "Foo method"
        """)
    actual = ssort(original)
    assert actual == expected


def test_iter_unpack_in_class():
    original = _clean("""
        class MyClass:
            def method(self):
                a, *b = 1, 2, 3
        """)
    expected = _clean("""
        class MyClass:
            def method(self):
                a, *b = 1, 2, 3
        """)
    actual = ssort(original)
    assert actual == expected


def test_overload_decorator():
    original = _clean("""
        from typing import overload
        def g():
            f(1)
        @overload
        def f(x: int) -> int:
            ...
        @overload
        def f(x: str) -> str:
            ...
        def f(x: int | str) -> int | str:
            print(x)
            return x
        if __name__ == "__main__":
            f(5)
        """)
    expected = _clean("""
        from typing import overload
        @overload
        def f(x: int) -> int:
            ...
        @overload
        def f(x: str) -> str:
            ...
        def f(x: int | str) -> int | str:
            print(x)
            return x
        def g():
            f(1)
        if __name__ == "__main__":
            f(5)
        """)
    actual = ssort(original)
    assert actual == expected


def test_concat():
    original = _clean("""
        def f():
            return l
        l = []
        l += 1
        """)
    expected = _clean("""
        l = []
        l += 1
        def f():
            return l
        """)
    actual = ssort(original)
    assert actual == expected


def test_inner_class():
    original = _clean("""
        class Outer:
            '''
            The outer class.
            '''
            a = 4
            class Inner:
                pass
            __slots__ = ("b",)
        """)
    expected = _clean("""
        class Outer:
            '''
            The outer class.
            '''
            __slots__ = ("b",)
            class Inner:
                pass
            a = 4
        """)
    actual = ssort(original)
    assert actual == expected


def test_inner_class_in_sorted_outer_class():
    original = _clean("""
        class Outer:
            class Inner:
                def public(self):
                    ...
                def __init__(self):
                    ...
        """)
    expected = _clean("""
        class Outer:
            class Inner:
                def __init__(self):
                    ...
                def public(self):
                    ...
        """)
    actual = ssort(original)
    assert actual == expected


def test_inner_class_nested_in_sorted_outer_classes():
    original = _clean("""
        class Outer:
            class Middle:
                class Inner:
                    def public(self):
                        ...
                    def __init__(self):
                        ...
        """)
    expected = _clean("""
        class Outer:
            class Middle:
                class Inner:
                    def __init__(self):
                        ...
                    def public(self):
                        ...
        """)
    actual = ssort(original)
    assert actual == expected


def test_lifecycle_class():
    original = _clean("""
        class Thing:
            def startup(self):
                ...
            def poll(self):
                try:
                    ...
                except:
                    self.shutdown()
            def shutdown(self):
                ...
        """)
    expected = _clean("""
        class Thing:
            def startup(self):
                ...
            def poll(self):
                try:
                    ...
                except:
                    self.shutdown()
            def shutdown(self):
                ...
        """)
    actual = ssort(original)
    assert actual == expected


def test_lifecycle_class_private():
    original = _clean("""
        class Thing:
            def startup(self):
                ...
            def poll(self):
                try:
                    ...
                except:
                    self._shutdown_inner()
            def _shutdown_inner(self):
                ...
            def shutdown(self):
                self._shutdown_inner
        """)
    expected = _clean("""
        class Thing:
            def startup(self):
                ...
            def _shutdown_inner(self):
                ...
            def poll(self):
                try:
                    ...
                except:
                    self._shutdown_inner()
            def shutdown(self):
                self._shutdown_inner
        """)
    actual = ssort(original)
    assert actual == expected


def test_single_comment():
    original = _clean("""
        # This is a file with just a single comment!
        """)
    expected = _clean("""
        # This is a file with just a single comment!
        """)
    actual = ssort(original)
    assert actual == expected


def test_ssort_preserve_crlf_endlines_bytes():
    original = b"a = b\r\nb = 4"
    expected = b"b = 4\r\na = b\r\n"

    actual = ssort(original)
    assert actual == expected


def test_ssort_preserve_crlf_endlines_str():
    original = "a = b\r\nb = 4"
    expected = "b = 4\r\na = b\r\n"

    actual = ssort(original)
    assert actual == expected


def test_ssort_list_comp_conflicts_with_global_scope():
    original = _clean("""
        def f():
            g()
            return [g for g in range(10)]
        def g():
            pass
        """)
    expected = _clean("""
        def g():
            pass
        def f():
            g()
            return [g for g in range(10)]
        """)

    actual = ssort(original)
    assert actual == expected


def test_ssort_set_comp_conflicts_with_global_scope():
    original = _clean("""
        def f():
            g()
            return {g for g in range(10)}
        def g():
            pass
        """)
    expected = _clean("""
        def g():
            pass
        def f():
            g()
            return {g for g in range(10)}
        """)

    actual = ssort(original)
    assert actual == expected


def test_ssort_dict_comp_conflicts_with_global_scope():
    original = _clean("""
        def f():
            g()
            return {g: 1 for g in range(10)}
        def g():
            pass
        """)
    expected = _clean("""
        def g():
            pass
        def f():
            g()
            return {g: 1 for g in range(10)}
        """)

    actual = ssort(original)
    assert actual == expected


def test_ssort_generator_exp_conflicts_with_global_scope():
    original = _clean("""
        def f():
            g()
            return (g for g in range(10))
        def g():
            pass
        """)
    expected = _clean("""
        def g():
            pass
        def f():
            g()
            return (g for g in range(10))
        """)

    actual = ssort(original)
    assert actual == expected


def test_ssort_self_positional_only():
    original = _clean("""
        class C:
            def fun(self, arg, /, notself):
                return notself._notdep()

            def _notdep(self):
                pass
        """)
    expected = _clean("""
        class C:
            def fun(self, arg, /, notself):
                return notself._notdep()

            def _notdep(self):
                pass
        """)

    actual = ssort(original)
    assert actual == expected


def test_shadow_builtin():
    original = _clean("""
        print("Hello, World!")

        def print(message):
            pass
        """)
    expected = original

    actual = ssort(original)
    assert actual == expected


def test_almost_shadow_builtin():
    original = _clean("""
        def print(message):
            pass

        print("Hello, World!")
        """)
    expected = original

    actual = ssort(original)
    assert actual == expected


def test_ignore_wildcard():
    original = _clean("""
        a()
        from b import *
        """)
    expected = original

    actual = ssort(original)
    assert actual == expected


def test_single_line_dummy_function():
    original = "def fun(): ...\n"
    expected = "def fun(): ...\n"

    actual = ssort(original)
    assert actual == expected


def test_single_line_dummy_class():
    original = "class Class: ...\n"
    expected = "class Class: ...\n"

    actual = ssort(original)
    assert actual == expected


@type_parameter_syntax
def test_ssort_type_alias():
    original = _clean("""
        from decimal import Decimal

        roundint(3.14)

        def roundint(n: N) -> int:
            return int(round(n))

        type N = Decimal | float
        """)
    expected = _clean("""
        from decimal import Decimal

        type N = Decimal | float

        def roundint(n: N) -> int:
            return int(round(n))

        roundint(3.14)
        """)
    actual = ssort(original)
    assert actual == expected


@type_parameter_syntax
def test_ssort_generic_function():
    original = _clean("""
        func(4)
        def func[T](a: T) -> T:
            return a
        """)
    expected = _clean("""
        def func[T](a: T) -> T:
            return a
        func(4)
        """)
    actual = ssort(original)
    assert actual == expected


@type_parameter_syntax
def test_ssort_generic_function_inner():
    original = _clean("""
        def func[T](a: T) -> T:
            b: list[T] = [a]
            return b
        """)
    expected = _clean("""
        def func[T](a: T) -> T:
            b: list[T] = [a]
            return b
        """)
    actual = ssort(original)
    assert actual == expected


@type_parameter_syntax
def test_ssort_generic_class():
    original = _clean("""
        obj = ClassA[str]()
        class ClassA[T: (str, bytes)](BaseClass[T]):
            attr1: T
        class BaseClass[T]:
            pass
        """)
    expected = _clean("""
        class BaseClass[T]:
            pass
        class ClassA[T: (str, bytes)](BaseClass[T]):
            attr1: T
        obj = ClassA[str]()
        """)
    actual = ssort(original)
    assert actual == expected


@type_parameter_syntax
def test_ssort_generic_class_method_locals():
    original = _clean("""
        class MyGeneric[T]:
            def __init__(self):
                self.stuff: list[T] = []
        """)
    expected = _clean("""
        class MyGeneric[T]:
            def __init__(self):
                self.stuff: list[T] = []
        """)
    actual = ssort(original)
    assert actual == expected


def test_overload_variants():
    original = _clean("""
        from typing import overload

        def _get_value() -> int:
            return 0

        @overload
        def func(self, first: int, second: int) -> int: ...
        def func(self, both: tuple[int, int]) -> int:
            return _get_value()
        """)
    expected = _clean("""
        from typing import overload

        def _get_value() -> int:
            return 0

        @overload
        def func(self, first: int, second: int) -> int: ...
        def func(self, both: tuple[int, int]) -> int:
            return _get_value()
        """)
    actual = ssort(original)
    assert actual == expected


def test_method_overload_variants():
    original = _clean("""
        from typing import Any, Generic, TypeVar, overload

        T = TypeVar("T")

        class MyClass(Generic[T]):
            def _get_value(self):
                return 0

            @overload
            def __get__(self, instance: None, owner=None) ->  MyClass(Generic[T]): ...
            @overload
            def __get__(self, instance: Any, owner=None) -> T: ...
            def __get__(self, instance, owner=None):
                if instance is None:
                    return self
                return self._get_value()
        """)
    expected = _clean("""
        from typing import Any, Generic, TypeVar, overload

        T = TypeVar("T")

        class MyClass(Generic[T]):
            def _get_value(self):
                return 0

            @overload
            def __get__(self, instance: None, owner=None) ->  MyClass(Generic[T]): ...
            @overload
            def __get__(self, instance: Any, owner=None) -> T: ...
            def __get__(self, instance, owner=None):
                if instance is None:
                    return self
                return self._get_value()
        """)
    actual = ssort(original)
    assert actual == expected


def test_method_overload_variants_qualified():
    original = _clean("""
        from typing import Any, Generic, TypeVar
        import typing

        T = TypeVar("T")

        class MyClass(Generic[T]):
            def _get_value(self):
                return 0

            @typing.overload
            def __get__(self, instance: None, owner=None) -> MyClass(Generic[T]): ...
            @typing.overload
            def __get__(self, instance: Any, owner=None) -> T: ...
            def __get__(self, instance, owner=None):
                if instance is None:
                    return self
                return self._get_value()
        """)
    expected = _clean("""
        from typing import Any, Generic, TypeVar
        import typing

        T = TypeVar("T")

        class MyClass(Generic[T]):
            def _get_value(self):
                return 0

            @typing.overload
            def __get__(self, instance: None, owner=None) -> MyClass(Generic[T]): ...
            @typing.overload
            def __get__(self, instance: Any, owner=None) -> T: ...
            def __get__(self, instance, owner=None):
                if instance is None:
                    return self
                return self._get_value()
        """)
    actual = ssort(original)
    assert actual == expected


def test_method_overload_used_before_definition():
    original = _clean("""
        from typing import overload

        class MyClass:
            def matches(self, value):
                return self._check(value)
            @overload
            def _check(self, value: int) -> int: ...
            @overload
            def _check(self, value: str) -> str: ...
            def _check(self, value):
                return value
        """)
    expected = _clean("""
        from typing import overload

        class MyClass:
            @overload
            def _check(self, value: int) -> int: ...
            @overload
            def _check(self, value: str) -> str: ...
            def _check(self, value):
                return value
            def matches(self, value):
                return self._check(value)
        """)
    actual = ssort(original)
    assert actual == expected


def test_method_overload_cycle():
    original = _clean("""
        from typing import overload

        class MyClass:
            @overload
            def _countdown(self, n: int) -> int: ...
            @overload
            def _countdown(self, n: float) -> float: ...
            def _countdown(self, n):
                return self._step(n) if n > 0 else n
            def _step(self, n):
                return self._countdown(n - 1)
        """)
    expected = _clean("""
        from typing import overload

        class MyClass:
            @overload
            def _countdown(self, n: int) -> int: ...
            @overload
            def _countdown(self, n: float) -> float: ...
            def _countdown(self, n):
                return self._step(n) if n > 0 else n
            def _step(self, n):
                return self._countdown(n - 1)
        """)
    actual = ssort(original)
    assert actual == expected


def test_method_redefinition():
    original = _clean("""
        class MyClass:
            def value(self):
                return self._get()
            def _get(self):
                return 1
            def _get(self):
                return 2
        """)
    expected = _clean("""
        class MyClass:
            def _get(self):
                return 1
            def _get(self):
                return 2
            def value(self):
                return self._get()
        """)
    actual = ssort(original)
    assert actual == expected


def test_class_statement_binding_name_twice():
    original = _clean("""
        class MyClass:
            def value(self):
                return self._x
            _x = _x = 1
        """)
    expected = _clean("""
        class MyClass:
            _x = _x = 1
            def value(self):
                return self._x
        """)
    actual = ssort(original)
    assert actual == expected


def test_class_name_deleted_before_rebinding():
    original = _clean("""
        class MyClass:
            _labels = {"+": "plus"}
            for _key in ("-",):
                _name = _labels.get(_key, "minus")
            del _key, _name
            _name = "operators"
            def name(self):
                return self._name
        """)
    expected = _clean("""
        class MyClass:
            _labels = {"+": "plus"}
            for _key in ("-",):
                _name = _labels.get(_key, "minus")
            del _key, _name
            _name = "operators"
            def name(self):
                return self._name
        """)
    actual = ssort(original)
    assert actual == expected


def test_class_name_used_before_rebinding():
    original = _clean("""
        _limit = 1

        class MyClass:
            for _i in range(2):
                _first = _limit
            _limit = 10
            def first(self):
                return self._first
        """)
    expected = _clean("""
        _limit = 1

        class MyClass:
            for _i in range(2):
                _first = _limit
            _limit = 10
            def first(self):
                return self._first
        """)
    actual = ssort(original)
    assert actual == expected


def test_module_name_used_before_rebinding():
    original = _clean("""
        def load():
            return _read()
        _limit = 1
        _first_limit = _limit
        _limit = 10
        def _read():
            return _limit
        """)
    expected = _clean("""
        _limit = 1
        _first_limit = _limit
        _limit = 10
        def _read():
            return _limit
        def load():
            return _read()
        """)
    actual = ssort(original)
    assert actual == expected


def test_module_name_deleted_before_rebinding():
    original = _clean("""
        def load():
            return _read()
        for _key in ("a", "b"):
            print(_key)
        del _key
        _key = "c"
        def _read():
            return _key
        """)
    expected = _clean("""
        for _key in ("a", "b"):
            print(_key)
        del _key
        _key = "c"
        def _read():
            return _key
        def load():
            return _read()
        """)
    actual = ssort(original)
    assert actual == expected


def test_module_builtin_used_before_rebinding():
    original = _clean("""
        def load():
            return _read()
        _width = max(80, 100)
        max = 120
        def _read():
            return max
        """)
    expected = _clean("""
        _width = max(80, 100)
        max = 120
        def _read():
            return max
        def load():
            return _read()
        """)
    actual = ssort(original)
    assert actual == expected


def test_format_strings():
    original = _clean("""
        def fmt():
            return f"{b}"
        b = 2
        """)
    expected = _clean("""
        b = 2
        def fmt():
            return f"{b}"
        """)
    actual = ssort(original)
    assert actual == expected


@template_syntax
def test_template_strings():
    original = _clean("""
        def fmt():
            return f"{b}"
        b = 2
        """)
    expected = _clean("""
        b = 2
        def fmt():
            return f"{b}"
        """)
    actual = ssort(original)
    assert actual == expected


def test_attribute_docstrings_assign():
    original = _clean('''
        class Example:
            """Class documentation."""

            def method(self):
                return self.value

            value = 1  # Attribute comment.
            # Documentation comment.
            """Attribute documentation."""
            """Additional documentation."""
            other = 2
            """Other documentation."""
        ''')
    expected = _clean('''
        class Example:
            """Class documentation."""

            value = 1  # Attribute comment.
            # Documentation comment.
            """Attribute documentation."""
            """Additional documentation."""
            other = 2
            """Other documentation."""

            def method(self):
                return self.value
        ''')
    actual = ssort(original)
    assert actual == expected
    assert ssort(actual) == actual


def test_attribute_docstrings_annotated_assign():
    original = _clean('''
        class Example:
            """Class documentation."""

            def method(self):
                return self.value

            value: int = 1  # Attribute comment.
            # Documentation comment.
            """Attribute documentation."""
            """Additional documentation."""
            other = 2
            """Other documentation."""
        ''')
    expected = _clean('''
        class Example:
            """Class documentation."""

            value: int = 1  # Attribute comment.
            # Documentation comment.
            """Attribute documentation."""
            """Additional documentation."""
            other = 2
            """Other documentation."""

            def method(self):
                return self.value
        ''')
    actual = ssort(original)
    assert actual == expected
    assert ssort(actual) == actual


def test_attribute_docstrings_annotation_only():
    original = _clean('''
        class Example:
            """Class documentation."""

            def method(self):
                return self.value

            value: int  # Attribute comment.
            # Documentation comment.
            """Attribute documentation."""
            """Additional documentation."""
            other = 2
            """Other documentation."""
        ''')
    expected = _clean('''
        class Example:
            """Class documentation."""

            value: int  # Attribute comment.
            # Documentation comment.
            """Attribute documentation."""
            """Additional documentation."""
            other = 2
            """Other documentation."""

            def method(self):
                return self.value
        ''')
    actual = ssort(original)
    assert actual == expected
    assert ssort(actual) == actual


def test_module_attribute_docstring():
    original = _clean('''
        """Module documentation."""
        print(value)
        value = 1
        """Value documentation."""
        """Additional documentation."""
        ''')
    expected = _clean('''
        """Module documentation."""
        value = 1
        """Value documentation."""
        """Additional documentation."""
        print(value)
        ''')
    actual = ssort(original)
    assert actual == expected
    assert ssort(actual) == actual


@type_parameter_syntax
def test_type_alias_docstring():
    original = _clean('''
        def identity(value: Value) -> Value:
            return value
        type Value = int | float
        """Value documentation."""
        ''')
    expected = _clean('''
        type Value = int | float
        """Value documentation."""
        def identity(value: Value) -> Value:
            return value
        ''')
    actual = ssort(original)
    assert actual == expected
    assert ssort(actual) == actual


def test_module_attribute_docstring_on_same_line():
    original = 'print(value); value = 1; "Value documentation."\n'
    expected = 'value = 1\n"Value documentation."\nprint(value)\n'
    actual = ssort(original)
    assert actual == expected
    assert ssort(actual) == actual


def test_class_attribute_docstring_on_same_line():
    original = 'class Example: value = 1; "Value documentation."; other = 2\n'
    expected = 'class Example: value = 1; "Value documentation."; other = 2\n'
    actual = ssort(original)
    assert actual == expected
    assert ssort(actual) == actual


def test_class_attribute_docstring_on_same_line_reordered():
    original = (
        'class Example:\n    value = 1; "Documentation."; __slots__ = ()\n'
    )
    expected = (
        "class Example:\n    __slots__ = ()\n    value = 1\n"
        '    "Documentation."\n'
    )
    actual = ssort(original)
    assert actual == expected
    assert ssort(actual) == actual


def test_nested_class_attribute_docstring():
    original = _clean('''
        class Outer:
            class Inner:
                def method(self):
                    return self.value
                value = 1
                """Value documentation."""
        ''')
    expected = _clean('''
        class Outer:
            class Inner:
                value = 1
                """Value documentation."""
                def method(self):
                    return self.value
        ''')
    actual = ssort(original)
    assert actual == expected


@comprehension_unpacking
def test_list_comp_unpack():
    original = _clean("""
        merged = [*_load(name) for name in NAMES]
        def _load(name):
            return [name]
        NAMES = ["a", "b"]
        """)
    expected = _clean("""
        def _load(name):
            return [name]
        NAMES = ["a", "b"]
        merged = [*_load(name) for name in NAMES]
        """)
    actual = ssort(original)
    assert actual == expected


@comprehension_unpacking
def test_set_comp_unpack():
    original = _clean("""
        merged = {*_load(name) for name in NAMES}
        def _load(name):
            return {name}
        NAMES = ["a", "b"]
        """)
    expected = _clean("""
        def _load(name):
            return {name}
        NAMES = ["a", "b"]
        merged = {*_load(name) for name in NAMES}
        """)
    actual = ssort(original)
    assert actual == expected


@comprehension_unpacking
def test_generator_exp_unpack():
    original = _clean("""
        merged = list(*_load(name) for name in NAMES)
        def _load(name):
            return [name]
        NAMES = ["a", "b"]
        """)
    expected = _clean("""
        def _load(name):
            return [name]
        NAMES = ["a", "b"]
        merged = list(*_load(name) for name in NAMES)
        """)
    actual = ssort(original)
    assert actual == expected


@comprehension_unpacking
def test_dict_comp_unpack():
    original = _clean("""
        merged = {**_load(name) for name in NAMES}
        def _load(name):
            return {name: name}
        NAMES = ["a", "b"]
        """)
    expected = _clean("""
        def _load(name):
            return {name: name}
        NAMES = ["a", "b"]
        merged = {**_load(name) for name in NAMES}
        """)
    actual = ssort(original)
    assert actual == expected


@lazy_import_syntax
def test_lazy_import():
    original = _clean("""
        mod.func()
        lazy import mod
        """)
    expected = _clean("""
        lazy import mod
        mod.func()
        """)
    actual = ssort(original)
    assert actual == expected


@lazy_import_syntax
def test_lazy_import_from():
    original = _clean("""
        func()
        lazy from mod import func
        """)
    expected = _clean("""
        lazy from mod import func
        func()
        """)
    actual = ssort(original)
    assert actual == expected


def test_indented_trailing_comment_stays_in_function():
    original = _clean("""
        def func_b(self):
            func_a()

            # do x

        def func_a(self):
            print("func_a")
    """)
    actual = ssort(original)
    assert actual.index("def func_a") < actual.index("def func_b")
    assert actual.endswith("    func_a()\n\n    # do x\n")


def test_shebang_stays_first_line():
    original = _clean("""
        #!/usr/bin/env python

        main()

        def main():
            pass
        """)
    expected = _clean("""
        #!/usr/bin/env python

        def main():
            pass

        main()
        """)
    actual = ssort(original)
    assert actual == expected


def test_encoding_comment_stays_in_first_two_lines():
    original = _clean("""
        # -*- coding: latin-1 -*-
        main()

        def main():
            pass
        """)
    expected = _clean("""
        # -*- coding: latin-1 -*-

        def main():
            pass
        main()
        """)
    actual = ssort(original)
    assert actual == expected


def test_shebang_and_encoding_comment_stay_first():
    original = _clean("""
        #!/usr/bin/env python
        # -*- coding: latin-1 -*-
        main()

        def main():
            pass
        """)
    expected = _clean("""
        #!/usr/bin/env python
        # -*- coding: latin-1 -*-

        def main():
            pass
        main()
        """)
    actual = ssort(original)
    assert actual == expected


def test_encoding_comment_on_second_line_after_other_comment():
    original = _clean("""
        # Script header
        # vim: set fileencoding=latin-1 :
        main()

        def main():
            pass
        """)
    expected = _clean("""
        # Script header
        # vim: set fileencoding=latin-1 :

        def main():
            pass
        main()
        """)
    actual = ssort(original)
    assert actual == expected


def test_shebang_stays_first_line_with_crlf_and_bytes():
    original = (
        b"#!/usr/bin/env python\r\n"
        b"# -*- coding: latin-1 -*-\r\n"
        b"main()\r\n"
        b"\r\n"
        b"def main():\r\n"
        b'    return "\xe9"\r\n'
    )
    expected = (
        b"#!/usr/bin/env python\r\n"
        b"# -*- coding: latin-1 -*-\r\n"
        b"\r\n"
        b"def main():\r\n"
        b'    return "\xe9"\r\n'
        b"main()\r\n"
    )
    actual = ssort(original)
    assert actual == expected


def test_class_def_metaclass_stays_after_definition():
    original = _clean("""
        def make_cls():
            return MyClass

        class MyMeta(type):
            pass

        class MyClass(metaclass=MyMeta):
            pass
        """)
    expected = "\n" + _clean("""
        class MyMeta(type):
            pass

        class MyClass(metaclass=MyMeta):
            pass
        def make_cls():
            return MyClass
        """)
    actual = ssort(original)
    assert actual == expected


def test_class_def_keyword_arg_stays_after_definition_in_class():
    original = _clean("""
        class Base:
            def __init_subclass__(cls, **kwargs):
                cls.value = kwargs["value"]

        class Outer:
            VALUE = 42

            class Child(Base, value=VALUE):
                pass
        """)
    actual = ssort(original)
    assert actual == original


def test_class_def_kwargs_unpacking_stays_after_definition():
    original = _clean("""
        def make_cls():
            return Child

        class Base:
            pass

        KW = {}

        class Child(Base, **KW):
            pass
        """)
    expected = "\n" + _clean("""
        class Base:
            pass

        KW = {}

        class Child(Base, **KW):
            pass
        def make_cls():
            return Child
        """)
    actual = ssort(original)
    assert actual == expected
