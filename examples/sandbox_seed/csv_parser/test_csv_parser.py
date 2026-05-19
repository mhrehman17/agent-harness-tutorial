"""Tests for csv_parser. Run with: python test_csv_parser.py"""

from csv_parser import parse_csv


def test_basic():
    result = parse_csv("a,b,c\n1,2,3")
    assert result == [["a", "b", "c"], ["1", "2", "3"]], result


def test_quoted_with_comma():
    result = parse_csv('name,note\nalice,"hello, world"')
    assert result == [["name", "note"], ["alice", "hello, world"]], result


def test_empty_fields():
    result = parse_csv("a,,c\n,2,")
    assert result == [["a", "", "c"], ["", "2", ""]], result


def test_single_row():
    result = parse_csv("just,one,row")
    assert result == [["just", "one", "row"]], result


if __name__ == "__main__":
    test_basic()
    test_quoted_with_comma()
    test_empty_fields()
    test_single_row()
    print("All tests passed!")
