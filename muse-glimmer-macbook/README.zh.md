[English](README.md) · 中文说明

# 2021 年的 MacBook Pro 能跑 Meta 的 Muse Glimmer 1.5 30B 吗？

[**独立营业中**](https://www.youtube.com/@独立营业中) / [**Build with AI**](https://www.youtube.com/@buildwithai2027) 一条视频背后的实验。更多内容见 [videodoz.com](https://videodoz.com)。

## 做什么、为什么

Meta 发布了开放权重的 30B 模型 Muse Glimmer 1.5，模型页上的编程类分数涨了一大截。Ollama 页面说 4-bit 版本能在“32 GB 内存的 Mac”上跑。这个实验拿一台五年前的笔记本验证这句话，任务是写一个能玩的贪吃蛇。

## 设计

- 机器：MacBook Pro 16 英寸 2021，M1 Pro，32 GB。Ollama 0.40.25，默认设置。
- 同一段提示词分别给本地模型和一个云端小模型（Claude Haiku 5.5，用订阅账号的 `claude -p`）。
- 各跑一次。本地模型运行时，`bench.py` 每 2 秒记录一次交换区、空闲内存和模型占用，并记下每个 token 到达的时间。
- 验证：`playtest.py` 在 Chrome 里打开没改过的游戏文件，用真实按键试玩，逐条检查提示词里的 12 项要求，并录像。

## 模型

- `muse-glimmer-1.5:latest`（Ollama，19 GB，nvfp4 量化）
- `claude-haiku-5-5`

## 怎么跑

```
ollama pull muse-glimmer-1.5
python3 bench.py dry                 # 不需要模型
python3 bench.py local               # 免费，在本机跑
python3 bench.py cloud               # 需要 Claude Code 命令行
pip install -r requirements.txt && playwright install ffmpeg
python3 playtest.py results/local-snake-xhigh --head 34,197,94
python3 playtest.py results/cloud-snake-haiku --head 155,227,127
```

## 输出文件

`results/<run>/`：`run.json`（耗时、token 数）、`reply.txt`、`thinking.txt`、`game.html`、`tokens.jsonl`、`monitor.csv`、`playtest.json`、`playtest.webm` 和截图。

## 结果

能跑，游戏也能玩：12 项检查全过，和云端模型一样。本地用了 8 分 23 秒，云端 35 秒，本地的时间大部分花在思考上。第一次尝试时硬盘快满了，只能中途停掉。完整数字见 [results/summary.md](results/summary.md)。
