from typing import List, Optional

from lexer.lexer import Token, TokenType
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
)


class ParserError(Exception):
    def __init__(self, 
                 filename: str, 
                 line: int, 
                 column: int, 
                 message: str):
        self.filename = filename
        self.line = line
        self.column = column
        self.message = message
        super().__init__(f"{filename}:{line}:{column}: syntax: {message}")


class Parser:
    def __init__(self, 
                 tokens: List[Token], 
                 filename: str = "<stdin>"):
        self.tokens = tokens
        self.filename = filename
        self.pos = 0

    def _current(self) -> Token:
        if self.pos < len(self.tokens):
            return self.tokens[self.pos]
        last = self.tokens[-1]
        return Token(TokenType.EOF, None, last.line, last.column)

    def _peek(self, offset: int = 0) -> Token:
        i = self.pos + offset
        if i < len(self.tokens):
            return self.tokens[i]
        last = self.tokens[-1]
        return Token(TokenType.EOF, None, last.line, last.column)

    def _advance(self) -> Token:
        tok = self._current()
        if tok.type != TokenType.EOF:
            self.pos += 1
        return tok

    def _error(self, 
               message: str, 
               token: Optional[Token] = None) -> None:
        t = token if token is not None else self._current()
        raise ParserError(self.filename, t.line, t.column, message)

    def _expect(self, 
                ttype: TokenType, 
                message: Optional[str] = None) -> Token:
        tok = self._current()
        if tok.type != ttype:
            msg = message or f"expected {ttype.name}, got {tok.type.name}"
            self._error(msg, tok)
        return self._advance()

    def parse(self) -> Program:
        body = self.complex_statement()
        self._expect(TokenType.DOT, "expected '.' at end of program")
        if self._current().type != TokenType.EOF:
            self._error("unexpected tokens after end of program")
        return Program(body=body, line=body.line, column=body.column)

    def complex_statement(self) -> ComplexStatement:
        begin = self._expect(TokenType.BEGIN, "expected BEGIN")
        statements = self.statement_list()
        tok = self._current()
        if tok.type != TokenType.END:
            if tok.type in (TokenType.ID, TokenType.BEGIN):
                self._error("expected ';'", tok)
            self._error("expected END", tok)
        self._advance() 
        return ComplexStatement(statements=statements, line=begin.line, column=begin.column)

    def statement_list(self) -> List[Statement]:
        statements: List[Statement] = []
        statements.append(self.statement())
        while self._current().type == TokenType.SEMI:
            self._advance()
            statements.append(self.statement())
        return statements

    def statement(self) -> Statement:
        tok = self._current()
        if tok.type == TokenType.BEGIN:
            return self.complex_statement()
        if tok.type == TokenType.ID:
            return self.assignment()
        
        return EmptyStatement(line=tok.line, column=tok.column)

    def assignment(self) -> Assignment:
        var_tok = self._expect(TokenType.ID, "expected identifier")
        self._expect(TokenType.ASSIGN, "expected ':='")
        expr = self.expr()
        return Assignment(
            name=str(var_tok.value),
            expr=expr,
            line=var_tok.line,
            column=var_tok.column,
            name_line=var_tok.line,
            name_column=var_tok.column,
        )

    def expr(self) -> Expr:
        node = self.term()
        while self._current().type in (TokenType.PLUS, TokenType.MINUS):
            op_tok = self._advance()
            right = self.term()
            node = BinOp(
                left=node, op=str(op_tok.value), right=right,
                line=op_tok.line, column=op_tok.column,
            )
        return node

    def term(self) -> Expr:
        node = self.factor()
        while self._current().type in (TokenType.MUL, TokenType.DIV, TokenType.MOD):
            op_tok = self._advance()
            right = self.factor()
            node = BinOp(
                left=node, op=str(op_tok.value), right=right,
                line=op_tok.line, column=op_tok.column,
            )
        return node

    def factor(self) -> Expr:
        tok = self._current()
        if tok.type in (TokenType.PLUS, TokenType.MINUS):
            op_tok = self._advance()
            operand = self.factor()
            return UnaryOp(
                op=str(op_tok.value), operand=operand,
                line=op_tok.line, column=op_tok.column,
            )
        if tok.type == TokenType.NUMBER:
            self._advance()
            return Number(value=tok.value, line=tok.line, column=tok.column)
        if tok.type == TokenType.LPAREN:
            self._advance()
            node = self.expr()
            self._expect(TokenType.RPAREN, "expected ')'")
            return node
        if tok.type == TokenType.ID:
            self._advance()
            return Variable(name=str(tok.value), line=tok.line, column=tok.column)
        self._error("expected expression", tok)