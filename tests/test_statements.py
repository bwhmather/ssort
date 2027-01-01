from ssort._parsing import parse


def test_statement_text_padded_same_row():
    statements = list(parse("a = 4; b = 5"))
    assert statements[1].text_padded() == "       b = 5"


def test_statement_text_padded_separate_rows():
    statements = list(parse("a = 4\n\nb = 5"))
    assert statements[1].text_padded() == "\n\nb = 5"


def test_header_is_a_statement_without_a_node():
    header, statement = list(
        parse("#!/usr/bin/env python\n# coding: utf-8\n# Comment\na = 4\n")
    )
    assert header.node is None
    assert header.text == "#!/usr/bin/env python\n# coding: utf-8"
    assert header.bindings() == ()
    assert header.requirements() == ()
    assert header.method_requirements() == ()
    assert not header.is_overload()
    assert statement.text == "# Comment\na = 4"
    assert statement.text_padded() == "\n\n# Comment\na = 4"


def test_header_without_statements():
    assert list(parse("#!/usr/bin/env python\n\n# Comment\n")) == []
