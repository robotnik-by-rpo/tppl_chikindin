import json

import pytest


@pytest.mark.parametrize(
    "filename, expected",
    [
        ("empty.pas", {}),
        ("arif.pas", {"x": 17, "y": 11.0}),
        ("nested_block.pas", {"x": 11, "y": 2}),
        ("unary.pas", {"a": -3.5, "b": -6}),
        (
            "literals.pas",
            {"a": 1.5, "b": 3.0, "c": 0.25, "d": 2.5, "e": 2.0},
        ),
        ("outer_region.pas", {"x": 2, "z": 2}),
    ],
    ids=["empty", "arif", "nested_block", "unary", "literals", "outer_region"],
)
def test_successful_program(run_pas, filename, expected):
    code, out, err = run_pas(filename)
    assert code == 0, err
    assert err == ""
    assert json.loads(out) == expected


def test_nested_block_hides_inner_vars(run_pas):
    code, out, _ = run_pas("nested_block.pas")
    assert code == 0
    data = json.loads(out)
    assert "a" not in data
    assert "b" not in data
    assert "c" not in data


def test_outer_region_hides_y(run_pas):
    code, out, _ = run_pas("outer_region.pas")
    assert code == 0
    data = json.loads(out)
    assert "y" not in data
    assert data["x"] == 2
    assert data["z"] == 2


def test_undefune_variable(run_pas):
    code, out, err = run_pas("undefune.pas")
    assert code == 1
    assert out == ""
    assert "runtime" in err
    assert "undefined variable 'y'" in err
    assert "undefune.pas:2:" in err


def test_division_by_zero(run_pas):
    code, out, err = run_pas("zero.pas")
    assert code == 1
    assert out == ""
    assert "runtime" in err
    assert "division by zero" in err
    assert "zero.pas:2:" in err


def test_missing_semicolon(run_pas):
    code, out, err = run_pas("point_s.pas")
    assert code == 1
    assert out == ""
    assert "syntax" in err
    assert "expected ';'" in err
    assert "point_s.pas:3:" in err


def test_json_keys_sorted(run_pas):
    code, out, _ = run_pas("literals.pas")
    assert code == 0
    assert out == '{"a": 1.5, "b": 3.0, "c": 0.25, "d": 2.5, "e": 2.0}'


def test_integers_without_fractional_part(run_pas):
    code, out, _ = run_pas("arif.pas")
    assert code == 0
    assert '"x": 17' in out
    assert '"y": 11.0' in out