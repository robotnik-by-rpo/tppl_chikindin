from dataclasses import dataclass, field
from typing import List, Union


@dataclass
class Print:
    name: str
    

@dataclass
class Program:
    body: "ComplexStatement"
    line: int = 0
    column: int = 0


@dataclass
class ComplexStatement:
    statements: List["Statement"] = field(default_factory=list)
    line: int = 0
    column: int = 0


@dataclass
class EmptyStatement:
    line: int = 0
    column: int = 0


@dataclass
class Assignment:
    name: str
    expr: "Expr"
    line: int = 0
    column: int = 0
    name_line: int = 0
    name_column: int = 0


Statement = Union[ComplexStatement, Assignment, EmptyStatement]


# @dataclass
# class 
 
@dataclass
class BinOp:
    left: "Expr"
    op: str
    right: "Expr"
    line: int = 0
    column: int = 0


@dataclass
class UnaryOp:
    op: str
    operand: "Expr"
    line: int = 0
    column: int = 0


@dataclass
class Number:
    value: Union[int, float]
    line: int = 0
    column: int = 0


@dataclass
class Variable:
    name: str
    line: int = 0
    column: int = 0


Expr = Union[BinOp, UnaryOp, Number, Variable]