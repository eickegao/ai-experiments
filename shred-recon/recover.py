#!/usr/bin/env python3
"""Rebuild results/<level>/<name>/ from a finished working directory (used on 2026-12-20 for two coarse runs whose
result copy crashed on a __pycache__ directory; the bug is fixed in run.py). Token counts and cost come from the log.

  python3 recover.py <workdir> <name: gpt|claude-code|...> <level>
"""
import json, os, shutil, sys

import prices
from run import MODELS, audit, copy_out, sheet
from score import score_dir

HERE = os.path.dirname(os.path.abspath(__file__))
d, name, level = sys.argv[1:4]
L = [json.loads(l) for l in open(os.path.join(d, "_log.jsonl"))]
res = score_dir(d, level); sheet(d, os.path.join(d, "_final.jpg")); inp = cached = out = calls = tools = 0; usd = 0.0; end = "recovered from the working directory"; seen = set()
for x in L:
    if x["kind"] == "model":
        calls += 1; usd = x["usd"]; u = x["usage"]
        inp += u.get("input_tokens", 0); out += u.get("output_tokens", 0); cached += (u.get("input_tokens_details") or {}).get("cached_tokens", 0)
    elif x["kind"] == "tool": tools += 1
    elif x["kind"] == "claude":
        ev = x["event"]; m = ev.get("message", {}); u = m.get("usage") or {}
        if ev.get("type") == "assistant":
            tools += sum(1 for b in m.get("content", []) if b.get("type") == "tool_use")
            if m.get("id") not in seen and u:
                seen.add(m.get("id")); cr, cw = u.get("cache_read_input_tokens", 0), u.get("cache_creation_input_tokens", 0)
                inp += u.get("input_tokens", 0) + cr + cw; cached += cr; out += u.get("output_tokens", 0); calls += 1
        if ev.get("type") == "result": usd = ev.get("total_cost_usd") or 0.0; end = "model finished"
cc = name.startswith("claude-")
class B: dir = d
res.update(model=MODELS[name], level=level, minutes_allowed=30, seconds_used=L[-1]["t"], ended=end + " (result rebuilt by recover.py)" if end != "recovered from the working directory" else end,
           tool_calls=tools, model_calls=calls, tokens={"input": inp, "cached": cached, "output": out}, usd=round(usd, 4),
           usd_note="API-equivalent estimate from the CLI, not billed (subscription)" if cc else "API cost at list price",
           effort="Claude Code default" if cc else "medium", harness="Claude Code CLI on a subscription (Bash, Read, Write, Edit)" if name == "claude-code" else "tool loop in run.py",
           progress=[], outside_references=audit(B))
o = os.path.join(HERE, "results", level, name); shutil.rmtree(o, ignore_errors=True); os.makedirs(o)
copy_out(d, o)
json.dump(res, open(os.path.join(o, "result.json"), "w"), indent=1, ensure_ascii=False)
print(name, level, f"{res['content_placed']}/{res['content_pieces']} = {res['content_pct']}%", f"answers {res['answers_correct']}/13", f"{res['seconds_used']} s", f"{tools} tool calls", f"${usd:.2f}", end, res["outside_references"])
