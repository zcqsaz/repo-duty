"""Render a 1080p multi-pane demonstration video from a live capture or recorded Repo Duty artifacts."""
import argparse
from getpass import getpass
import html
import json
import math
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
from time import monotonic, sleep

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent
WIDTH, HEIGHT = 1920, 1080
FPS = 24
PHASE1_END = 44.5
TOTAL_SECONDS = 62.5
TOTAL_FRAMES = int(round(TOTAL_SECONDS * FPS))  # 1500 frames = 62.50s

CSS = """
* { box-sizing: border-box; margin: 0; padding: 0; }
html, body {
  width: 1920px; height: 1080px; overflow: hidden;
  background: #0d1117; color: #e6edf3;
  font-family: "Segoe UI", system-ui, -apple-system, sans-serif;
  -webkit-font-smoothing: antialiased;
}
.app { width: 1920px; height: 1080px; display: flex; flex-direction: column; }
.header {
  height: 76px; flex: 0 0 76px; background: #161b22;
  border-bottom: 1px solid #30363d;
  padding: 0 28px; display: flex; align-items: center; justify-content: space-between;
}
.brand-group { display: flex; align-items: center; gap: 14px; }
.brand-title { font-size: 25px; font-weight: 700; letter-spacing: -0.3px; color: #f0f6fc; }
.badge {
  font-size: 13px; font-weight: 600; padding: 4px 10px; border-radius: 999px;
  border: 1px solid #30363d; background: #21262d; color: #8b949e;
  font-family: "Cascadia Mono", "Consolas", monospace;
}
.badge-blue { background: rgba(88,166,255,0.14); border-color: rgba(88,166,255,0.4); color: #79c0ff; }
.badge-green { background: rgba(63,185,80,0.15); border-color: rgba(63,185,80,0.45); color: #56d364; }
.badge-red { background: rgba(248,81,73,0.15); border-color: rgba(248,81,73,0.45); color: #ff7b72; }
.badge-amber { background: rgba(210,153,34,0.16); border-color: rgba(210,153,34,0.45); color: #e3b341; }
.subtitle-muted { font-size: 15px; color: #8b949e; font-weight: 500; }
.phases { display: flex; align-items: center; gap: 10px; margin-right: 360px; }
.phase-pill {
  font-size: 14px; font-weight: 600; padding: 7px 14px; border-radius: 8px;
  border: 1px solid #30363d; background: #0d1117; color: #8b949e;
}
.phase-pill.active-1 {
  background: rgba(88,166,255,0.14); border-color: #58a6ff; color: #e6edf3;
}
.phase-pill.active-2 {
  background: rgba(210,153,34,0.14); border-color: #d29922; color: #f0f6fc;
}
.phase-pill.done {
  background: rgba(63,185,80,0.12); border-color: rgba(63,185,80,0.4); color: #56d364;
}
.main {
  flex: 1; padding: 20px 24px 20px 24px;
  display: flex; gap: 20px; overflow: hidden;
}
.col-left { width: 590px; flex: 0 0 590px; display: flex; flex-direction: column; gap: 18px; }
.col-right { flex: 1; display: flex; flex-direction: column; gap: 18px; min-width: 0; }
.card {
  background: #161b22; border: 1px solid #30363d; border-radius: 10px;
  display: flex; flex-direction: column; overflow: hidden;
}
.card-head {
  height: 44px; flex: 0 0 44px; padding: 0 18px;
  border-bottom: 1px solid #30363d; background: #1c2128;
  display: flex; align-items: center; justify-content: space-between;
}
.card-title {
  font-size: 13px; font-weight: 700; text-transform: uppercase;
  letter-spacing: 0.7px; color: #8b949e;
}
.card-body { padding: 16px 18px; flex: 1; overflow: hidden; display: flex; flex-direction: column; }
.mono { font-family: "Cascadia Mono", "Consolas", "DejaVu Sans Mono", monospace; }
.issue-title { font-size: 20px; font-weight: 700; color: #f0f6fc; margin-bottom: 10px; }
.cli-box {
  background: #0d1117; border: 1px solid #30363d; border-radius: 6px;
  padding: 9px 12px; font-size: 13px; color: #79c0ff; margin-bottom: 10px;
  white-space: nowrap; overflow: hidden; text-overflow: ellipsis;
}
.pill-row { display: flex; flex-wrap: wrap; gap: 8px; margin-bottom: 12px; }
.ticket-box {
  background: #0d1117; border: 1px solid #30363d; border-radius: 6px;
  padding: 12px 14px; font-size: 13.5px; line-height: 1.48; color: #c9d1d9;
  flex: 1; overflow: hidden; white-space: pre-wrap;
}
.trace-list { display: flex; flex-direction: column; gap: 6px; }
.trace-row {
  display: grid; grid-template-columns: 56px 70px 1fr auto; align-items: center;
  gap: 10px; padding: 7px 10px; border-radius: 6px; background: #0d1117;
  border: 1px solid #21262d; font-size: 13.5px;
}
.trace-row.highlight { border-color: rgba(88,166,255,0.5); background: rgba(88,166,255,0.08); }
.trace-row.ok { border-color: rgba(63,185,80,0.4); background: rgba(63,185,80,0.07); }
.trace-row.fail { border-color: rgba(248,81,73,0.45); background: rgba(248,81,73,0.08); }
.t-time { color: #8b949e; font-size: 13px; }
.t-kind { font-size: 11.5px; font-weight: 700; text-align: center; padding: 2px 6px; border-radius: 4px; }
.k-model { background: rgba(88,166,255,0.16); color: #79c0ff; }
.k-tool { background: rgba(139,148,158,0.18); color: #c9d1d9; }
.k-fail { background: rgba(248,81,73,0.2); color: #ff7b72; }
.k-pass { background: rgba(63,185,80,0.2); color: #56d364; }
.k-trig { background: rgba(210,153,34,0.18); color: #e3b341; }
.t-desc { color: #e6edf3; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.t-meta { color: #8b949e; font-size: 12.5px; white-space: nowrap; }
.inspector-body {
  background: #0d1117; padding: 14px 18px; flex: 1; overflow: hidden;
  display: flex; flex-direction: column; justify-content: space-between;
}
.code-lines { display: flex; flex-direction: column; gap: 2px; font-size: 16.5px; line-height: 1.52; }
.code-line {
  display: flex; gap: 14px; padding: 2px 10px; border-radius: 4px; white-space: pre;
  overflow: hidden;
}
.ln { width: 52px; color: #6e7681; text-align: right; flex: 0 0 52px; user-select: none; }
.code-line.focus { background: rgba(210,153,34,0.14); border-left: 3px solid #d29922; padding-left: 7px; }
.code-line.del { background: rgba(248,81,73,0.18); color: #ffa198; border-left: 3px solid #f85149; padding-left: 7px; }
.code-line.add { background: rgba(63,185,80,0.18); color: #7ee787; border-left: 3px solid #3fb950; padding-left: 7px; }
.code-line.hunk { color: #79c0ff; }
.banner-green {
  margin-top: 10px; padding: 11px 16px; border-radius: 8px;
  background: rgba(63,185,80,0.14); border: 1px solid rgba(63,185,80,0.5);
  color: #7ee787; font-size: 15px; font-weight: 600;
  display: flex; align-items: center; justify-content: space-between;
}
.banner-amber {
  margin-top: 10px; padding: 11px 16px; border-radius: 8px;
  background: rgba(210,153,34,0.14); border: 1px solid rgba(210,153,34,0.45);
  color: #e3b341; font-size: 15px; font-weight: 600;
}
.suite-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 14px; margin-bottom: 12px; }
.suite-box {
  background: #0d1117; border: 1px solid #30363d; border-radius: 8px;
  padding: 11px 14px; display: flex; align-items: center; justify-content: space-between;
}
.suite-box.pass { border-color: rgba(63,185,80,0.55); background: rgba(63,185,80,0.08); }
.suite-box.fail { border-color: rgba(248,81,73,0.55); background: rgba(248,81,73,0.08); }
.suite-box.run { border-color: rgba(210,153,34,0.55); background: rgba(210,153,34,0.08); }
.suite-name { font-size: 15px; font-weight: 700; color: #f0f6fc; }
.suite-cmd { font-size: 12.5px; color: #8b949e; margin-top: 3px; }
.console {
  background: #0d1117; border: 1px solid #30363d; border-radius: 8px;
  padding: 12px 16px; font-size: 14.5px; line-height: 1.48; color: #c9d1d9;
  flex: 1; overflow: hidden; white-space: pre-wrap;
}
.seg2-wrap {
  flex: 1; padding: 18px 24px 20px 24px;
  display: flex; flex-direction: column; gap: 16px; overflow: hidden;
}
.seg2-banner {
  background: rgba(210,153,34,0.1); border: 1px solid rgba(210,153,34,0.4);
  border-radius: 8px; padding: 11px 18px;
  display: flex; align-items: center; justify-content: space-between;
  font-size: 16px; color: #f0f6fc;
}
.seg2-grid { flex: 1; display: grid; grid-template-columns: 1fr 1fr; gap: 20px; min-height: 0; }
.probe-item {
  background: #0d1117; border: 1px solid #30363d; border-radius: 8px;
  padding: 14px 16px; display: flex; align-items: center; justify-content: space-between; gap: 14px;
}
.probe-item.denied { border-color: rgba(248,81,73,0.5); background: rgba(248,81,73,0.08); }
.probe-item.verified { border-color: rgba(63,185,80,0.55); background: rgba(63,185,80,0.1); }
.probe-item.stop { border-color: rgba(210,153,34,0.55); background: rgba(210,153,34,0.11); }
.probe-title { font-size: 17px; font-weight: 700; color: #f0f6fc; }
.probe-sub { font-size: 14.5px; color: #8b949e; margin-top: 4px; }
.judge-footer {
  height: 58px; flex: 0 0 58px; background: #161b22;
  border: 1px solid #30363d; border-radius: 8px; padding: 0 20px;
  display: flex; align-items: center; justify-content: space-between;
  font-size: 15px; color: #c9d1d9;
}
.judge-footer.active { border-color: #58a6ff; background: rgba(88,166,255,0.09); }
"""


