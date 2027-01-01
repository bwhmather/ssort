from io import StringIO
from itertools import zip_longest

from ssort import __version__, ssort


class SSortChecker:
    name = "ssort"
    version = __version__
    off_by_default = True

    def __init__(self, tree, filename, lines):
        self.filename = filename
        self.lines = lines

    def run(self):
        original = "".join(self.lines)
        updated = ssort(original, filename=self.filename)
        if original == updated:
            return

        pairs = zip_longest(self.lines, StringIO(updated))
        for lineno, (before, after) in enumerate(pairs, start=1):
            if before != after:
                message = "SSO001 ssort would change this file"
                yield lineno, 0, message, type(self)
                return
