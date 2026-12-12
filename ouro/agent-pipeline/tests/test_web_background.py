"""`ouro web --background`: start the dashboard once, reuse it, never block."""
import contextlib
import io
import json
import socket
import threading
import unittest
import urllib.request
from unittest import mock

from lib.agentpipeline import cli, web
from tests.fixtures import Env


def start_server(test, cfg, port=0):
    srv = web.Server(("127.0.0.1", port), web.make_handler(cfg, None, None))
    threading.Thread(target=srv.serve_forever, daemon=True).start()

    def stop():
        srv.shutdown()
        srv.server_close()
    test.addCleanup(stop)
    return srv.server_address[1]


def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def raw_listener(test):
    """Something that accepts connections but is not ouro."""
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    s.listen()
    stop = threading.Event()

    def loop():
        s.settimeout(0.05)
        while not stop.is_set():
            try:
                conn, _ = s.accept()
            except OSError:
                continue
            conn.sendall(b"HTTP/1.1 200 OK\r\nContent-Length: 5\r\n"
                         b"Connection: close\r\n\r\nhello")
            conn.close()
    threading.Thread(target=loop, daemon=True).start()

    def close():
        stop.set()
        s.close()
    test.addCleanup(close)
    return s.getsockname()[1]


def free_run(n):
    """First port of n consecutive free loopback ports."""
    for _ in range(50):
        base = free_port()
        socks = []
        try:
            for i in range(n):
                s = socket.socket()
                socks.append(s)
                s.bind(("127.0.0.1", base + i))
            return base
        except OSError:
            continue
        finally:
            for s in socks:
                s.close()
    raise RuntimeError("no free port run")


def never_spawn(*a, **k):
    raise AssertionError("spawn must not be called")


class Ping(unittest.TestCase):
    def test_ping_names_the_project_root(self):
        env = Env(self)
        port = start_server(self, env.cfg)
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/api/ping") as r:
            body = json.loads(r.read())
        self.assertEqual(body, {"app": "ouro", "root": str(env.cfg.root),
                                "name": env.cfg.name})


class EnsureBackground(unittest.TestCase):
    def test_same_project_server_is_reused(self):
        env = Env(self)
        port = start_server(self, env.cfg)
        status, text = web.ensure_background(env.cfg, port, "GH-123",
                                             spawn=never_spawn)
        self.assertEqual(status, "reused")
        self.assertIn(f"http://127.0.0.1:{port}/?task=GH-123", text)

    def test_port_held_by_another_program_is_taken(self):
        env = Env(self)
        port = raw_listener(self)
        status, text = web.ensure_background(env.cfg, port, "GH-1",
                                             spawn=never_spawn, span=1)
        self.assertEqual(status, "taken")
        self.assertIn(f"Port {port} is in use by another program", text)
        self.assertIn("ouro web --port", text)

    def test_port_held_by_another_project_is_taken(self):
        mine, other = Env(self), Env(self)
        port = start_server(self, other.cfg)
        status, text = web.ensure_background(mine.cfg, port, "GH-1",
                                             spawn=never_spawn, span=1)
        self.assertEqual(status, "taken")
        self.assertIn(str(other.cfg.root), text)

    def test_other_project_on_port_moves_up_to_next_free(self):
        mine, other = Env(self), Env(self)
        port = free_run(2)
        start_server(self, other.cfg, port)
        calls = []

        def spawn(cfg, p, log):
            calls.append(p)
            start_server(self, cfg, p)
        status, text = web.ensure_background(mine.cfg, port, "GH-2",
                                             spawn=spawn, span=3)
        self.assertEqual(status, "started")
        self.assertEqual(calls, [port + 1])
        self.assertIn(f"http://127.0.0.1:{port + 1}/?task=GH-2", text)

    def test_own_dashboard_further_up_is_reused(self):
        mine, other = Env(self), Env(self)
        port = free_run(2)
        start_server(self, other.cfg, port)
        start_server(self, mine.cfg, port + 1)
        status, text = web.ensure_background(mine.cfg, port, "GH-3",
                                             spawn=never_spawn, span=3)
        self.assertEqual(status, "reused")
        self.assertIn(f"http://127.0.0.1:{port + 1}/?task=GH-3", text)

    def test_every_port_in_range_held_is_taken(self):
        mine, other = Env(self), Env(self)
        port = free_run(3)
        start_server(self, other.cfg, port)
        start_server(self, other.cfg, port + 1)
        start_server(self, other.cfg, port + 2)
        status, text = web.ensure_background(mine.cfg, port, "GH-4",
                                             spawn=never_spawn, span=3)
        self.assertEqual(status, "taken")
        self.assertIn(f"Port {port} is in use", text)
        self.assertIn(str(port + 2), text)
        self.assertIn("ouro web --port", text)

    def test_default_scan_covers_ten_ports(self):
        self.assertEqual(web.PORT_SPAN, 10)

    def test_free_port_starts_a_server(self):
        env = Env(self)
        port = free_port()
        calls = []

        def spawn(cfg, p, log):
            calls.append((p, log))
            start_server(self, cfg, p)
        status, text = web.ensure_background(env.cfg, port, "GH-7", spawn=spawn)
        self.assertEqual(status, "started")
        self.assertEqual(len(calls), 1)
        self.assertEqual(calls[0][0], port)
        self.assertIn(f"http://127.0.0.1:{port}/?task=GH-7", text)

    def test_server_that_never_binds_fails_fast(self):
        env = Env(self)
        port = free_port()
        status, text = web.ensure_background(env.cfg, port, "GH-7",
                                             spawn=lambda *a: None, wait=0.3)
        self.assertEqual(status, "failed")
        self.assertIn("web.log", text)

    def test_task_key_is_url_quoted(self):
        env = Env(self)
        port = start_server(self, env.cfg)
        _, text = web.ensure_background(env.cfg, port, "A B&1",
                                        spawn=never_spawn)
        self.assertIn("?task=A%20B%261", text)


class CliBackground(unittest.TestCase):
    def run_cli(self, env, *argv):
        out = io.StringIO()
        with mock.patch("os.getcwd", return_value=str(env.root)), \
                mock.patch("pathlib.Path.cwd", return_value=env.root), \
                contextlib.redirect_stdout(out):
            cli.main(list(argv))
        return out.getvalue()

    def test_background_on_taken_port_prints_and_exits_zero(self):
        env = Env(self)
        port = raw_listener(self)
        with mock.patch.object(web, "PORT_SPAN", 1):
            out = self.run_cli(env, "--task", "GH-1", "web", "--background",
                               "--port", str(port))
        self.assertIn(f"Port {port} is in use", out)
        self.assertEqual(out.count("\n"), 1)

    def test_background_reuses_running_dashboard(self):
        env = Env(self)
        port = start_server(self, env.cfg)
        out = self.run_cli(env, "--task", "GH-9", "web", "--background",
                           "--port", str(port))
        self.assertIn(f"http://127.0.0.1:{port}/?task=GH-9", out)


if __name__ == "__main__":
    unittest.main()
