from __future__ import annotations

import functools
import io
import re
import shlex
import sys
import tokenize
from typing import Any, Callable, Generic, TypeVar

from ssort._exceptions import UnknownEncodingError


def sort_key_from_iter(values):
    index = {statement: index for index, statement in enumerate(values)}
    key = lambda value: index[value]
    return key


_T = TypeVar("_T")


class _SingleDispatch(Generic[_T]):
    """A more performant implementation of functools.singledispatch."""

    def __init__(self, function: Callable[..., _T]) -> None:
        functools.update_wrapper(self, function)
        self._function: Callable[..., _T] = function
        self._functions: dict[type[Any], Callable[..., _T]] = {}

    def register(
        self, cls: type[Any]
    ) -> Callable[[Callable[..., _T]], Callable[..., _T]]:
        def decorator(function: Callable[..., _T]) -> Callable[..., _T]:
            self._functions[cls] = function
            return function

        return decorator

    def __call__(self, arg: Any, *args: Any) -> _T:
        return self._functions.get(type(arg), self._function)(arg, *args)


single_dispatch = _SingleDispatch


def cached_method(function: Callable[[Any], _T]) -> Callable[[Any], _T]:
    cached_attribute_name = f"_{function.__name__}_cache"

    @functools.wraps(function)
    def wrapper(self) -> _T:
        try:
            return getattr(self, cached_attribute_name)
        except AttributeError:
            value = function(self)
            setattr(self, cached_attribute_name, value)
            return value

    return wrapper


def escape_path(path):
    """
    Takes a `pathlib.Path` object and returns a string representation that can
    be safely copied into the system shell.
    """
    if sys.platform == "win32":
        text = str(path)
        if re.fullmatch(r"[\w.\\:/-]+", text):
            return text

        # Double trailing backslashes before the closing quote, e.g. for a
        # UNC share root. Windows file names cannot contain double quotes.
        trailing = text[len(text.rstrip("\\")) :]
        return f'"{text}{trailing}"'
    else:
        return shlex.quote(str(path))


def detect_encoding(bytestring):
    """
    Detect the encoding of a python source file based on "coding" comments, as
    defined in [PEP 263](https://www.python.org/dev/peps/pep-0263/).
    """
    try:
        encoding, _ = tokenize.detect_encoding(io.BytesIO(bytestring).readline)
    except SyntaxError as exc:
        raise UnknownEncodingError(
            exc.msg, encoding=re.match("unknown encoding: (.*)", exc.msg)[1]
        ) from exc
    return encoding


_ENCODING_COMMENT_RE = re.compile(
    r"[ \t\f]*#.*?coding[:=][ \t]*[-\w.]+", re.ASCII
)
_BLANK_OR_COMMENT_RE = re.compile(r"[ \t\f]*(#|$)")


def detect_header(text):
    """
    Returns the leading lines of a python source file that must stay where they
    are: a shebang on the first line and an encoding declaration (see
    [PEP 263](https://www.python.org/dev/peps/pep-0263/)) on the first line,
    or on the second line if the first is blank or a comment.  The text must
    use '\\n' newlines.  The returned header includes the final newline, and
    is the empty string if there is no header.
    """
    lines = text.split("\n", 2)
    if len(lines) < 2:
        return ""
    first, second = lines[0], lines[1]
    if _ENCODING_COMMENT_RE.match(second) and _BLANK_OR_COMMENT_RE.match(
        first
    ):
        return first + "\n" + second + "\n"
    if first.startswith("#!") or _ENCODING_COMMENT_RE.match(first):
        return first + "\n"
    return ""


_NEWLINE_RE = re.compile("(\r\n)|(\r)|(\n)")


def detect_newline(text):
    """
    Detects the newline character used in a source file based on the first
    occurence of '\\n', '\\r' or '\\r\\n'.
    """
    match = re.search(_NEWLINE_RE, text)
    if match is None:
        return "\n"
    return match[0]


def normalize_newlines(text):
    """
    Replaces all occurrences of '\r' and '\\r\\n' with \n.
    """
    return re.sub(_NEWLINE_RE, "\n", text)
