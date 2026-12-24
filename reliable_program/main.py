import argparse
import sys
import threading
import time
from pathlib import Path
from typing import Dict, Any, Sequence

sys.path.insert(0, str(Path(__file__).resolve().parent))
from collectors.request import Request
from writer.writer import W


def collect(port: int,
    packet_size: int,
    unpack_fmt: str,
    csv_name: str,
    header: Sequence[str],
    duration: float,
    stop_event: threading.Event) -> Dict[str, Any]:
    start = time.monotonic()
    w = W(csv_name, header)
    seen = set()
    seen_lock = threading.Lock()
    file_lock = threading.Lock()
    stats = {"received": 0, "valid": 0, "saved": 0, "lock": threading.Lock()}

    threads = []
    for _ in range(4):
        t = threading.Thread(
            target=Request(
                port, packet_size, unpack_fmt,
                seen, seen_lock, w, file_lock,
                stats, stop_event, start, duration,
            ),
            daemon=True,
        )
        t.start()
        threads.append(t)

    while time.monotonic() - start < duration and not stop_event.is_set():
        time.sleep(0.2)

    stop_event.set()
    for t in threads:
        t.join(timeout=2)

    w.close()
    return stats


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--duration", type=float, default=60)
    args = parser.parse_args()
    duration = max(1.0, args.duration)

    stop1 = threading.Event()
    stop2 = threading.Event()
    res = [None, None]

    def s1() -> None:
        res[0] = collect(5123, 15, ">Qfh", "artefact/temp_pressure.csv",
                         ("timestamp_us", "temperature", "pressure"),
                         duration, stop1)

    def s2() -> None:
        res[1] = collect(5124, 21, ">Qiii", "artefact/accel.csv",
                         ("timestamp_us", "x", "y", "z"),
                         duration, stop2)

    t1 = threading.Thread(target=s1)
    t2 = threading.Thread(target=s2)
    t1.start()
    t2.start()

    try:
        t1.join()
        t2.join()
    except KeyboardInterrupt:
        stop1.set()
        stop2.set()
        t1.join(timeout=2)
        t2.join(timeout=2)

    a = res[0] or {"received": 0, "valid": 0, "saved": 0}
    b = res[1] or {"received": 0, "valid": 0, "saved": 0}
    print(f"server1: received={a['received']}, valid={a['valid']}, saved={a['saved']}")
    print(f"server2: received={b['received']}, valid={b['valid']}, saved={b['saved']}")


if __name__ == "__main__":
    main()