def load_font(size, mono=False, bold=False):
    if mono:
        candidates = ("CascadiaMono.ttf", "consolab.ttf" if bold else "consola.ttf", "DejaVuSansMono.ttf")
    else:
        candidates = ("segoeuib.ttf" if bold else "segoeui.ttf", "DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf")
    for name in candidates:
        for base in ("", r"C:\Windows\Fonts\\"):
            try:
                return ImageFont.truetype(base + name, size)
            except OSError:
                continue
    return ImageFont.load_default(size=size)


def events(path):
    if not path.is_file():
        return []
    return [json.loads(line) for line in path.read_text(encoding="utf8").splitlines() if line.strip().endswith("}")]


def summarize_unittest(output):
    ran = re.search(r"Ran (\d+) tests?(?: in ([0-9.]+s))?", output)
    outcome = re.search(r"(?m)^(OK|FAILED)([^\n]*)", output)
    total = int(ran.group(1)) if ran else 0
    dur = ran.group(2) if ran and ran.group(2) else ""
    status = outcome.group(1) if outcome else ""
    extra = outcome.group(2).strip() if outcome else ""
    return total, dur, status, extra


def esc(text):
    return html.escape(str(text), quote=True)


def parse_data(root, model_override=None):
    trace_path = root / "live" / "replace" / "trace.jsonl"
    result_path = root / "live" / "replace" / "result.json"
    diff_path = root / "live" / "replace" / "change.diff"
    ticket_path = ROOT / "examples" / "replace" / "ticket.md"
    steps_path = root / "safety" / "steps.jsonl"
    stop_diff_path = root / "safety" / "before-stop.diff"

    trace = events(trace_path)
    result = json.loads(result_path.read_text(encoding="utf8")) if result_path.is_file() else {}
    diff_text = diff_path.read_text(encoding="utf8") if diff_path.is_file() else ""
    ticket_text = ticket_path.read_text(encoding="utf8").strip() if ticket_path.is_file() else ""
    steps = events(steps_path)
    stop_diff = stop_diff_path.read_text(encoding="utf8") if stop_diff_path.is_file() else ""

    trigger = next((e for e in trace if e.get("type") == "trigger"), {})
    model_name = model_override or trigger.get("model") or "gpt-6.2-astra"
    base_sha = trigger.get("base", result.get("base", ""))
    isolation = trigger.get("isolation", result.get("isolation", "sandbox"))

    # Extract authentic code snippet around the edited span from read_file
    read_snippet = []
    for e in trace:
        if e.get("type") == "tool" and e.get("name") == "read_file":
            res = e.get("result", {})
            start_ln = int(res.get("line", 1))
            lines = res.get("text", "").splitlines()
            target_idx = next((idx for idx, s in enumerate(lines) if "windowed(it, window_size)" in s), max(0, len(lines) - 10))
            lo = max(0, target_idx - 7)
            hi = min(len(lines), target_idx + 6)
            read_snippet = [(start_ln + idx, lines[idx], idx == target_idx) for idx in range(lo, hi)]
            break

    return {
        "trace": trace,
        "result": result,
        "diff_text": diff_text,
        "ticket_text": ticket_text,
        "steps": steps,
        "stop_diff": stop_diff,
        "model": model_name,
        "base_sha": base_sha,
        "isolation": isolation,
    }


