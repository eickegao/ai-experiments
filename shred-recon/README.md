# Shred recon

English · [中文说明](README.zh.md)

Can an AI put shredded paper back together from one overhead picture? A viral post said GPT-6.3 Astra rebuilt four P-4
shredded documents in 20 minutes; we tested that claim with four models. An experiment for
[**Build with AI**](https://www.youtube.com/@buildwithai2027) and [**独立营业中**](https://www.youtube.com/@独立营业中);
more videos at [videodoz.com](https://videodoz.com).

- Full video: [English](https://www.youtube.com/watch?v=jHp6kvzu6nM) · [中文](https://www.youtube.com/watch?v=s3KAgQJEb2Y)
- Short video: [English](https://www.youtube.com/shorts/KFTcEbatd7g) · [中文](https://www.youtube.com/shorts/BD68D9jocN4)

Status: done (2026-12-20).

## What and why

The claim (reported by AI Frontier Post on 2026-12-15) came with no prompt, no code and no accuracy number. So we built
a test anyone can rerun: four fictional documents are cut to a shredder spec, shuffled, scattered face-up at random
angles on a wooden tray and rendered as one overhead image. A model gets that image, two tools and 30 minutes.

**The shredding is simulated in code** (`shred.py`), not done with a physical shredder. Cuts are straight, pieces lie
flat and never overlap, and there is no blur or perspective. Hand-torn, crumpled or overlapping paper was not tested,
and would be harder.

## The task

- Documents (`make_docs.py`, all invented): a plumbing invoice, a handwritten love letter, a photo of a dog (AI-generated)
  and a child's treasure map. US Letter, 8 px/mm.
- Levels (`shred.py`): `p4` is 4 x 40 mm (DIN 66399 P-4), 1,512 pieces, 973 with content; `coarse` is 12 x 60 mm,
  360 pieces, 258 with content.
- Tools (`run.py`): `run_python` (180 s per call) and `view_image` (longest side 1,568 px). The exact prompt is in
  `task.py`.
- Deliverables: four reconstructed pages and a JSON file answering 13 questions about what the documents say
  (invoice total, where and when the letter's date is, where the treasure is buried, and so on).

## Scoring

`score.py` checks every piece with content: is the submitted page, at that piece's position, closer to the original
than a flat patch would be? Pages are matched to documents by the best permutation, and each page is first lined up by
whole-piece shifts, because blank margin strips are interchangeable and a page shifted by one strip is still a correct
reconstruction. The strict, unshifted score is kept in each `result.json`. The 13 answers are graded by the rules in
`task.py`. `python3 score.py --selftest --level p4` gives 100% for the originals, about 1 to 2% for shuffled pages and
0% for blank ones.

## Results (P-4, one run per model)

| Model | Pieces placed | Key facts | Time | Cost |
|---|---|---|---|---|
| GPT-6.3 Astra | 916 / 973 = 94.1% | 13 / 13 | 21.6 min, stopped on its own | $10.87 |
| Claude Fable 5.2 | 209 / 973 = 21.5% | 13 / 13 | 23.2 min | subscription |
| Gemini 4 Argon | 150 / 973 = 15.4% | 12 / 13 | 30 min, time up | $3.42 |
| Grok 4.7 | 0 / 973 | 0 / 13 | 29.7 min | $4.92 |

- The claim mostly holds: about 20 minutes is right, "perfect" is a stretch.
- Failing to rebuild the pages is not the same as failing to read them: Claude and Gemini placed a fifth of the strips
  or less and still read 13 and 12 of the 13 facts.
- GPT's run: 104 scripts, 98 image views, no OCR tool. Its scripts are in `results/p4/gpt/_step_*.py`.
- At the coarse level GPT placed 99.2% in 9.2 minutes and Gemini 98.8% in 29.1 minutes.

Full tables, per-document scores and score-over-time are in [`results/summary.md`](results/summary.md).

## Caveats

- One run per model, so this shows what happened once, not a ranking.
- Claude ran through the Claude Code CLI on a subscription, with its built-in tools switched off and the same two tools
  served over MCP (`mcp_tools.py`). The other three ran over their vendors' APIs through the loop in `run.py`. Thinking
  effort was `medium` for GPT and Gemini, the CLI default for Claude, and the model default for Grok.
- The coarse-level Claude run used the CLI's own tools (Bash, Read, Write, Edit), so it is not comparable with the others.
- DeepSeek was dropped: `deepseek-v4-pro` takes no image input.
- Logs are stored with image data removed. They contain local paths from the machine that ran them.

## Reproduce

```bash
pip install -r requirements.txt
python3 make_docs.py                      # the four documents and the answer key
python3 shred.py --level p4               # out/p4/tray.png (what the model gets) and truth.json
python3 score.py --selftest --level p4    # check the scorer
python3 run.py --model gpt --level p4 --minutes 30 --budget 12    # needs OPENAI_API_KEY; also gemini, grok, claude-sub
python3 summary.py                        # results/summary.md
```

Keys come from the `.env` at the repo root (`OPENAI_API_KEY`, `GEMINI_API_KEY`, `XAI_API_KEY`). A full P-4 run costs roughly
$3 to $11 per model at list prices (`prices.py`).
