"""Local read-only dashboard for a pipeline run.

Standard library only -- no framework, no install step -- so the toolkit drops
into a project of any language. Binds to loopback: it serves raw agent
transcripts, which contain whatever those agents read.
"""

from __future__ import annotations

import http.server
import json
import socketserver
import subprocess
import sys
import threading
import time
import urllib.parse
import urllib.request
import webbrowser
from pathlib import Path

from . import locate, resume, runs, tasks, transcripts

WEB_ROOT = Path(__file__).resolve().parents[2] / "web"
MIME = {".html": "text/html", ".css": "text/css", ".js": "text/javascript"}


def build_state(cfg, task_key: str | None, session: str | None) -> dict:
    """One task's whole picture.

    Session and run come from the SAME task rather than being resolved
    independently by recency -- that independence is what previously let one
    task's agents render beside another task's artifacts.
    """
    index = tasks.index(cfg)

    if session:                                   # explicit override, no join
        session_dir = locate.resolve_session(cfg, session)
        agents = transcripts.load_agents(session_dir) if session_dir else []
        run, key = runs.resolve(cfg, None), None
    else:
        task = tasks.resolve(cfg, task_key)
        agents = tasks.agents_of(task) if task else []
        run = task.run if task else None
        key = task.key if task else None
        session_dir = task.sessions[0] if task and task.sessions else None

    return {
        "project": cfg.name,
        "task": key,
        "tasks": [{"key": t.key,
                   "run": t.run.name if t.run else None,
                   "sessions": len(t.sessions),
                   "live": any(a.live for a in tasks.agents_of(t))}
                  for t in index],
        "session": session_dir.parent.name if session_dir else None,
        "sessions": [s.parent.name for s in locate.session_dirs(cfg)],
        "run": run.name if run else None,
        "steps": runs.steps(cfg, run) if run else [],
        "artifacts": runs.artifacts(cfg, run) if run else [],
        "agents": [a.as_row() for a in agents],
        "updated": time.strftime("%H:%M:%S"),
    }


def make_handler(cfg, task_key, session):
    class Handler(http.server.BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        def log_message(self, *a):        # keep the terminal quiet
            pass

        # -- helpers ---------------------------------------------------
        def _send(self, body: bytes, ctype="application/json", code=200):
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)

        def _json(self, obj, code=200):
            self._send(json.dumps(obj).encode(), code=code)

        def _selected(self):
            """The task in view, honouring ?task= on the request."""
            import urllib.parse as up
            q = up.parse_qs(up.urlparse(self.path).query)
            return (q.get("task", [None])[0] or task_key)

        def _agents(self):
            t = tasks.resolve(cfg, self._selected())
            if t:
                return tasks.agents_of(t)
            sd = locate.resolve_session(cfg, session)
            return transcripts.load_agents(sd) if sd else []

        # -- routes ----------------------------------------------------
        def do_GET(self):
            path = self.path.split("?")[0]
            try:
                if path == "/":
                    return self._static("index.html")
                if path.startswith("/static/"):
                    return self._static(path[len("/static/"):])
                if path == "/api/ping":
                    return self._json({"app": "ouro", "root": str(cfg.root),
                                       "name": cfg.name})
                if path == "/api/state":
                    return self._json(build_state(cfg, self._selected(), session))
                if path == "/api/tasks":
                    return self._json(build_state(cfg, self._selected(), session)["tasks"])
                if path.startswith("/api/resume/"):
                    return self._resume(path.rsplit("/", 1)[-1])
                if path.startswith("/api/agent/"):
                    return self._agent(path.rsplit("/", 1)[-1])
                if path.startswith("/api/artifact/"):
                    return self._artifact(path[len("/api/artifact/"):])
                if path == "/api/events":
                    return self._events()
                self._send(b"not found", "text/plain", 404)
            except BrokenPipeError:
                pass

        def _static(self, rel):
            target = (WEB_ROOT / rel).resolve()
            if not str(target).startswith(str(WEB_ROOT)) or not target.is_file():
                return self._send(b"not found", "text/plain", 404)
            ctype = MIME.get(target.suffix, "application/octet-stream")
            self._send(target.read_bytes(), ctype)

        def _agent(self, aid):
            agent = next((a for a in self._agents() if a.id == aid), None)
            if not agent:
                return self._json({"error": "unknown agent"}, 404)
            self._json({
                "id": agent.id, "role": agent.role, "live": agent.live,
                "start": agent.start, "end": agent.end,
                "messages": agent.messages, "path": agent.path,
                "dispatch": agent.dispatch, "report": agent.report,
                "tools": [{"time": t.time, "name": t.name, "kind": t.kind,
                           "summary": t.summary, "detail": t.detail,
                           "result": t.result}
                          for t in agent.tools],
            })

        def _resume(self, key):
            t = tasks.resolve(cfg, key)
            if not t:
                return self._json({"error": "unknown task"}, 404)
            self._json({"key": t.key, "brief": resume.brief(cfg, t)})

        def _artifact(self, name):
            t = tasks.resolve(cfg, self._selected())
            run = t.run if t else runs.resolve(cfg, None)
            body = runs.read_artifact(run, name) if run else None
            if body is None:
                return self._json({"error": "unknown artifact"}, 404)
            self._json({"name": name, "content": body})

        def _events(self):
            """SSE: push a new state whenever anything on disk changes."""
            self.send_response(200)
            self.send_header("Content-Type", "text/event-stream")
            self.send_header("Cache-Control", "no-cache")
            self.send_header("Connection", "keep-alive")
            self.end_headers()
            selected = self._selected()
            last = None
            while True:
                state = build_state(cfg, selected, session)
                blob = json.dumps(state, sort_keys=True)
                if blob != last:
                    last = blob
                    self.wfile.write(f"data: {blob}\n\n".encode())
                    self.wfile.flush()
                time.sleep(2)

    return Handler


