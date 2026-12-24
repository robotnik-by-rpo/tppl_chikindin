import struct
import sys
import tempfile
import threading
import time
from pathlib import Path
from unittest.mock import MagicMock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from collectors.request import Request
from writer.writer import W
import main as main_mod


def make_packet(fmt: str, *values: object, bad_cs: bool = False) -> bytes:
    body = struct.pack(fmt, *values)
    cs = (sum(body) + (1 if bad_cs else 0)) % 256
    return body + bytes([cs])


def _make_req(packet_size: int = 15, unpack_fmt: str = ">Qfh", duration: float = 5.0):
    seen: set = set()
    stats = {"received": 0, "valid": 0, "saved": 0, "lock": threading.Lock()}
    writer = MagicMock()
    stop = threading.Event()
    req = Request(
        port=5123,
        packet_size=packet_size,
        unpack_fmt=unpack_fmt,
        seen=seen,
        seen_lock=threading.Lock(),
        writer=writer,
        file_lock=threading.Lock(),
        stats=stats,
        stop_event=stop,
        start_time=time.monotonic(),
        duration=duration,
    )
    return req, seen, stats, writer, stop


def test_write_and_close() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        path = str(Path(tmp) / "t.csv")
        w = W(path, ("a", "b"))
        w.writerow((1, 2))
        w.writerow((3, 4))
        w.close()
        text = Path(path).read_text(encoding="utf-8")
        assert "a,b" in text
        assert "1,2" in text
        assert "3,4" in text


def test_valid_packet_saved() -> None:
    req, seen, stats, writer, stop = _make_req()
    pkt = make_packet(">Qfh", 1000, 21.5, 1013)

    mock_sock = MagicMock()
    calls = {"n": 0}

    def recv_side(n):
        calls["n"] += 1
        if calls["n"] == 1:
            return b"granted"
        if calls["n"] == 2:
            return pkt
        raise OSError("closed")

    mock_sock.recv.side_effect = recv_side
    with patch("socket.create_connection", return_value=mock_sock):
        req.duration = 2.0
        req.start_time = time.monotonic()
        threading.Timer(0.3, stop.set).start()
        req()

    assert stats["received"] >= 1
    assert stats["valid"] >= 1
    assert stats["saved"] >= 1
    writer.writerow.assert_called()
    assert (1000, 21.5, 1013) in seen


def test_bad_checksum_not_saved() -> None:
    req, _, stats, writer, stop = _make_req()
    pkt = make_packet(">Qfh", 1000, 21.5, 1013, bad_cs=True)

    mock_sock = MagicMock()
    calls = {"n": 0}

    def recv_side(n):
        calls["n"] += 1
        if calls["n"] == 1:
            return b"granted"
        if calls["n"] == 2:
            return pkt
        raise OSError("closed")

    mock_sock.recv.side_effect = recv_side
    with patch("socket.create_connection", return_value=mock_sock):
        req.start_time = time.monotonic()
        req.duration = 2.0
        threading.Timer(0.3, stop.set).start()
        req()

    assert stats["received"] >= 1
    assert stats["valid"] == 0
    assert stats["saved"] == 0
    writer.writerow.assert_not_called()


def test_duplicate_not_saved_twice() -> None:
    req, seen, stats, writer, stop = _make_req()
    pkt = make_packet(">Qfh", 2000, 10.0, 1000)
    data = struct.unpack(">Qfh", pkt[:-1])
    seen.add(data)

    mock_sock = MagicMock()
    calls = {"n": 0}

    def recv_side(n):
        calls["n"] += 1
        if calls["n"] == 1:
            return b"granted"
        if calls["n"] == 2:
            return pkt
        raise OSError("closed")

    mock_sock.recv.side_effect = recv_side
    with patch("socket.create_connection", return_value=mock_sock):
        req.start_time = time.monotonic()
        req.duration = 2.0
        threading.Timer(0.3, stop.set).start()
        req()

    assert stats["valid"] >= 1
    assert stats["saved"] == 0
    writer.writerow.assert_not_called()


def test_no_host_then_stop() -> None:
    req, _, stats, _, stop = _make_req(duration=2.0)
    with patch("socket.create_connection", side_effect=OSError("fail")):
        req.start_time = time.monotonic()
        threading.Timer(0.4, stop.set).start()
        req()
    assert stats["received"] == 0


def test_auth_denied() -> None:
    req, _, stats, _, stop = _make_req(duration=2.0)
    mock_sock = MagicMock()
    mock_sock.recv.return_value = b"denied"
    with patch("socket.create_connection", return_value=mock_sock):
        req.start_time = time.monotonic()
        threading.Timer(0.4, stop.set).start()
        req()
    assert stats["received"] == 0


def test_collect_runs_and_returns_stats() -> None:
    stop = threading.Event()

    def fake_request(*args, **kwargs):
        def run():
            time.sleep(0.05)
        return run

    with tempfile.TemporaryDirectory() as tmp:
        csv_path = str(Path(tmp) / "out.csv")
        with patch("main.Request", side_effect=lambda *a, **k: fake_request()):
            stats = main_mod.collect(
                port=5123,
                packet_size=15,
                unpack_fmt=">Qfh",
                csv_name=csv_path,
                header=("timestamp_us", "temperature", "pressure"),
                duration=0.3,
                stop_event=stop,
            )
        assert "received" in stats
        assert Path(csv_path).exists()
        assert "timestamp_us" in Path(csv_path).read_text()


def test_main_smoke() -> None:
    fake_stats = {"received": 1, "valid": 1, "saved": 1}
    with patch("main.collect", return_value=fake_stats):
        with patch("sys.argv", ["main.py", "--duration", "1"]):
            main_mod.main()