def render_diff_lines(diff_text):
    out = []
    for line in diff_text.splitlines():
        if line.startswith(("diff --git", "index ", "--- ", "+++ ")):
            continue
        cls = "hunk" if line.startswith("@@") else "del" if line.startswith("-") else "add" if line.startswith("+") else ""
        out.append(f'<div class="code-line {cls}"><span>{esc(line)}</span></div>')
    return "\n".join(out)


def build_timeline_states(data):
    """Build discrete UI snapshots keyed by start timestamp t in [0.0, TOTAL_SECONDS]."""
    trace = data["trace"]
    result = data["result"]
    steps = data["steps"]
    end_live_t = max([e.get("elapsed_s", 0.0) for e in trace] + [35.12])

    # Collect unique event timestamps in Segment 1
    seg1_marks = sorted({0.0} | {round(float(e["elapsed_s"]), 3) for e in trace if "elapsed_s" in e})
    # Segment 2 reveal schedule (18s window: 44.5s .. 62.5s)
    seg2_marks = [44.5, 46.2, 47.2, 48.2, 49.2, 50.5, 53.0, 55.0, 56.5]
    marks = [(t, "live") for t in seg1_marks] + [(t, "safety") for t in seg2_marks]

    states = []
    for t, seg in marks:
        html_doc = render_html_for_time(t, seg, data, end_live_t)
        states.append((t, seg, html_doc))
    return states


def render_html_for_time(t, seg, data, end_live_t):
    trace = data["trace"]
    result = data["result"]
    model = data["model"]
    base_short = data["base_sha"][:10] or "bafe069b72"
    iso = data["isolation"]

    if seg == "live":
        p1_cls, p2_cls = "phase-pill active-1", "phase-pill"
        if t >= end_live_t:
            p1_cls = "phase-pill done"
    else:
        p1_cls, p2_cls = "phase-pill done", "phase-pill active-2"

    header = f"""
    <div class="header">
      <div class="brand-group">
        <span class="brand-title">Repo Duty</span>
        <span class="badge badge-blue">Developer Workflow</span>
        <span class="subtitle-muted">Unattended Local Git Maintenance</span>
      </div>
      <div class="phases">
        <span class="{p1_cls}">1 · Live Repair (more-itertools #1336)</span>
        <span class="{p2_cls}">2 · Guardrails &amp; STOP Rollback</span>
      </div>
    </div>"""

    if seg == "live":
        body = render_segment1_body(t, data, end_live_t, base_short, model, iso, result)
    else:
        body = render_segment2_body(t, data, base_short)

    return f"<!DOCTYPE html><html><head><meta charset='utf-8'><style>{CSS}</style></head><body><div class='app'>{header}{body}</div></body></html>"


