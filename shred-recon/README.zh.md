# 碎纸复原（shred-recon）

[English](README.md) · 中文说明

只给一张俯拍图，AI 能不能把碎纸拼回去？网上有个帖子说 GPT-6.3 Astra 20 分钟拼回了 4 份 P-4 碎纸机绞过的文件，我们找了四个模型来验证。
这是 [**独立营业中**](https://www.youtube.com/@独立营业中) 和 [**Build with AI**](https://www.youtube.com/@buildwithai2027) 的一个实验，更多视频在 [videodoz.com](https://videodoz.com/zh/)。

- 完整视频：[中文](https://www.youtube.com/watch?v=s3KAgQJEb2Y) · [English](https://www.youtube.com/watch?v=jHp6kvzu6nM)
- 短视频：[中文](https://www.youtube.com/shorts/BD68D9jocN4) · [English](https://www.youtube.com/shorts/KFTcEbatd7g)

状态：已完成（2026-12-20）。

## 做什么、为什么

这个说法（AI Frontier Post 2026-12-15 报道）没给提示词、没给代码、也没给准确率。所以我们做了一个谁都能重跑的测试：四份虚构文件按碎纸机规格切开、打乱，
正面朝上、随机角度摊在木纹桌面上，合成一张俯拍图。模型拿到这张图、两个工具和 30 分钟。

**碎纸是程序模拟的**（`shred.py`），没有用真的碎纸机。切口是直线，碎片摊平、互不遮挡，没有模糊和透视。手撕的、揉皱的、互相压住的纸没有测，那会更难。

## 任务

- 文件（`make_docs.py`，全部虚构）：水管公司账单、手写情书、一张狗的照片（AI 生成）、小孩画的藏宝图。US Letter，8 像素/毫米。
- 档位（`shred.py`）：`p4` 是 4 x 40 毫米（DIN 66399 P-4），1512 片，其中 973 片有内容；`coarse` 是 12 x 60 毫米，360 片，其中 258 片有内容。
- 工具（`run.py`）：`run_python`（每次最长 180 秒）和 `view_image`（长边最多 1568 像素）。完整提示词在 `task.py`。
- 要交的东西：四张复原的页面，外加一个 JSON，回答 13 个关于文件内容的问题（账单总金额、情书约会的时间地点、宝藏埋在哪等）。

## 评分

`score.py` 逐片检查有内容的碎片：交上来的页面在这一片的位置上，是否比一块纯色更接近原件。页面和文件按最优排列配对；数之前先把整页按整片的距离对齐，
因为页边的空白条可以互换，整页挪一条仍然是正确的复原。不对齐的严格分数保留在各自的 `result.json` 里。13 个答案按 `task.py` 里的规则判分。
`python3 score.py --selftest --level p4`：原件 100%，打乱的页面约 1% 到 2%，空白页 0%。

## 结果（P-4，每个模型只跑一次）

| 模型 | 拼对的碎片 | 关键信息 | 用时 | 花费 |
|---|---|---|---|---|
| GPT-6.3 Astra | 916 / 973 = 94.1% | 13 / 13 | 21.6 分钟，自己宣布完成 | $10.87 |
| Claude Fable 5.2 | 209 / 973 = 21.5% | 13 / 13 | 23.2 分钟 | 订阅账号 |
| Gemini 4 Argon | 150 / 973 = 15.4% | 12 / 13 | 30 分钟，时间用完 | $3.42 |
| Grok 4.7 | 0 / 973 | 0 / 13 | 29.7 分钟 | $4.92 |

- 原帖基本属实：20 分钟差不多，"完美"有点夸张。
- 拼不回页面不等于读不出内容：Claude 和 Gemini 只拼对两成或更少，13 条关键信息却读对了 13 条和 12 条。
- GPT 这一局写了 104 段程序、看了 98 次图，没用文字识别工具。它写的程序在 `results/p4/gpt/_step_*.py`。
- 粗档：GPT 9.2 分钟拼对 99.2%，Gemini 29.1 分钟拼对 98.8%。

完整表格、每份文件的分数和分数随时间的变化见 [`results/summary.md`](results/summary.md)。

## 需要说明的

- 每个模型只跑了一次，只能说明这一次发生了什么，不是排名。
- Claude 走的是订阅账号上的 Claude Code CLI，内置工具全部关掉，通过 MCP（`mcp_tools.py`）提供同样的两个工具；另外三家走各自的 API，用 `run.py` 里的循环。
  思考强度：GPT 和 Gemini 是 `medium`，Claude 是 CLI 默认值，Grok 是模型默认值。
- 粗档的 Claude 那一局用的是 CLI 自带的工具（Bash、Read、Write、Edit），不能和其他几家放在一起比。
- DeepSeek 没参加：`deepseek-v4-pro` 不支持图片输入。
- 日志里的图片数据已去掉；日志包含运行机器上的本地路径。

## 复现

```bash
pip install -r requirements.txt
python3 make_docs.py                      # 四份文件和标准答案
python3 shred.py --level p4               # out/p4/tray.png（给模型的图）和 truth.json
python3 score.py --selftest --level p4    # 检查评分程序
python3 run.py --model gpt --level p4 --minutes 30 --budget 12    # 需要 OPENAI_API_KEY；还可以跑 gemini、grok、claude-sub
python3 summary.py                        # results/summary.md
```

密钥放仓库根目录的 `.env`（`OPENAI_API_KEY`、`GEMINI_API_KEY`、`XAI_API_KEY`）。P-4 跑一次，按官方价格每个模型大约 3 到 11 美元（`prices.py`）。
