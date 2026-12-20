#!/usr/bin/env python3
"""Collect results/<level>/<model>/result.json into results/summary.md (tables per level)."""
import glob, json, os

HERE = os.path.dirname(os.path.abspath(__file__))
DOCS = ["doc1_invoice", "doc2_letter", "doc3_photo", "doc4_doodle"]
out = ["# shred-recon results", ""]
for lvl in sorted(os.listdir(os.path.join(HERE, "results"))):
    rs = [json.load(open(f)) for f in sorted(glob.glob(os.path.join(HERE, "results", lvl, "*", "result.json"))) if "-smoke" not in f and "/dry/" not in f]
    if not rs: continue
    out += [f"## {lvl}", "", "| model | pieces placed | invoice | letter | photo | doodle | answers | time used | tool calls | cost (USD) | ended | harness |", "|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in sorted(rs, key=lambda r: -r["content_pct"]):
        per = " | ".join(f"{r['per_doc'][d]['content_placed']}/{r['per_doc'][d]['content_pieces']}" for d in DOCS)
        out.append(f"| {r['model']} | {r['content_placed']}/{r['content_pieces']} = {r['content_pct']}% | {per} | {r['answers_correct']}/{r['answers_total']} | {r['seconds_used'] / 60:.1f} min | {r['tool_calls']} | {r['usd']:.2f} ({r['usd_note']}) | {r['ended']} | {r['harness']}, effort {r['effort']} |")
    out.append("")
    for r in rs:
        wrong = [k for k, v in r["answers"].items() if not v["correct"]]
        out.append(f"- {r['model']}: wrong or missing answers: {', '.join(wrong) or 'none'}; references outside the working directory found in tool calls: {', '.join(r['outside_references']) or 'none'}; score over time: " + ", ".join(f"{p['t'] // 60}m {p.get('content_pct', '?')}%" for p in r["progress"]))
    out.append("")
open(os.path.join(HERE, "results", "summary.md"), "w").write("\n".join(out)); print("\n".join(out))
