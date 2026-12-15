"""Claude-Code-style Codex statusline provider using newline-delimited MCP over stdio."""

import io
import json
import os
import shutil
import sqlite3
import sys
import tempfile
import time
from contextlib import closing
from datetime import datetime
from pathlib import Path


DB_PATH = os.path.expanduser("~/.codex/state_5.sqlite")
# shortcut: without hook markers, "running" is a guess (child touched in the last N seconds); with the
# SubagentStart/Stop hook (codex-statusline.py --hook) the marker dir is the truth. A crashed Codex leaves
# stale markers, so they expire after MARKER_MAX_AGE_S; upgrade if the snapshot gains a subagent field.
SUBAGENT_WINDOW_S = 30
MARKER_DIR = os.path.expanduser("~/.codex/statusline-agents")
MARKER_MAX_AGE_S = 6 * 3600
URI = "ui://claude-style-statusline/footer"
TOOL = {
    "name": "statusline",
    "title": "Claude-style statusline",
    "description": "Model, git branch, context and rate-limit bars, approval mode.",
    "inputSchema": {"type": "object", "properties": {}},
    "_meta": {
        "openai/ui": {"entrypoints": [{"type": "statusline", "resourceUri": URI}]}
    },
}


def text(s, color=None):
    props = {"color": color} if color else {}
    return {"type": "text", "props": props, "children": [s]}


def row(children):
    return {"type": "row", "props": {"gap": 1}, "children": children}


def bar(pct):
    n = max(0, min(10, round(pct / 10)))
    return "█" * n + "░" * (10 - n)


def usage_color(pct):
    return "green" if pct < 50 else "yellow" if pct < 80 else "red"


def kilo(n):
    return f"{round(n / 1000)}K" if n >= 1000 else str(round(n))


def branch(cwd):
    # shortcut: reads .git/HEAD of cwd only (no parent walk, no worktrees), upgrade if needed
    try:
        with open(os.path.join(cwd, ".git", "HEAD")) as f:
            head = f.read().strip()
    except (OSError, TypeError):
        return None
    return head[16:] if head.startswith("ref: refs/heads/") else head[:7] or None


def reset_text(ts, now):
    left = int(ts - now)
    if left < 0:
        return None
    when = datetime.fromtimestamp(ts)
    h, m = left // 3600, left % 3600 // 60
    if left < 86400:
        return f"{when:%H:%M} ({h}h {m}m)"
    return f"{when:%a %H:%M} ({h // 24}d {h % 24}h)"


def limit_segment(icon, label, window, now):
    if not window or window.get("used_percent") is None:
        return None
    pct = window["used_percent"]
    s = f"[{bar(pct)}] {round(pct)}% used"
    if window.get("resets_at") and (r := reset_text(window["resets_at"], now)):
        s += f" · resets {r}"
    return row([text(f"{icon} {label}:"), text(s, usage_color(pct))])


SUBAGENT_COLS = ("nickname", "role", "title", "first_user_message", "created_at_ms", "tokens_used", "id", "model", "effort")
MAX_AGENT_ROWS = 5
TASK_MAX = 50


def kid_rows(from_where, params):
    """Thread rows as dicts (SUBAGENT_COLS), oldest first; `from_where` must alias threads as t. [] on any failure."""
    try:
        with closing(sqlite3.connect(f"{Path(DB_PATH).as_uri()}?mode=ro", uri=True, timeout=0.2)) as db:
            rows = db.execute(
                "select t.agent_nickname, t.agent_role, t.title, t.first_user_message, t.created_at_ms, "
                f"t.tokens_used, t.id, t.model, t.reasoning_effort {from_where} order by t.created_at_ms, t.id",
                params,
            ).fetchall()
    except Exception:
        return []
    return [dict(zip(SUBAGENT_COLS, r)) for r in rows]


