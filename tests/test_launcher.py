"""Unit tests for the cross-platform local bootstrapper & smart port selector."""

from __future__ import annotations

import socket
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import bootstrap_and_run as launcher


def test_select_port_falls_back_when_preferred_busy(monkeypatch) -> None:
    """When preferred port is occupied by a non-COEMA socket, launcher picks a free port."""
    monkeypatch.setattr(launcher, "_is_coema_healthy", lambda port, timeout=1.5: False)

    # Occupy an ephemeral port on 127.0.0.1 and pass it as preferred_port
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as blocker:
        blocker.bind(("127.0.0.1", 0))
        blocker.listen(1)
        busy_port = blocker.getsockname()[1]

        chosen_port, already_running = launcher.select_port("127.0.0.1", preferred_port=busy_port)
        assert already_running is False
        assert chosen_port != busy_port
        assert chosen_port > 0


def test_select_port_reuses_healthy_coema(monkeypatch) -> None:
    """When COEMA-AI is already healthy on preferred port, reuse it instead of crashing."""
    monkeypatch.setattr(launcher, "_is_coema_healthy", lambda port, timeout=1.5: port == 8000)
    chosen_port, already_running = launcher.select_port("127.0.0.1", preferred_port=8000)
    assert chosen_port == 8000
    assert already_running is True


def test_run_local_bat_is_pure_ascii_crlf() -> None:
    """Windows cmd.exe corrupts batch files with LF endings or non-ASCII bytes."""
    bat = Path(__file__).resolve().parent.parent / "run_local.bat"
    raw = bat.read_bytes()
    raw.decode("ascii")
    bare_lf = raw.count(b"\n") - raw.count(b"\r\n")
    assert raw.count(b"\r\n") > 10
    assert bare_lf == 0
