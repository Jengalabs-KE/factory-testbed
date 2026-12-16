import pytest

from calc import add, div


def test_add():
    assert add(1, 2) == 3


@pytest.mark.parametrize("a,b,want", [(1, 1, 2), (2, 2, 4)])
def test_add_param(a, b, want):
    assert add(a, b) == want


class TestDiv:
    def test_div(self):
        assert div(4, 2) == 2

    def test_div_zero(self):
        with pytest.raises(ZeroDivisionError):
            div(1, 0)