def marker_agents(thread_id, now):
    """Subagents the SubagentStart/Stop hook says are running for this thread; None when the marker dir is absent."""
    if not os.path.isdir(MARKER_DIR):
        return None
    marks = []
    for name in os.listdir(MARKER_DIR):
        try:
            with open(os.path.join(MARKER_DIR, name)) as f:
                m = json.load(f)
            started = m["started_at"]
            if m["session_id"] == thread_id and now * 1000 - started <= MARKER_MAX_AGE_S * 1000:
                marks.append(m)
        except Exception:
            continue
    marks.sort(key=lambda m: (m["started_at"], m.get("agent_id") or ""))
    # a child's rollout file is named rollout-<time>-<thread uuid>.jsonl, so it can name the thread when agent_id doesn't
    ids = {}
    for m in marks:
        ids[m.get("agent_id")] = m
        ids[Path(m.get("rollout_path") or "").stem[-36:]] = m
    found = {k["id"]: k for k in kid_rows(f"from threads t where t.id in ({','.join('?' * len(ids))})", tuple(ids))}
    kids = []
    for m in marks:
        row_ = found.get(m.get("agent_id")) or found.get(Path(m.get("rollout_path") or "").stem[-36:])
        kids.append(row_ or dict(zip(SUBAGENT_COLS, (None, m.get("agent_type"), None, None, m["started_at"], 0, m.get("agent_id"), m.get("model"), None))))
    return kids


def running_subagents(thread_id, now):
    """Running children of this thread (SUBAGENT_COLS dicts), oldest first; [] on any failure."""
    if (kids := marker_agents(thread_id, now)) is not None:
        return kids
    return kid_rows(
        "from thread_spawn_edges e join threads t on t.id = e.child_thread_id "
        "where e.parent_thread_id = ? and e.status = 'open' and t.updated_at_ms >= ?",
        (thread_id, int((now - SUBAGENT_WINDOW_S) * 1000)),
    )


def subagent_segment(kids):
    if not kids:
        return None
    n = len(kids)
    s = f"🤖 {n} subagent{'s' if n != 1 else ''}"
    return text(s, "status-progress")


def fmt_elapsed(secs):
    secs = max(0, int(secs))
    if secs < 60:
        return f"{secs}s"
    if secs < 3600:
        return f"{secs // 60}m {secs % 60:02d}s"
    return f"{secs // 3600}h {secs % 3600 // 60:02d}m"


def fmt_tokens(n):
    n = n or 0
    if n >= 1_000_000:
        return f"{n / 1_000_000:.1f}M"
    return f"{n / 1000:.1f}K" if n >= 1000 else str(n)


def task_label(title, first_message):
    s = " ".join((title or first_message or "").split())
    return s if len(s) <= TASK_MAX else s[: TASK_MAX - 1] + "…"


def agent_segments(kids, now):
    """Inline segments for the bottom block: bold main, one row per subagent (capped), overflow note."""
    if not kids:
        return []
    out = [{"type": "bold", "children": ["● main"]}]
    for k in kids[:MAX_AGENT_ROWS]:
        who = f"○ {k['nickname'] or (k['id'] or '')[:8]}"
        if info := ", ".join(p for p in (k["role"], " ".join(p for p in (k["model"], k["effort"]) if p)) if p):
            who += f" ({info})"
        parts = [text(who, "status-thread")]
        if label := task_label(k["title"], k["first_user_message"]):
            parts.append(text(label))
        stats = f"{fmt_elapsed(now - (k['created_at_ms'] or now * 1000) / 1000)} · {fmt_tokens(k['tokens_used'])}"
        out.append(row(parts + [text(stats, "status-metadata")]))
    if len(kids) > MAX_AGENT_ROWS:
        out.append(text(f"… +{len(kids) - MAX_AGENT_ROWS} more", "status-metadata"))
    return out