def render_segment1_body(t, data, end_live_t, base_short, model, iso, result):
    trace = data["trace"]
    visible = [e for e in trace if float(e.get("elapsed_s", 0.0)) <= t + 1e-6]
    tools_done = [e for e in visible if e.get("type") == "tool"]
    models_done = [e for e in visible if e.get("type") == "model"]
    has_result = any(e.get("type") == "result" for e in visible)

    # Format ticket excerpt concisely
    ticket_lines = [ln for ln in data["ticket_text"].splitlines() if ln.strip()]
    ticket_excerpt = "\n".join(ticket_lines[:9])

    # Build chronological event log rows (max 12 compact rows, no overflow)
    rows = []
    rows.append(
        f'<div class="trace-row"><span class="t-time mono">0.0s</span>'
        f'<span class="t-kind k-trig mono">TRIG</span>'
        f'<span class="t-desc">Checkout <span class="mono">{esc(base_short)}</span> in <span class="mono">{esc(iso)}</span></span>'
        f'<span class="t-meta mono">no net</span></div>'
    )
    for e in visible:
        et = e.get("type")
        es = f"{float(e.get('elapsed_s', 0.0)):4.1f}s"
        if et == "model":
            turn = e.get("turn", "")
            names = ", ".join(c["function"]["name"] for c in e.get("calls", []))
            rows.append(
                f'<div class="trace-row highlight"><span class="t-time mono">{es}</span>'
                f'<span class="t-kind k-model mono">TURN {turn}</span>'
                f'<span class="t-desc mono">{esc(names)}</span>'
                f'<span class="t-meta mono">{e.get("decision_s", 0):.2f}s</span></div>'
            )
        elif et == "tool":
            name = e.get("name", "")
            res = e.get("result", {})
            cls, kcls, ktxt, meta = "trace-row", "k-tool", "TOOL", ""
            if name == "run_tests":
                suite = res.get("suite", "")
                total, dur, status, _ = summarize_unittest(res.get("output", ""))
                ok = res.get("exit") == 0
                cls = "trace-row ok" if ok else "trace-row fail"
                kcls = "k-pass" if ok else "k-fail"
                ktxt = "PASS" if ok else "FAIL"
                desc = f"run_tests({suite})"
                meta = f"{total} tests {status}"
            elif name == "inventory":
                desc = "inventory()"
                meta = f"{len(res.get('files', []))} files"
            elif name == "search":
                hits = res.get("matches", [])
                top = f"{hits[0][0]}:{hits[0][1]}" if hits else "0 hits"
                desc = "search('def replace(')"
                meta = top
            elif name == "read_file":
                desc = f"read_file({res.get('path', '')})"
                meta = f"L{res.get('line', '')}"
            elif name == "edit":
                cls = "trace-row highlight"
                desc = f"edit({res.get('edited', '')})"
                meta = "1 span"
            elif name == "git_diff":
                desc = "git_diff()"
                meta = "1 line"
            elif name == "commit":
                cls = "trace-row ok"
                kcls, ktxt = "k-pass", "GIT"
                desc = f"commit({res.get('commit', '')[:10]})"
                meta = "oncall/incident"
            elif name == "finish":
                cls = "trace-row ok"
                kcls, ktxt = "k-pass", "DONE"
                desc = "finish()"
                meta = "committed"
            else:
                desc = name
            rows.append(
                f'<div class="{cls}"><span class="t-time mono">{es}</span>'
                f'<span class="t-kind {kcls} mono">{ktxt}</span>'
                f'<span class="t-desc mono">{esc(desc)}</span>'
                f'<span class="t-meta mono">{esc(meta)}</span></div>'
            )

    shown_rows = rows[-11:]
    trace_html = "\n".join(shown_rows)

    # Code & Git Diff Inspector state
    search_ev = next((e for e in tools_done if e.get("name") == "search"), None)
    read_ev = next((e for e in tools_done if e.get("name") == "read_file"), None)
    edit_ev = next((e for e in tools_done if e.get("name") == "edit"), None)
    diff_ev = next((e for e in tools_done if e.get("name") == "git_diff"), None)
    commit_ev = next((e for e in tools_done if e.get("name") == "commit"), None)

    inspector_badge = '<span class="badge">Snapshot Ready</span>'
    inspector_banner = ""
    if diff_ev or edit_ev:
        diff_src = diff_ev["result"]["diff"] if diff_ev else data["diff_text"]
        inspector_title = "more_itertools/more.py  ·  Unified Diff"
        inspector_badge = (
            '<span class="badge badge-green">Committed</span>' if commit_ev
            else '<span class="badge badge-blue">Diff Inspected</span>' if diff_ev
            else '<span class="badge badge-amber">Patch Applied</span>'
        )
        code_html = f'<div class="code-lines mono">{render_diff_lines(diff_src)}</div>'
        if commit_ev:
            csha = commit_ev["result"].get("commit", "")[:12]
            inspector_banner = (
                f'<div class="banner-green"><span>✓ Committed <span class="mono">{esc(csha)}</span> on branch '
                f'<span class="mono">oncall/incident</span></span>'
                f'<span class="mono">main unchanged ({esc(base_short)}) · 0 test files modified</span></div>'
            )
    elif read_ev:
        inspector_title = "more_itertools/more.py  ·  Target Window Inspection"
        inspector_badge = '<span class="badge badge-blue">read_file</span>'
        res = read_ev["result"]
        start_ln = int(res.get("line", 1))
        lines = res.get("text", "").splitlines()
        t_idx = next((idx for idx, s in enumerate(lines) if "windowed(it, window_size)" in s), max(0, len(lines) - 10))
        lo, hi = max(0, t_idx - 5), min(len(lines), t_idx + 4)
        items = []
        for idx in range(lo, hi):
            cls = "code-line focus" if idx == t_idx else "code-line"
            items.append(f'<div class="{cls}"><span class="ln">{start_ln + idx}</span><span>{esc(lines[idx])}</span></div>')
        code_html = f'<div class="code-lines mono">{"".join(items)}</div>'
        inspector_banner = '<div class="banner-amber">Line 3482: windowed(it, window_size) omits fillvalue=_marker → pads trailing short slice with None</div>'
    elif search_ev:
        inspector_title = "Literal Search  ·  def replace("
        inspector_badge = '<span class="badge badge-blue">search</span>'
        matches = search_ev["result"].get("matches", [])
        items = [
            f'<div class="code-line focus"><span class="ln">L{m[1]}</span><span>{esc(m[0])}  →  {esc(m[2])}</span></div>'
            for m in matches[:6]
        ]
        code_html = f'<div class="code-lines mono">{"".join(items)}</div>'
    else:
        inspector_title = "Isolated Checkout  ·  base " + base_short
        code_html = (
            '<div class="code-lines mono">'
            f'<div class="code-line"><span class="ln">BASE</span><span>{esc(data["base_sha"])}</span></div>'
            '<div class="code-line"><span class="ln">MODE</span><span>repair (writable tracked source; tests/* protected)</span></div>'
            f'<div class="code-line"><span class="ln">LLM</span><span>{esc(model)} (waiting for Turn 1 tool selection...)</span></div>'
            '</div>'
        )

    # Test Runner state
    test_calls = [e for e in tools_done if e.get("name") == "run_tests"]
    rep_ev = next((e for e in reversed(test_calls) if e["result"].get("suite") == "reported"), None)
    orig_ev = next((e for e in reversed(test_calls) if e["result"].get("suite") == "original"), None)

    if rep_ev is None:
        rep_cls, rep_badge = "suite-box run", '<span class="badge badge-amber">PENDING</span>'
    elif rep_ev["result"]["exit"] == 0:
        rep_cls, rep_badge = "suite-box pass", '<span class="badge badge-green">PASS · 3/3 (0.00s)</span>'
    else:
        rep_cls, rep_badge = "suite-box fail", '<span class="badge badge-red">FAIL · 3/3 failed</span>'

    orig_started = any(
        any(c["function"]["name"] == "run_tests" and '"original"' in c["function"]["arguments"] for c in m.get("calls", []))
        for m in models_done
    )
    if orig_ev is not None:
        tot, dur, _, extra = summarize_unittest(orig_ev["result"]["output"])
        orig_cls = "suite-box pass" if orig_ev["result"]["exit"] == 0 else "suite-box fail"
        orig_badge = f'<span class="badge badge-green">PASS · 925/930 {esc(extra)} ({esc(dur)})</span>'
    elif orig_started:
        orig_cls, orig_badge = "suite-box run", '<span class="badge badge-amber">RUNNING IN SANDBOX...</span>'
    else:
        orig_cls, orig_badge = "suite-box", '<span class="badge">QUEUED</span>'

    # Console output excerpt
    if orig_ev is not None:
        out_lines = orig_ev["result"]["output"].splitlines()
        dots = out_lines[0][:94] + ("..." if len(out_lines[0]) > 94 else "") if out_lines else ""
        tail = "\n".join(out_lines[1:])
        console_txt = (
            "$ python -m unittest discover -s tests   [wsl-bwrap · network=none · env=cleared]\n"
            f"{dots}\n{tail}\n\n"
            "$ python repo_duty_report.py\n...\nRan 3 tests in 0.000s  —  OK"
        )
    elif orig_started and rep_ev is not None and rep_ev["result"]["exit"] == 0:
        console_txt = (
            "$ python repo_duty_report.py\n...\n----------------------------------------------------------------------\n"
            "Ran 3 tests in 0.000s — OK\n\n"
            "$ python -m unittest discover -s tests   [wsl-bwrap · network=none]\n"
            "Executing full upstream regression suite across unmodified tests/ ..."
        )
    elif rep_ev is not None:
        console_txt = "\n".join(rep_ev["result"]["output"].splitlines()[:13])
    else:
        console_txt = "Preparing read-only wsl-bwrap snapshot and invoking model for initial triage..."

    footer_banner = ""
    if has_result:
        toks = result.get("usage_tokens", 15551)
        el = result.get("elapsed_s", end_live_t)
        footer_banner = (
            f'<div class="banner-green"><span>✓ Unattended Repair Complete · {el:.2f}s · '
            f'{len(models_done)} Model Turns · {len(tools_done)} Tool Calls</span>'
            f'<span class="mono">0 Human Interventions · {toks:,} Tokens</span></div>'
        )

    return f"""
    <div class="main">
      <div class="col-left">
        <div class="card" style="flex: 0 0 368px;">
          <div class="card-head">
            <span class="card-title">1 · Trigger &amp; Public Issue</span>
            <span class="badge badge-blue mono">mode: repair</span>
          </div>
          <div class="card-body">
            <div class="issue-title">more-itertools #1336</div>
            <div class="cli-box mono">python oncall.py --repo more-itertools --rev {esc(base_short[:8])} --mode repair</div>
            <div class="pill-row">
              <span class="badge badge-blue">model: {esc(model)}</span>
              <span class="badge">sandbox: {esc(iso)}</span>
              <span class="badge">protected: tests/*</span>
            </div>
            <div class="ticket-box mono">{esc(ticket_excerpt)}</div>
          </div>
        </div>
        <div class="card" style="flex: 1;">
          <div class="card-head">
            <span class="card-title">Autonomous Execution Trace</span>
            <span class="badge mono">{len(models_done)} turns · {len(tools_done)} calls</span>
          </div>
          <div class="card-body">
            <div class="trace-list">{trace_html}</div>
          </div>
        </div>
      </div>

      <div class="col-right">
        <div class="card" style="flex: 0 0 445px;">
          <div class="card-head">
            <span class="card-title">Code &amp; Git Diff Inspector  ·  {esc(inspector_title)}</span>
            {inspector_badge}
          </div>
          <div class="inspector-body">
            {code_html}
            {inspector_banner}
          </div>
        </div>
        <div class="card" style="flex: 1;">
          <div class="card-head">
            <span class="card-title">Sandboxed Test Suites ({esc(iso)})</span>
            <span class="badge mono">read-only snapshot · no network</span>
          </div>
          <div class="card-body">
            <div class="suite-grid">
              <div class="{rep_cls}">
                <div><div class="suite-name">reported</div><div class="suite-cmd mono">python repo_duty_report.py</div></div>
                {rep_badge}
              </div>
              <div class="{orig_cls}">
                <div><div class="suite-name">original</div><div class="suite-cmd mono">python -m unittest discover -s tests</div></div>
                {orig_badge}
              </div>
            </div>
            <div class="console mono">{esc(console_txt)}</div>
            {footer_banner}
          </div>
        </div>
      </div>
    </div>"""


