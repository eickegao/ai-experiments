English · [中文说明](README.zh.md)

# Can a 2021 MacBook Pro run Meta's Muse Glimmer 1.5 30B?

Experiment behind a video on [**Build with AI**](https://www.youtube.com/@buildwithai2027) / [**独立营业中**](https://www.youtube.com/@独立营业中). More at [videodoz.com](https://videodoz.com).

## What and why

Meta released Muse Glimmer 1.5, an open-weight 30B model, and its model card reports a jump on coding benchmarks. The Ollama page says the 4-bit build runs on "a 32 GB Mac". This checks that claim on a five-year-old laptop with a real task: write a playable Snake game.

## Design

- Machine: MacBook Pro 16-inch 2021, M1 Pro, 32 GB. Ollama 0.40.25, default settings.
- Same prompt to the local model and to a small cloud model (Claude Haiku 5.5 through `claude -p` on a subscription).
- One run each. While the local model runs, `bench.py` samples swap, free memory and model memory every 2 s and logs the arrival time of every token.
- Verification: `playtest.py` plays each unmodified game in Chrome with real key presses and checks the 12 requirements from the prompt. It records a video.

## Models

- `muse-glimmer-1.5:latest` (Ollama, 19 GB, nvfp4 quantization)
- `claude-haiku-5-5`

## How to run

```
ollama pull muse-glimmer-1.5
python3 bench.py dry                 # no model needed
python3 bench.py local               # free, runs on this machine
python3 bench.py cloud               # needs the Claude Code CLI
pip install -r requirements.txt && playwright install ffmpeg
python3 playtest.py results/local-snake-xhigh --head 34,197,94
python3 playtest.py results/cloud-snake-haiku --head 155,227,127
```

## Output files

`results/<run>/`: `run.json` (timings, tokens), `reply.txt`, `thinking.txt`, `game.html`, `tokens.jsonl`, `monitor.csv`, `playtest.json`, `playtest.webm`, screenshots.

## Results

It runs, and the game works: 12 of 12 checks, same as the cloud model. It took 8 min 23 s against 35 s, most of it thinking. The first attempt, with a nearly full disk, had to be stopped. Full numbers in [results/summary.md](results/summary.md).