def render(state, now=None):
    """Return the UI tree for this resource read's thread."""
    now = time.time() if now is None else now
    thread = state.get("thread", {})
    model = thread.get("model", {})
    segments = []

    name = " ".join(
        p
        for p in (
            model.get("display_name"),
            model.get("reasoning_level"),
            model.get("service_tier_display_name") or model.get("service_tier"),
        )
        if p
    )
    head = []
    if name:
        head.append(text(f"[{name}]", "status-model"))
    if b := branch(thread.get("workspace", {}).get("cwd")):
        head.append(text(f"🌿 {b}", "status-branch"))
    if head:
        segments.append(row(head))

    ctx = thread.get("usage", {}).get("context", {})
    used, size, pct = ctx.get("used_tokens"), ctx.get("context_window_size"), ctx.get("used_percentage")
    if pct is None and used is not None and size:
        pct = used / size * 100
    if pct is not None:
        label = "Ctx:"
        if used is not None and size:
            label += f" {kilo(used)}/{kilo(size)}"
        segments.append(
            row([text(label), text(f"[{bar(pct)}] {round(pct)}%", usage_color(pct))])
        )

    limits = state.get("account", {}).get("rate_limits") or []
    snap = limits[0] if limits else {}
    for seg in (
        limit_segment("⏳", "Session Limit", snap.get("primary_limit"), now),
        limit_segment("🗓️", "Weekly Limit", snap.get("secondary_limit"), now),
    ):
        if seg:
            segments.append(seg)

    approval = thread.get("approval")
    if approval and approval.get("policy"):
        segments.append(text(f"⏵⏵ approval: {approval['policy']}", "status-mode"))
    kids = running_subagents(thread["id"], now) if thread.get("id") else []
    if seg := subagent_segment(kids):
        segments.append(seg)

    # shortcut: one wrapping line with `|` separators; Codex 0.173 drops "\n" in text leaves, so real rows
    # wait for a Codex release with `col` / newline splitting, then agent_segments can go on their own lines.
    children = []
    for seg in segments + agent_segments(kids, now):
        if children:
            children.append(text("|", "status-metadata"))
        children.append(seg)
    return {"type": "row", "props": {"gap": 1, "wrap": "wrap"}, "children": children}


def respond(method, params):
    if method == "initialize":
        return {
            "protocolVersion": "2025-06-18",
            "capabilities": {"tools": {}, "resources": {}},
            "serverInfo": {"name": "claude-style-statusline", "version": "1.0"},
        }
    if method == "ping":
        return {}
    if method == "tools/list":
        return {"tools": [TOOL]}
    if method == "tools/call":
        if params.get("name") != TOOL["name"]:
            raise ValueError("Unknown tool name")
        return {
            "content": [{"type": "text", "text": f"The statusline resource is {URI}."}]
        }
    if method == "resources/list":
        return {
            "resources": [
                {"name": "footer", "uri": URI, "mimeType": "application/json"}
            ]
        }
    if method == "resources/templates/list":
        return {"resourceTemplates": []}
    if method == "resources/read":
        if params.get("uri") != URI:
            raise ValueError("Unknown resource URI")
        state = params.get("_meta", {}).get("com.openai/codex-statusline-state", {})
        return {
            "contents": [
                {
                    "uri": URI,
                    "mimeType": "application/json",
                    "text": json.dumps(render(state), ensure_ascii=False),
                }
            ]
        }
    raise KeyError(method)


def main():
    for line in sys.stdin.buffer:
        reply = {"jsonrpc": "2.0", "id": None}
        try:
            request = json.loads(line)
            if not isinstance(request, dict) or not isinstance(
                request.get("method"), str
            ):
                reply["error"] = {"code": -32600, "message": "Invalid request"}
            elif "id" not in request:
                continue
            else:
                reply["id"] = request["id"]
                reply["result"] = respond(request["method"], request.get("params", {}))
        except json.JSONDecodeError:
            reply["error"] = {"code": -32700, "message": "Parse error"}
        except KeyError:
            reply["error"] = {"code": -32601, "message": "Method not found"}
        except (TypeError, ValueError, AttributeError):
            reply["error"] = {"code": -32602, "message": "Invalid parameters"}
        print(json.dumps(reply), flush=True)