class Server(socketserver.ThreadingTCPServer):
    daemon_threads = True
    allow_reuse_address = True


def serve(cfg, task=None, session=None, port=None, open_browser=True):
    port = port or cfg.port
    handler = make_handler(cfg, task, session)
    with Server(("127.0.0.1", port), handler) as httpd:
        url = f"http://127.0.0.1:{port}"
        print(f"Pipeline dashboard for {cfg.name}: {url}")
        print("ctrl-c to stop")
        if open_browser:
            threading.Timer(0.5, lambda: webbrowser.open(url)).start()
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            print()


# -- background start (`ouro web --background`) ----------------------------

OURO_BIN = Path(__file__).resolve().parents[2] / "bin" / "ouro"


def probe(port, timeout=0.5):
    """What answers on 127.0.0.1:<port>. None: nothing listens.

    {"app": "ouro", ...} for an ouro dashboard, {} for any other program.
    Never raises.
    """
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/api/ping",
                                    timeout=timeout) as r:
            body = json.loads(r.read())
            return body if isinstance(body, dict) and body.get("app") == "ouro" else {}
    except ConnectionRefusedError:
        return None
    except OSError as e:
        if isinstance(getattr(e, "reason", None), ConnectionRefusedError):
            return None
        return {}
    except Exception:                 # bad JSON, odd HTTP: someone else
        return {}


def _url(port, task):
    url = f"http://127.0.0.1:{port}/"
    return url + "?task=" + urllib.parse.quote(task, safe="") if task else url


def _spawn(cfg, port, log):
    log.parent.mkdir(parents=True, exist_ok=True)
    with open(log, "a") as fh:
        subprocess.Popen([sys.executable, str(OURO_BIN), "web", "--no-open",
                          "--port", str(port)],
                         cwd=cfg.root, stdin=subprocess.DEVNULL, stdout=fh,
                         stderr=fh, start_new_session=True)


PORT_SPAN = 10    # ensure_background tries port .. port + PORT_SPAN - 1


def ensure_background(cfg, port, task, spawn=None, wait=5.0, span=None):
    """Start the dashboard detached, or reuse this project's running one.

    Each ticket runs in its own worktree (its own root), so the configured
    port may already hold another worktree's dashboard. Scan upward from
    `port` across `span` ports: reuse this root's dashboard, start on the
    first free port, skip ports held by anything else.

    Returns (status, text); status is started|reused|taken|failed. The
    dashboard is never a blocker, so nothing here raises.
    """
    first = port or cfg.port
    span = span or PORT_SPAN
    hint = "Run `ouro web --port <n>` to start it by hand."
    who = None
    for port in range(first, first + span):
        found = probe(port)
        if found is None:
            break
        if found.get("root") == str(cfg.root):
            return "reused", f"Dashboard already running: {_url(port, task)}"
        if who is None:
            who = found.get("root") or "another program"
    else:
        last = first + span - 1
        more = f" (and so are ports {first + 1}-{last})" if span > 1 else ""
        return "taken", (f"Port {first} is in use by {who}{more}; dashboard "
                         f"not started. {hint}")
    url = _url(port, task)
    log = cfg.run_dir / "web.log"
    try:
        (spawn or _spawn)(cfg, port, log)
    except Exception as e:
        return "failed", f"Dashboard did not start ({e}). See {log}. {hint}"
    deadline = time.monotonic() + wait
    while time.monotonic() < deadline:
        found = probe(port, timeout=0.2)
        if found and found.get("root") == str(cfg.root):
            return "started", f"Dashboard started: {url}"
        time.sleep(0.1)
    return "failed", f"Dashboard did not start within {wait:g}s. See {log}. {hint}"
