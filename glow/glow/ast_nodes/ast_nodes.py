from dataclasses import dataclass
from typing import List, Union


@dataclass
class SourcePos:
    line: int
    column: int

    def __str__(self) -> str:
        return f"строка {self.line}"


# Targets
@dataclass
class TargetAll:
    pos: SourcePos


@dataclass
class TargetIndex:
    index: int
    pos: SourcePos


Target = Union[TargetAll, TargetIndex]


@dataclass
class SetColor:
    target: Target
    color: str  # RRGGBB uppercase
    pos: SourcePos


@dataclass
class SetBrightness:
    target: Target
    percent: int
    pos: SourcePos


@dataclass
class TurnOn:
    target: Target
    pos: SourcePos


@dataclass
class TurnOff:
    target: Target
    pos: SourcePos


@dataclass
class Wait:
    milliseconds: int
    pos: SourcePos


@dataclass
class Repeat:
    count: int
    body: List["Statement"]
    pos: SourcePos


Statement = Union[SetColor, SetBrightness, TurnOn, TurnOff, Wait, Repeat]


@dataclass
class Program:
    led_count: int
    statements: List[Statement]
    leds_pos: SourcePos
