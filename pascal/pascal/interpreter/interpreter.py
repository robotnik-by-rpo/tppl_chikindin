from typing import Dict, Union, Optional
import json

from ast_nodes.ast_nodes import (
    Program,
    ComplexStatement,
    Assignment,
    EmptyStatement,
    BinOp,
    UnaryOp,
    Number,
    Variable,
    Statement,
    Expr,
    Print
)


NumberType = Union[int, float]


class RuntimeError_(Exception):
    def __init__(self, 
                 filename: str, 
                 line: int, 
                 column: int, 
                 message: str):
        self.filename = filename
        self.line = line
        self.column = column
        self.message = message
        super().__init__(f"{filename}:{line}:{column}: runtime: {message}")


class Scope:
    def __init__(self, 
                 parent: Optional["Scope"] = None):
        self.values: Dict[str, NumberType] = {}
        self.parent = parent

    def get(self, name: str) -> Optional[NumberType]:
        if name in self.values:
            return self.values[name]
        if self.parent is not None:
            return self.parent.get(name)
        return None

    def set(self, name: str, value: NumberType) -> None:
        scope = self
        while scope is not None:
            if name in scope.values:
                scope.values[name] = value
                return
            scope = scope.parent
        self.values[name] = value

    def items(self) -> Dict[str, NumberType]:
        return dict(self.values)


class Interpreter:
    def __init__(self, 
                 filename: str = "<stdin>"):
        self.filename = filename
        self.global_scope: Optional[Scope] = None

    def interpret(self, program: Program) -> Dict[str, NumberType]:
        self.global_scope = Scope(parent=None)
        for stmt in program.body.statements:
            self._exec_statement(stmt, self.global_scope)
        return self.global_scope.items()

    def _exec_complex(self, 
                      node: ComplexStatement, 
                      parent_scope: Scope) -> None:
        scope = Scope(parent=parent_scope)
        for stmt in node.statements:
            self._exec_statement(stmt, scope)

    def _exec_statement(self, 
                        stmt: Statement, 
                        scope: Scope) -> None:
        if isinstance(stmt, EmptyStatement):
            return
        if isinstance(stmt, ComplexStatement):
            self._exec_complex(stmt, scope)
            return
        if isinstance(stmt, Assignment):
            value = self._eval_expr(stmt.expr, scope)
            scope.set(stmt.name, value)
            return
        raise RuntimeError_(self.filename, 0, 0, f"unknown statement type {type(stmt)}")

    def _eval_expr(self, 
                   expr: Expr, 
                   scope: Scope) -> NumberType:
        if isinstance(expr, Number):
            return expr.value
        if isinstance(expr, Variable):
            val = scope.get(expr.name)
            if val is None:
                raise RuntimeError_(
                    self.filename, expr.line, expr.column,
                    f"undefined variable '{expr.name}'",
                )
            return val
        if isinstance(expr, UnaryOp):
            operand = self._eval_expr(expr.operand, scope)
            if expr.op == "+":
                return +operand
            if expr.op == "-":
                return -operand
            raise RuntimeError_(
                self.filename, expr.line, expr.column, f"unknown unary op {expr.op}"
            )
        if isinstance(expr, BinOp):
            left = self._eval_expr(expr.left, scope)
            right = self._eval_expr(expr.right, scope)
            return self._apply_binop(expr.op, left, right, expr.line, expr.column)

        if isinstance(expr, Print):
            print(scope.get(expr.name))

        raise RuntimeError_(self.filename, 0, 0, f"unknown expression type {type(expr)}")

    def _apply_binop(self, 
                    op: str, 
                    left: NumberType, 
                    right: NumberType, 
                    line: int, 
                    column: int
    ) -> NumberType:
        if op == "+":
            return left + right
        if op == "-":
            return left - right
        if op == "*":
            return left * right
        if op == "/":
            if right == 0:
                raise RuntimeError_(self.filename, line, column, "division by zero")
            return left / right
        if op == "%":
            if right == 0:
                raise RuntimeError_(self.filename, line, column, "division by zero")
            return left % right
        raise RuntimeError_(self.filename, line, column, f"unknown operator {op}")


def format_result(values: Dict[str, NumberType]) -> str:
    return json.dumps(values, sort_keys=True, separators=(", ", ": "))