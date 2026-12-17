import os
import sys
import time
import select
import termios
from dataclasses import dataclass
from typing import List, Optional, TextIO

from glow.ast_nodes import (
    Program,
    Statement,
    SetColor,
    SetBrightness,
    TurnOn,
    TurnOff,
    Wait,
    Repeat,
    TargetAll,)


PROTOCOL_LED_COUNT = 8


@dataclass
class LedState:
    on: bool = False
    color: str = "000000"  
    brightness: int = 100 

    def effective_color(self) -> str:
        if not self.on or self.brightness == 0:
            return "000000"
        r = int(self.color[0:2], 16)
        g = int(self.color[2:4], 16)
        b = int(self.color[4:6], 16)

        def scale(c: int) -> int:
            return (c * self.brightness + 99) // 100

        return f"{scale(r):02X}{scale(g):02X}{scale(b):02X}"

    def copy(self) -> "LedState":
        return LedState(on=self.on, color=self.color, brightness=self.brightness)


@dataclass
class TraceEntry:
    time_ms: int
    led_index: int
    state: LedState


class StdlibSerial:

    def __init__(self, port: str, baudrate: int = 115200, timeout: float = 1.0):
        self.fd = os.open(port, os.O_RDWR | os.O_NOCTTY | os.O_NONBLOCK)
        self.timeout = timeout

        attrs = termios.tcgetattr(self.fd)
        attrs[0] = 0
        attrs[1] = 0
        attrs[2] = termios.CS8 | termios.CREAD | termios.CLOCAL
        attrs[3] = 0
        attrs[6][termios.VMIN] = 0
        attrs[6][termios.VTIME] = 0

        baud_map = {
            9600: termios.B9600,
            19200: termios.B19200,
            38400: termios.B38400,
            57600: termios.B57600,
            115200: termios.B115200,
        }
        baud = baud_map.get(baudrate, termios.B115200)
        attrs[4] = baud 
        attrs[5] = baud

        termios.tcsetattr(self.fd, termios.TCSANOW, attrs)
        termios.tcflush(self.fd, termios.TCIOFLUSH)

    def write(self, data: bytes) -> int:
        return os.write(self.fd, data)

    def readline(self) -> bytes:
        buf = bytearray()
        deadline = time.monotonic() + self.timeout
        while time.monotonic() < deadline:
            r, _, _ = select.select([self.fd], [], [], max(0.0, deadline - time.monotonic()))
            if not r:
                break
            try:
                chunk = os.read(self.fd, 1)
            except BlockingIOError:
                continue
            if not chunk:
                break
            buf.extend(chunk)
            if chunk == b"\n":
                break
        return bytes(buf)

    def close(self) -> None:
        if self.fd is not None:
            os.close(self.fd)
            self.fd = None


class Interpreter:
    def __init__(
        self,
        program: Program,
        mode: str = "sim",  # "sim" | "device"
        port: Optional[str] = None,
        output: TextIO = sys.stdout,
    ):
        self.program = program
        self.mode = mode
        self.port = port
        self.output = output
        self.leds: List[LedState] = [LedState() for _ in range(program.led_count)]
        self.time_ms: int = 0
        self.trace: List[TraceEntry] = []
        self._serial: Optional[StdlibSerial] = None
        self._last_frame: Optional[str] = None

    def run(self) -> int:
        if self.mode == "device":
            self._open_serial()

        self._record_all()

        for stmt in self.program.statements:
            self._exec(stmt)

        if self.mode == "device":
            self._close_serial()

        return self.time_ms

    def _open_serial(self) -> None:
        if not self.port:
            raise RuntimeError("для режима device необходимо указать --port")
        try:
            self._serial = StdlibSerial(self.port, baudrate=115200, timeout=1.0)
        except OSError as e:
            raise RuntimeError(f"не удалось открыть порт {self.port}: {e}") from e

        time.sleep(0.2)
        ready = self._serial.readline().decode("utf-8", errors="ignore").strip()
        if ready:
            print(f"Устройство: {ready}", file=self.output)

    def _close_serial(self) -> None:
        if self._serial is not None:
            self._serial.close()
            self._serial = None

    def _send_frame(self) -> None:
        parts = ["F"]
        for i in range(PROTOCOL_LED_COUNT):
            if i < len(self.leds):
                parts.append(self.leds[i].effective_color())
            else:
                parts.append("000000")
        frame = "".join(parts) + "\n"

        if frame == self._last_frame:
            return 
        self._last_frame = frame

        if self.mode == "device" and self._serial is not None:
            self._serial.write(frame.encode("utf-8"))
            resp = self._serial.readline().decode("utf-8", errors="ignore").strip()
            if resp != "OK":
                print(
                    f"Предупреждение: устройство ответило '{resp}'",
                    file=self.output,
                )

    def _record_led(self, idx: int) -> None:
        if self.mode != "sim":
            return
        self.trace.append(
            TraceEntry(
                time_ms=self.time_ms,
                led_index=idx,
                state=self.leds[idx].copy(),
            )
        )

    def _record_all(self) -> None:
        if self.mode != "sim":
            return
        for i in range(len(self.leds)):
            self._record_led(i)

    def _apply_to_target(self, target, fn) -> None:
        if isinstance(target, TargetAll):
            for i in range(len(self.leds)):
                fn(i)
            if self.mode == "sim":
                self._record_all()
            else:
                self._send_frame()
        else:
            idx = target.index
            fn(idx)
            if self.mode == "sim":
                self._record_led(idx)
            else:
                self._send_frame()

    def _exec(self, stmt: Statement) -> None:
        if isinstance(stmt, SetColor):

            def set_c(i):
                self.leds[i].color = stmt.color

            self._apply_to_target(stmt.target, set_c)

        elif isinstance(stmt, SetBrightness):

            def set_b(i):
                self.leds[i].brightness = stmt.percent

            self._apply_to_target(stmt.target, set_b)

        elif isinstance(stmt, TurnOn):

            def turn_on(i):
                self.leds[i].on = True

            self._apply_to_target(stmt.target, turn_on)

        elif isinstance(stmt, TurnOff):

            def turn_off(i):
                self.leds[i].on = False

            self._apply_to_target(stmt.target, turn_off)

        elif isinstance(stmt, Wait):
            if self.mode == "device":
                time.sleep(stmt.milliseconds / 1000.0)
            self.time_ms += stmt.milliseconds

        elif isinstance(stmt, Repeat):
            for _ in range(stmt.count):
                for s in stmt.body:
                    self._exec(s)

    def print_trace(self) -> None:
        for entry in self.trace:
            st = entry.state
            on_str = "on" if st.on else "off"
            print(
                f"{entry.time_ms}ms: LED {entry.led_index} {on_str}, "
                f"color #{st.color}, brightness {st.brightness}%",
                file=self.output,
            )
        print(f"Время завершения программы: {self.time_ms} ms", file=self.output)
