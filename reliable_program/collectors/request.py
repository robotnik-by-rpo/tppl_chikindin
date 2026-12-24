import socket
import struct
import time
from typing import Set, Tuple, Any, Dict, Optional
import threading

HOSTS = ("95.163.237.76", "84.237.21.36")


class Request:
    def __init__(self, 
                 port: int, 
                 packet_size: int,
                 unpack_fmt: str, 
                 seen: Set[Tuple[Any, ...]],
                 seen_lock: threading.Lock,
                 writer: Any, 
                 file_lock: threading.Lock, 
                 stats: Dict[str, Any], 
                 stop_event: threading.Event, 
                 start_time: float, 
                 duration: float) -> None:
        self.port = port
        self.packet_size = packet_size
        self.unpack_fmt = unpack_fmt
        self.seen = seen
        self.seen_lock = seen_lock
        self.writer = writer
        self.file_lock = file_lock
        self.stats = stats
        self.stop_event = stop_event
        self.start_time = start_time
        self.duration = duration
        self.host: Optional[str] = None

    def __call__(self) -> None:
        while not self.stop_event.is_set():
            if time.monotonic() - self.start_time >= self.duration:
                break

            sock = None
            try:
                hosts = HOSTS

                if self.host is not None:
                   hosts = (self.host,) + tuple(h for h in HOSTS if h != self.host)

                for h in hosts:
                    try:
                        s = socket.create_connection((h, self.port), timeout=2)
                        s.sendall(b"isu_pt")
                        if s.recv(64) == b"granted":
                            self.host = h
                            sock = s
                            break
                        s.close()
                    except OSError:
                        continue

                if self.host is None:
                    time.sleep(0.2)
                    continue

                sock.settimeout(1.5)

                while not self.stop_event.is_set():
                    if time.monotonic() - self.start_time >= self.duration:
                        break

                    sock.sendall(b"get")

                    packet = b""
                    while len(packet) < self.packet_size:
                        chunk = sock.recv(self.packet_size - len(packet))
                        if not chunk:
                            raise OSError("closed")
                        packet += chunk

                    with self.stats["lock"]:
                        self.stats["received"] += 1

                    if len(packet) != self.packet_size:
                        raise OSError("bad size")
                    body = packet[:-1]
                    if sum(body) % 256 != packet[-1]:
                        raise OSError("bad checksum")
                    try:
                        data = struct.unpack(self.unpack_fmt, body)
                    except struct.error:
                        raise OSError("bad struct")

                    with self.stats["lock"]:
                        self.stats["valid"] += 1

                    with self.seen_lock:
                        if data in self.seen:
                            continue
                        self.seen.add(data)

                    with self.file_lock:
                        self.writer.writerow(data)
                    with self.stats["lock"]:
                        self.stats["saved"] += 1

            except Exception:
                if sock is not None:
                    try:
                        sock.close()
                    except Exception:
                        pass
                time.sleep(0.01)