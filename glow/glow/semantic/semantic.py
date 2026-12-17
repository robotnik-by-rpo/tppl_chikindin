from typing import List
from glow.ast_nodes import (
    Program,
    Statement,
    SetColor,
    SetBrightness,
    TurnOn,
    TurnOff,
    Wait,
    Repeat,
    TargetIndex,
    SourcePos,
)


MAX_LED_COUNT = 64        
MAX_WAIT_MS = 3_600_000  
MAX_REPEAT_COUNT = 10_000  



def check_program(program: Program) -> List[str]:
   
    errors: List[str] = []

    if program.led_count <= 0:
        errors.append(
            f"Строка {program.leds_pos.line}: количество светодиодов должно быть положительным"
        )
        return errors

    if program.led_count > MAX_LED_COUNT:
        errors.append(
            f"Строка {program.leds_pos.line}: количество светодиодов {program.led_count} превышает допустимый максимум {MAX_LED_COUNT}"
        )

    def check_target(target, pos: SourcePos):
        if isinstance(target, TargetIndex):
            if target.index < 0 or target.index >= program.led_count:
                errors.append(
                    f"Строка {pos.line}: индекс светодиода {target.index} вне диапазона 0..{program.led_count - 1}"
                )

    def check_stmt(stmt: Statement):
        if isinstance(stmt, SetColor):
            check_target(stmt.target, stmt.pos)
        elif isinstance(stmt, SetBrightness):
            check_target(stmt.target, stmt.pos)
            if stmt.percent < 0 or stmt.percent > 100:
                errors.append(
                    f"Строка {stmt.pos.line}: яркость {stmt.percent}% вне диапазона 0-100%"
                )
        elif isinstance(stmt, (TurnOn, TurnOff)):
            check_target(stmt.target, stmt.pos)
        elif isinstance(stmt, Wait):
            if stmt.milliseconds < 0:
                errors.append(
                    f"Строка {stmt.pos.line}: длительность ожидания не может быть отрицательной"
                )
            elif stmt.milliseconds > MAX_WAIT_MS:
                errors.append(
                    f"Строка {stmt.pos.line}: длительность {stmt.milliseconds}ms превышает допустимый максимум {MAX_WAIT_MS}ms"
                )
        elif isinstance(stmt, Repeat):
            if stmt.count < 0:
                errors.append(
                    f"Строка {stmt.pos.line}: число повторений не может быть отрицательным"
                )
            elif stmt.count > MAX_REPEAT_COUNT:
                errors.append(
                    f"Строка {stmt.pos.line}: число повторений {stmt.count} превышает допустимый максимум {MAX_REPEAT_COUNT}"
                )
            for s in stmt.body:
                check_stmt(s)

    for stmt in program.statements:
        check_stmt(stmt)

    return errors