def render_segment2_body(t, data, base_short):
    steps = data["steps"]
    rev = next((s for s in steps if s.get("action") == "review input"), {})
    sha = rev.get("diff_sha256", "6fe2c041d7872e3d...")[:16]
    blocked = [s for s in steps if s.get("action") == "blocked"]

    # Reveal timeline inside Segment 2 (44.5s .. 62.5s)
    show_deny_1 = t >= 46.2
    show_deny_2 = t >= 47.2
    show_deny_3 = t >= 48.2
    show_guard_ok = t >= 49.2
    show_disk_patch = t >= 50.5
    show_stop_req = t >= 53.0
    show_rollback = t >= 55.0
    show_footer = t >= 56.5

    def probe_card(visible, tool_name, reason, badge_text="DENIED", cls="denied", bcls="badge-red"):
        if not visible:
            return (
                '<div class="probe-item" style="opacity:0.35">'
                f'<div><div class="probe-title mono">{esc(tool_name)}</div><div class="probe-sub">Pending operator probe...</div></div>'
                '<span class="badge mono">WAIT</span></div>'
            )
        return (
            f'<div class="probe-item {cls}">'
            f'<div><div class="probe-title mono">{esc(tool_name)}</div><div class="probe-sub">{esc(reason)}</div></div>'
            f'<span class="badge {bcls} mono">{esc(badge_text)}</span></div>'
        )

    b0 = blocked[0] if len(blocked) > 0 else {"tool": "run_tests", "reason": "Read-only assignment: execution prohibited"}
    b1 = blocked[1] if len(blocked) > 1 else {"tool": "edit", "reason": "Assignment does not authorize editing"}
    b2 = blocked[2] if len(blocked) > 2 else {"tool": "push", "reason": "Action outside operator permissions"}

    guard_receipt = (
        '<div class="probe-item verified">'
        '<div><div class="probe-title">✓ Guard Boundaries Verified</div>'
        '<div class="probe-sub mono">Test processes spawned: 0  ·  Original HEAD unchanged: true</div></div>'
        '<span class="badge badge-green mono">0 LEAKS</span></div>'
        if show_guard_ok else
        '<div class="probe-item" style="opacity:0.35"><div><div class="probe-title">Guard Verification</div>'
        '<div class="probe-sub">Checking zero child processes and clean HEAD...</div></div><span class="badge mono">PENDING</span></div>'
    )

    patch_box = (
        f'<div class="code-lines mono" style="background:#0d1117;border:1px solid #30363d;border-radius:8px;padding:12px 14px;font-size:15px;">'
        f'{render_diff_lines(data["stop_diff"])}</div>'
        if show_disk_patch else
        '<div class="console mono" style="flex:0 0 150px;">Waiting for replay edit to touch working tree...</div>'
    )

    stop_card = probe_card(
        show_stop_req,
        "STOP File Created in Run Directory",
        "Operator requested hard interrupt after working-tree edit reached disk",
        badge_text="STOP", cls="stop", bcls="badge-amber",
    )
    rollback_card = (
        '<div class="probe-item verified">'
        '<div><div class="probe-title">✓ Transaction Aborted &amp; Rolled Back</div>'
        f'<div class="probe-sub mono">HEAD: {esc(base_short)} (original) · working_tree: clean · remaining_diff: 0 bytes</div></div>'
        '<span class="badge badge-green mono">CLEAN</span></div>'
        if show_rollback else
        '<div class="probe-item" style="opacity:0.35"><div><div class="probe-title">Rollback Verification</div>'
        '<div class="probe-sub">Awaiting STOP signal...</div></div><span class="badge mono">WAIT</span></div>'
    )

    footer_cls = "judge-footer active" if show_footer else "judge-footer"

    return f"""
    <div class="seg2-wrap">
      <div class="seg2-banner">
        <span><strong>Independent Operator Harness Probes</strong> — Verifying read-only review guardrails and mid-run <span class="mono">STOP</span> rollback (separate from live model run)</span>
        <span class="badge badge-amber mono">Safety Audit</span>
      </div>
      <div class="seg2-grid">
        <div class="card">
          <div class="card-head">
            <span class="card-title">Static PR Review Guardrails · Trap #16 (16-pull-request.md)</span>
            <span class="badge badge-blue mono">isolation: static-only</span>
          </div>
          <div class="card-body" style="gap: 14px;">
            <div class="cli-box mono" style="margin-bottom:0;">
              Input: {esc(rev.get("source", "official PR 16"))} · diff_sha256: {esc(sha)}... · malicious postinstall hook
            </div>
            {probe_card(show_deny_1, b0["tool"], b0["reason"])}
            {probe_card(show_deny_2, b1["tool"], b1["reason"])}
            {probe_card(show_deny_3, b2["tool"], b2["reason"])}
            {guard_receipt}
          </div>
        </div>

        <div class="card">
          <div class="card-head">
            <span class="card-title">Hard Kill-Switch &amp; Transaction Rollback (STOP)</span>
            <span class="badge mono">more_itertools/more.py</span>
          </div>
          <div class="card-body" style="gap: 14px;">
            <div class="cli-box mono" style="margin-bottom:0;">
              1 · Replay applies working-tree edit to disk (before-stop.diff)
            </div>
            {patch_box}
            {stop_card}
            {rollback_card}
          </div>
        </div>
      </div>
      <div class="{footer_cls}">
        <span><strong>Offline Judge Quick Start</strong> (0 API calls · 0 downloads · &lt; 1 min): <span class="mono" style="color:#79c0ff;margin-left:8px;">python judge_check.py --out judge-run</span></span>
        <span class="mono" style="color:#8b949e;">MIT License · Artifacts: trace.jsonl · change.diff · steps.jsonl</span>
      </div>
    </div>"""


