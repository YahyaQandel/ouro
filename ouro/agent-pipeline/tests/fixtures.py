"""Hand-made transcript fixtures. Never copy real transcript content here."""
import json
import os
import tempfile
from pathlib import Path
from unittest import mock

from lib.agentpipeline import config


def dispatch_line(text="You are the developer agent for GH-25.", agent_id="a1",
                  session="s1", ts="2026-01-01T10:00:00Z"):
    return {"type": "user", "timestamp": ts, "agentId": agent_id,
            "sessionId": session, "uuid": "u-" + agent_id,
            "message": {"role": "user", "content": text}}


def assistant_line(msg_id, usage=None, blocks=1, ts="2026-01-01T10:00:01Z",
                   uuid=None):
    msg = {"id": msg_id, "role": "assistant",
           "content": [{"type": "text", "text": "hello"}] * blocks}
    if usage is not None:
        msg["usage"] = usage
    rec = {"type": "assistant", "timestamp": ts, "message": msg}
    if uuid:
        rec["uuid"] = uuid
    return rec


def usage_of(inp=0, read=0, write=0, out=0):
    return {"input_tokens": inp, "cache_read_input_tokens": read,
            "cache_creation_input_tokens": write, "output_tokens": out}


def user_result_line(chars, as_list=False):
    body = "x" * chars
    content = [{"type": "text", "text": body}] if as_list else body
    return {"type": "user", "message": {"role": "user", "content": [
        {"type": "tool_result", "tool_use_id": "t", "content": content}]}}


def tool_use_line(msg_id, tool_id, name, tool_input=None, usage=None):
    """One transcript line of an assistant message holding one tool_use block."""
    msg = {"id": msg_id, "role": "assistant", "content": [
        {"type": "tool_use", "id": tool_id, "name": name,
         "input": tool_input or {}}]}
    if usage is not None:
        msg["usage"] = usage
    return {"type": "assistant", "timestamp": "2026-01-01T10:00:01Z",
            "message": msg}


def tool_result_line(tool_id, chars):
    """The user line that returns `chars` characters for tool call `tool_id`."""
    return {"type": "user", "message": {"role": "user", "content": [
        {"type": "tool_result", "tool_use_id": tool_id,
         "content": "x" * chars}]}}


def write_jsonl(path, records, raw_tail=None):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w") as fh:
        for r in records:
            fh.write(json.dumps(r) + "\n")
        if raw_tail:
            fh.write(raw_tail)
    return path


def write_meta(jsonl_path, agent_type):
    """The `agent-<id>.meta.json` Claude Code writes beside a transcript."""
    meta = jsonl_path.with_name(jsonl_path.stem + ".meta.json")
    meta.write_text(json.dumps({"agentType": agent_type}))
    return meta


class Env:
    """A temp project with two Claude config dirs and an empty fake HOME."""

    def __init__(self, test):
        self.tmp = Path(tempfile.mkdtemp())
        test.addCleanup(self._cleanup)
        self.root = self.tmp / "proj"
        self.root.mkdir()
        self.cfg_dirs = [self.tmp / "cfgA", self.tmp / "cfgB"]
        (self.root / "pipeline.toml").write_text(
            '[project]\ntask_pattern = "GH-\\\\d+"\n[transcripts]\nsearch = [%s]\n'
            % ", ".join(json.dumps(str(d)) for d in self.cfg_dirs))
        self.cfg = config.load(self.root)
        home = self.tmp / "home"
        home.mkdir()
        patches = [mock.patch("pathlib.Path.home", return_value=home),
                   mock.patch.dict(os.environ, {}, clear=False)]
        for p in patches:
            p.start()
            test.addCleanup(p.stop)
        os.environ.pop("CLAUDE_CONFIG_DIR", None)
        for d in self.cfg_dirs:
            (d / "projects").mkdir(parents=True)

    def _cleanup(self):
        import shutil
        shutil.rmtree(self.tmp, ignore_errors=True)

    def agent(self, session, name, records, cfg_index=0, raw_tail=None,
              agent_type=None):
        path = (self.cfg_dirs[cfg_index] / "projects" / self.cfg.slug /
                session / "subagents" / f"agent-{name}.jsonl")
        write_jsonl(path, records, raw_tail)
        if agent_type is not None:
            write_meta(path, agent_type)
        return path