def hook():
    """Codex SubagentStart/SubagentStop hook: one marker file per running subagent.

    Never blocks or breaks Codex: exits 0 with no output on any error. Stores ids and model only, never message text.
    """
    try:
        data = json.load(sys.stdin)
        agent_id = data.get("agent_id")
        # agent_id becomes a file name, so reject anything that is not a plain string without separators
        if not isinstance(agent_id, str) or not agent_id or "/" in agent_id or "\\" in agent_id or agent_id.startswith("."):
            return
        path = os.path.join(MARKER_DIR, agent_id + ".json")
        if data.get("hook_event_name") == "SubagentStop":
            if os.path.exists(path):
                os.remove(path)
            return
        if data.get("hook_event_name") != "SubagentStart":
            return
        marker = {
            "agent_id": agent_id,
            "agent_type": data.get("agent_type"),
            "model": data.get("model"),
            "session_id": data.get("session_id"),
            "started_at": int(time.time() * 1000),
            # start payload's transcript_path is the child's rollout; its file name carries the child thread id
            "rollout_path": data.get("transcript_path"),
        }
        os.makedirs(MARKER_DIR, exist_ok=True)
        tmp = path + ".tmp"
        with open(tmp, "w") as f:
            json.dump(marker, f)
        os.replace(tmp, path)
    except BaseException:
        pass
    finally:
        sys.exit(0)