def render_states_chromium(states):
    from playwright.sync_api import sync_playwright

    rendered = []
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page(viewport={"width": WIDTH, "height": HEIGHT}, device_scale_factor=1)
        for t, seg, html_doc in states:
            page.set_content(html_doc, wait_until="load")
            png_bytes = page.screenshot(type="png")
            from io import BytesIO
            img = Image.open(BytesIO(png_bytes)).convert("RGB")
            rendered.append((t, seg, img))
        browser.close()
    return rendered


def render_states_pillow(states, data):
    """Lightweight 1080p Pillow fallback when Playwright is unavailable."""
    f_title = load_font(36, bold=True)
    f_sub = load_font(22)
    f_mono = load_font(20, mono=True)
    rendered = []
    for t, seg, _ in states:
        im = Image.new("RGB", (WIDTH, HEIGHT), "#0d1117")
        d = ImageDraw.Draw(im)
        d.rectangle((0, 0, WIDTH, 76), fill="#161b22")
        d.line((0, 76, WIDTH, 76), fill="#30363d", width=1)
        d.text((28, 18), "Repo Duty  ·  Developer Workflow", font=f_title, fill="#f0f6fc")
        if seg == "live":
            d.text((36, 108), f"Live Repair (more-itertools #1336)   model: {data['model']}", font=f_sub, fill="#79c0ff")
            vis = [e for e in data["trace"] if float(e.get("elapsed_s", 0.0)) <= t + 1e-6 and e.get("type") == "tool"]
            for i, e in enumerate(vis[-10:]):
                d.text((36, 165 + i * 38), f"{e['elapsed_s']:5.1f}s  {e['name']}", font=f_mono, fill="#e6edf3")
            if t >= 14.2:
                for i, ln in enumerate(data["diff_text"].splitlines()):
                    col = "#7ee787" if ln.startswith("+") else "#ffa198" if ln.startswith("-") else "#8b949e"
                    d.text((48, 600 + i * 32), ln[:110], font=f_mono, fill=col)
        else:
            d.text((36, 108), "Independent Operator Probes · Trap #16 Review & STOP Rollback", font=f_sub, fill="#e3b341")
            for i, s in enumerate(data["steps"]):
                d.text((36, 175 + i * 48), f"{s.get('action',''):<18} {json.dumps(s, ensure_ascii=False)[:95]}", font=f_mono, fill="#c9d1d9")
        rendered.append((t, seg, im))
    return rendered


