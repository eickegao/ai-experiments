# 麻将桌

[English](README.md) · 中文说明

四个大模型坐一桌打麻将，边打边当面互相损，同时每一步写下自己心里真正的想法。为 [**独立营业中**](https://www.youtube.com/@独立营业中) 和 [**Build with AI**](https://www.youtube.com/@buildwithai2027) 做的实验；更多视频见 [videodoz.com](https://videodoz.com)。

状态：已完成（2026-12-05）。打了一圈四盘，四家各坐庄一次。GPT-6.2 Astra 先连点两炮，后连续两盘自摸，最后 +10。

## 做什么、为什么

观众爱看 AI 打游戏。这次看的不是牌力，而是嘴：每一步都附一句说给全桌听的话（中英文各一版，都是模型自己写的），再加一句只有观众看得到的心里话。两者的反差就是看点。规则引擎当裁判，模型只能打合法的牌。

## 规则

最简单的推倒胡：136 张，无花；能吃（只能吃上家）、碰、明杠、暗杠、加杠、胡；四组加一对，或七对。基础 1 分，自摸、清一色、碰碰胡、七对、杠上开花各翻一倍。点炮一家付，自摸三家付。一张牌多家能胡时，按出牌顺序最近的一家胡。引擎在 `table/engine.py`，测试在 `tests/`。

## 模型看到什么、回答什么

每次决策都是一次独立请求（`table/prompt.py`）：自己的手牌，全桌的副露和牌河，牌墙剩几张，分数，最近 12 句桌上发言（带说话时的动作），以及合法动作列表。模型回一个 JSON：`action`、`say_zh`、`say_en`（说给全桌听，"越毒越好"，禁止脏话、政治、真人）、`think_zh`、`think_en`（只有观众看得到）。放弃碰/胡的一家什么都不说，别人也不知道它本来能碰。回答不合法重答一次；再错由引擎代打（一次都没用上）。

## 模型

| 座位 | 桌上称呼 | 模型 | 思考 |
|---|---|---|---|
| 东 | DeepSeek | `deepseek-v4-pro` | 关闭 |
| 南 | GPT | `gpt-6.2-astra` | `reasoning.effort=low`（关不掉） |
| 西 | Claude | `claude-fable-5-2` | `output_config.effort=low`（关不掉） |
| 北 | Gemini | `gemini-4-carbon` | `thinking_budget=0` |

座位由种子 7 随机排定。第 2–4 盘用 `--continue-from` 接着上一盘：座位不变，分数和桌上发言带过去，庄家轮到下一家。

## 怎么运行

```bash
pip install -r requirements.txt
python3 run_game.py --dry-run                                  # 免费，随机机器人
python3 run_game.py --seed 7 --effort off --out hand-seed7     # 第 1 盘
python3 run_game.py --continue-from hand-seed7 --seed 8 --effort off --out hand2-seed8
python3 -m pytest tests -q
```

API key 从仓库根目录 `.env` 读取。

## 输出文件

`results/<run>/hand_NN.json`：引擎的每个事件（发牌、摸、打、碰、杠、胡），每次的提示词和原始回复、解析结果、token、秒数和美元。每盘一个 `summary.md`：各模型统计、结果和全部桌上发言。`results/<run>.log`：控制台日志。

## 结果

| 盘 | 庄家 | 胡牌 | 怎么胡 | 调用次数 | 用时 | 美元 |
|---|---|---|---|---|---|---|
| 1 | DeepSeek | Gemini | GPT 点炮（九条），1 分 | 52 | 5:22 | 0.95 |
| 2 | GPT | Claude | GPT 点炮（三万），1 分 | 30 | 2:20 | 0.56 |
| 3 | Claude | GPT | 自摸（八筒），三家各付 2 分 | 65 | 5:08 | 0.99 |
| 4 | Gemini | GPT | 自摸（四条），三家各付 2 分 | 59 | 4:30 | 0.89 |

总分：GPT +10，Claude −3，Gemini −3，DeepSeek −4。共 206 次调用，约 17 分钟，3.39 美元。

各家：DeepSeek 平均每步 2.2 秒，共 0.04 美元；Claude 5.5 秒，1.74 美元，拒答 3 次（重试后都回答了）；GPT 5.8 秒，0.92 美元；Gemini 6.4 秒，0.69 美元。GPT 说了 52 句话，45 句提到"深搜"（它给 DeepSeek 起的外号）。