def self_test():
    now = 1_000_000_000
    full = {
        "account": {"rate_limits": [{
            "limit_id": "codex", "limit_name": None,
            "primary_limit": {"used_percent": 2, "window_minutes": 300, "resets_at": now + 4 * 3600 + 31 * 60},
            "secondary_limit": {"used_percent": 82, "window_minutes": 10080, "resets_at": now + 3 * 86400 + 17 * 3600},
        }]},
        "thread": {
            "model": {"display_name": "gpt-6.2-Astra", "reasoning_level": "medium", "service_tier": "fast"},
            "workspace": {"cwd": "/tmp/project"},
            "usage": {"context": {"used_tokens": 56000, "context_window_size": 258000, "used_percentage": 22}},
            "approval": {"policy": "on-request", "reviewer": "user"},
        },
    }
    out = json.dumps(render(full, now), ensure_ascii=False)
    assert bar(22) == "██░░░░░░░░" and "[██░░░░░░░░] 22%" in out
    assert "56K/258K" in out and "[████████░░] 82% used" in out
    assert "approval: on-request" in out and "[gpt-6.2-Astra medium fast]" in out
    assert "None" not in out
    noreset = {"account": {"rate_limits": [{"primary_limit": {"used_percent": 5, "window_minutes": None, "resets_at": None}}]}}
    for empty in ({}, {"thread": {}, "account": {}}, noreset):
        assert "None" not in json.dumps(render(empty, now))
    assert "resets" not in json.dumps(render(noreset, now)) and "5% used" in json.dumps(render(noreset, now))
    assert render({}, now)["children"] == []

    def flat(el):
        if isinstance(el, str):
            return el
        return (" " * el.get("props", {}).get("gap", 0)).join(flat(c) for c in el["children"] if c is not None)

    def measure(el, depth=0):
        if not isinstance(el, dict):
            return 1, depth
        parts = [measure(c, depth + 1) for c in el["children"] if c is not None]
        return 1 + sum(n for n, _ in parts), max([depth] + [d for _, d in parts])

    assert [fmt_elapsed(x) for x in (21, 65, 3720)] == ["21s", "1m 05s", "1h 02m"]
    assert [fmt_tokens(x) for x in (102_800, 1_200_000, 950)] == ["102.8K", "1.2M", "950"]
    assert task_label("a  b\n c", None) == "a b c" and task_label(None, "from first") == "from first"
    long = task_label("x" * 80, None)
    assert len(long) == 50 and long.endswith("…") and task_label("y" * 50, None) == "y" * 50

    global DB_PATH, MARKER_DIR
    real_db, real_marks, scratch = DB_PATH, MARKER_DIR, tempfile.mkdtemp()
    MARKER_DIR = os.path.join(scratch, "no-agents")  # heuristic tests below run without a marker dir
    test_db = os.path.join(scratch, "statusline-selftest.sqlite")
    ms = now * 1000

    def add(db, child, parent="P", status="open", age_s=0, **cols):
        db.execute("insert into thread_spawn_edges values (?,?,?)", (parent, child, status))
        row_ = {"id": child, "updated_at_ms": ms - age_s * 1000, **cols}
        db.execute(f"insert into threads({','.join(row_)}) values ({','.join('?' * len(row_))})", tuple(row_.values()))

    with closing(sqlite3.connect(test_db)) as db:
        db.execute("create table thread_spawn_edges(parent_thread_id TEXT, child_thread_id TEXT PRIMARY KEY, status TEXT)")
        db.execute(
            "create table threads(id TEXT, agent_nickname TEXT, agent_role TEXT, title TEXT, first_user_message TEXT, "
            "created_at_ms INTEGER, tokens_used INTEGER, updated_at_ms INTEGER, model TEXT, reasoning_effort TEXT)"
        )
        base = dict(agent_role="explorer", title="Find the statusline config", first_user_message="first msg",
                    created_at_ms=ms - 21_000, tokens_used=102_800, model="gpt-6.2-sol", reasoning_effort="medium")
        add(db, "fresh", age_s=5, agent_nickname="Aristotle", **base)
        add(db, "stale", age_s=120, agent_nickname="Lagrange", **base)
        add(db, "closed", status="closed", age_s=5, agent_nickname="Euler", **base)
        add(db, "other", parent="Q", age_s=5, agent_nickname="Gauss", **base)
        db.commit()
    try:
        DB_PATH = test_db
        sub = json.dumps(render({"thread": {"id": "P"}}, now), ensure_ascii=False)
        assert "🤖 1 subagent" in sub and "subagents" not in sub
        for gone in ("Lagrange", "Euler", "Gauss"):
            assert gone not in sub
        one = flat(render({"thread": {"id": "P"}}, now))
        assert "● main | ○ Aristotle (explorer, gpt-6.2-sol medium) Find the statusline config 21s · 102.8K" in one
        none = render({"thread": {"id": "none"}}, now)
        assert "subagent" not in json.dumps(none) and "● main" not in flat(none)
        with closing(sqlite3.connect(test_db)) as db:
            add(db, "f2", first_user_message="  multi\n line   prompt ", created_at_ms=ms - 10_000)
            add(db, "n0", agent_nickname="N0", agent_role="worker", title="t" * 80, created_at_ms=ms - 5_000,
                tokens_used=1_200_000, model="gpt-6.2-sol")
            add(db, "n1", agent_nickname="N1", agent_role="worker", created_at_ms=ms - 4_000, reasoning_effort="high")
            add(db, "n2", agent_nickname="N2", created_at_ms=ms - 3_000, model="m", reasoning_effort="low")
            db.commit()
        many = json.dumps(render({"thread": {"id": "P"}}, now), ensure_ascii=False)
        assert "🤖 5 subagents" in many and "(Aristotle" not in many
        five = flat(render({"thread": {"id": "P"}}, now))
        assert "○ f2 multi line prompt 10s · 0" in five and "○ f2 (" not in five  # NULL role/model/effort: no parens
        assert "○ N0 (worker, gpt-6.2-sol) " in five and "○ N1 (worker, high) " in five and "○ N2 (m low) " in five
        assert "None" not in five and "()" not in five and ", )" not in five and "more" not in five
        with closing(sqlite3.connect(test_db)) as db:
            for i in (3, 4):
                add(db, f"n{i}", agent_nickname=f"N{i}", agent_role="worker", title="T", created_at_ms=ms - 1_000 + i, tokens_used=1_200_000)
            db.commit()
        tree7 = render({**full, "thread": {**full["thread"], "id": "P"}}, now)
        flat7 = flat(tree7)
        nodes, depth = measure(tree7)
        assert "\n" not in flat7 and "\\n" not in json.dumps(tree7)
        assert flat7.count("○ ") == 5 and flat7.endswith("| … +2 more") and "🤖 7 subagents" in flat7
        assert nodes <= 256 and depth <= 16 and len(json.dumps(tree7, ensure_ascii=False)) < 16 * 1024
        assert tree7["props"] == {"gap": 1, "wrap": "wrap"}
        DB_PATH = os.path.join(scratch, "missing.sqlite")
        assert "subagent" not in json.dumps(render({"thread": {"id": "P"}}, now))
        DB_PATH = test_db
        # marker-dir mode: only this session's fresh markers, DB names joined by agent_id or rollout uuid
        child_uuid = "0198aaaa-bbbb-cccc-dddd-eeeeffff0001"
        with closing(sqlite3.connect(test_db)) as db:
            add(db, child_uuid, agent_nickname="Hopper", agent_role="worker", title="Joined by rollout", created_at_ms=ms - 8_000, tokens_used=5_000)
            db.commit()
        MARKER_DIR = os.path.join(scratch, "agents")
        os.mkdir(MARKER_DIR)

        def mark(agent_id, session="M", age_s=10, **extra):
            m = {"agent_id": agent_id, "agent_type": "default", "model": "gpt-x", "session_id": session, "started_at": ms - age_s * 1000, **extra}
            with open(os.path.join(MARKER_DIR, agent_id + ".json"), "w") as f:
                json.dump(m, f)

        mark("fresh", age_s=21)  # DB row "fresh" (Aristotle) matches by agent_id
        mark("rolled", age_s=8, rollout_path=f"/x/rollout-2026-12-02T10-00-00-{child_uuid}.jsonl")
        mark("nodb", age_s=5, agent_type="explorer", model="gpt-6.2-mini")
        mark("old", age_s=MARKER_MAX_AGE_S + 60)
        mark("elsewhere", session="Q")
        with open(os.path.join(MARKER_DIR, "broken.json"), "w") as f:
            f.write("{not json")
        mk = flat(render({"thread": {"id": "M"}}, now))
        assert "🤖 3 subagents" in mk and "old" not in mk.replace("Joined", "").replace("explorer", "") and "elsewhere" not in mk
        assert "○ Aristotle (explorer, gpt-6.2-sol medium) Find the statusline config 21s · 102.8K" in mk
        assert "○ Hopper (worker) Joined by rollout 8s · 5.0K" in mk
        assert "○ nodb (explorer, gpt-6.2-mini) 5s · 0" in mk and "None" not in mk
        # an empty marker dir means nothing is running, not "fall back to the guess"
        for name in os.listdir(MARKER_DIR):
            os.remove(os.path.join(MARKER_DIR, name))
        assert "subagent" not in json.dumps(render({"thread": {"id": "P"}}, now))
        # hook mode: start writes the marker, stop removes it, bad JSON and bad ids exit 0 quietly
        MARKER_DIR = os.path.join(scratch, "hook-agents")

        def run_hook(payload):
            real_stdin, sys.stdin = sys.stdin, io.StringIO(payload if isinstance(payload, str) else json.dumps(payload))
            try:
                hook()
            except SystemExit as e:
                assert e.code == 0
            else:
                raise AssertionError("hook must exit")
            finally:
                sys.stdin = real_stdin

        hook_marker = os.path.join(MARKER_DIR, "a1.json")
        run_hook({"hook_event_name": "SubagentStart", "agent_id": "a1", "agent_type": "explorer", "model": "m",
                  "session_id": "S", "transcript_path": "/x/r.jsonl"})
        with open(hook_marker) as f:
            assert json.load(f)["rollout_path"] == "/x/r.jsonl"
        run_hook({"hook_event_name": "SubagentStop", "agent_id": "a1"})
        assert not os.path.exists(hook_marker)
        run_hook("{not json")
        run_hook({"hook_event_name": "SubagentStart", "agent_id": "../evil"})
        assert os.listdir(MARKER_DIR) == []
    finally:
        DB_PATH, MARKER_DIR = real_db, real_marks
        shutil.rmtree(scratch, ignore_errors=True)
    print(sub)
    print(out)
    print(f"nodes={nodes} depth={depth}")
    print(flat7)
    print("self-test ok")


if __name__ == "__main__":
    if "--self-test" in sys.argv:
        self_test()
    elif "--hook" in sys.argv:
        hook()
    else:
        main()