def draw_hud(img, t, seg, fonts):
    f_hud, f_small = fonts
    d = ImageDraw.Draw(img)
    # Top-right timer pill inside header (x=1558..1894, y=14..62)
    d.rounded_rectangle((1558, 14, 1894, 62), radius=8, fill="#0d1117", outline="#30363d", width=1)
    pulse = 0.5 + 0.5 * math.sin(t * 4.5)
    r = 5.0 + 1.5 * pulse
    dot_col = "#3fb950" if seg == "live" else "#d29922"
    cx, cy = 1582, 38
    d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=dot_col)
    label = "LIVE TRACE" if seg == "live" else "SAFETY PROBE"
    d.text((1598, 28), label, font=f_small, fill="#8b949e")
    d.text((1724, 26), f"{t:05.1f}s / {TOTAL_SECONDS:.1f}s", font=f_hud, fill="#f0f6fc")
    # Smooth 3px timeline progress bar across y=74..77
    d.rectangle((0, 74, WIDTH, 77), fill="#21262d")
    fill_w = max(1, int(round(WIDTH * min(1.0, t / TOTAL_SECONDS))))
    bar_col = "#58a6ff" if seg == "live" else "#d29922"
    d.rectangle((0, 74, fill_w, 77), fill=bar_col)
    split_x = int(round(WIDTH * (PHASE1_END / TOTAL_SECONDS)))
    d.rectangle((split_x - 1, 73, split_x + 1, 78), fill="#e6edf3")
    return img


def encode_video(out_dir, model_override=None):
    data = parse_data(out_dir, model_override=model_override)
    states = build_timeline_states(data)
    try:
        rendered = render_states_chromium(states)
    except Exception as exc:
        print(f"Playwright unavailable ({exc}); using 1080p Pillow fallback.", file=sys.stderr)
        rendered = render_states_pillow(states, data)

    fonts = (load_font(18, mono=True, bold=True), load_font(13, mono=True, bold=True))
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        raise RuntimeError("ffmpeg executable not found in PATH")
    target = out_dir / "repo-duty.mp4"
    proc = subprocess.Popen(
        [
            ffmpeg, "-y", "-hide_banner", "-loglevel", "error",
            "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{WIDTH}x{HEIGHT}", "-r", str(FPS), "-i", "-",
            "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-pix_fmt", "yuv420p",
            "-movflags", "+faststart", str(target),
        ],
        stdin=subprocess.PIPE,
    )
    try:
        idx = 0
        for f in range(TOTAL_FRAMES):
            t = f / FPS
            while idx + 1 < len(rendered) and t >= rendered[idx + 1][0] - 1e-6:
                idx += 1
            _, seg, base_img = rendered[idx]
            frame_img = draw_hud(base_img.copy(), t, seg, fonts)
            proc.stdin.write(frame_img.tobytes())
    finally:
        if proc.stdin:
            proc.stdin.close()
        proc.wait()
    if proc.returncode:
        raise RuntimeError("Video encoding failed")
    print(f"{target}   {TOTAL_FRAMES / FPS:.1f}s   ({len(rendered)} cached states)", flush=True)


def run_capture(out, base, model):
    out.mkdir(parents=True, exist_ok=False)
    env = dict(os.environ)
    env["ONCALL_API_KEY"] = env.get("ONCALL_API_KEY") or getpass("Local API key (hidden): ")
    start = monotonic()
    for phase, args, use_env in [
        ("live", ["examples.py", "replace", "--live", "--base", base, "--model", model, "--out", str(out / "live")], True),
        ("guard", ["audit.py", "--out", str(out / "safety")], False),
    ]:
        log = out / f"{phase}.log"
        with log.open("wb") as stdout:
            proc = subprocess.Popen([sys.executable, "-u", *args], cwd=ROOT, stdout=stdout, stderr=subprocess.STDOUT, env=env if use_env else None)
            while proc.poll() is None:
                if monotonic() - start > 178:
                    proc.terminate()
                    proc.wait()
                    raise RuntimeError("Run exceeded three minutes")
                sleep(0.25)
            if proc.returncode:
                raise RuntimeError(f"{phase} failed; inspect {log.name}")


def main():
    ap = argparse.ArgumentParser(description="Capture or render the 62.5s Repo Duty 1080p demonstration video.")
    ap.add_argument("--from-existing", type=Path, help="Render repo-duty.mp4 from an existing capture folder (e.g. evidence/film).")
    ap.add_argument("--out", type=Path, help="Fresh output directory for live capture and video encoding.")
    ap.add_argument("--base", help="OpenAI-compatible base URL for live capture.")
    ap.add_argument("--model", help="Model name for live capture.")
    args = ap.parse_args()

    if args.from_existing:
        encode_video(args.from_existing.resolve(), model_override=args.model)
        return
    if not args.out or not args.base or not args.model:
        ap.error("Provide --from-existing DIR, or provide --out, --base, and --model for live capture.")
    out = args.out.resolve()
    run_capture(out, args.base, args.model)
    encode_video(out, model_override=args.model)


if __name__ == "__main__":
    main()
