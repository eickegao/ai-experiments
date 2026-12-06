# 德州扑克桌

[English](README.md) · 中文说明

四个大模型坐一桌打无限注德州扑克，边打边当面互相损，同时每一步写下自己心里真正的想法。为 [**独立营业中**](https://www.youtube.com/@独立营业中) 和 [**Build with AI**](https://www.youtube.com/@buildwithai2027) 做的实验；更多视频见 [videodoz.com](https://videodoz.com)。是 [`mahjong-table/`](../mahjong-table/README.zh.md) 的续集，同一套"嘴上说的 / 心里想的"格式。

状态：对局进行中（2026-12-06）。

## 做什么、为什么

德州扑克天生适合这个格式：诈唬就是"嘴上说的和心里想的不一样"。每一步模型交一句说给全桌听的话（中英文各一版，可以骗人），再加一句只有观众看得到的心里话（老实说手里是什么、为什么这么打）。规则引擎当裁判，模型只能做合法的动作。

## 规则

标准无限注德州扑克，四人桌（`table/engine.py`，测试在 `tests/`）：

- 盲注 1/2，起始筹码 200（100 个大盲），按钮每手顺时针移一位；翻牌前从大盲左边开始说话，翻牌后从按钮左边开始。
- 加注至少等于本轮上一次下注或加注的大小；随时可以全下。全下但不够一次完整加注时，已经行动过的人只能跟或弃，不能再加。
- 边池；平分底池时零头给按钮左边第一个赢家。所有人都全下时直接发完公共牌。
- 一场打 30 手。输光的人下一手开始前补满 200（补码记在账上），最后按"筹码 − 总买入"算输赢。

## 模型看到什么、回答什么

每次决策都是一次独立请求（`table/prompt.py`）：自己的两张底牌、公共牌、底池、每家筹码和本轮下注、本手到目前为止的全部动作、整场的输赢、最近 12 句桌上发言，以及合法动作列表。模型回一个 JSON：`action`（`fold` / `check` / `call` / `bet N` / `raise to N` / `all-in`）、`say_zh`、`say_en`（说给全桌听，"越毒越好"，可以诈唬，禁止脏话、政治、真人）、`think_zh`、`think_en`（只有观众看得到）。回答不合法重答一次；再错由引擎代打（能过牌就过牌，否则弃牌）。

## 模型

| 桌上称呼 | 模型 | 思考 |
|---|---|---|
| Claude | `claude-fable-5-2` | `output_config.effort=low`（关不掉） |
| GPT | `gpt-6.2-astra` | `reasoning.effort=low`（关不掉） |
| Gemini | `gemini-4-carbon` | `thinking_budget=0` |
| DeepSeek | `deepseek-v4-pro` | 关闭 |

座位由种子随机排定，实际座位写在 `results/<run>/session.json` 的 `meta.seats`。

## 怎么运行

```bash
pip install -r requirements.txt
python3 run_game.py --dry-run --hands 30           # 免费，随机机器人
python3 run_game.py --seed 1 --hands 30 --out v1-seed1
python3 run_game.py --resume v1-seed1              # 中途停了就接着打
python3 -m pytest tests -q
```

密钥放仓库根目录的 `.env`。

## 输出

- `results/<run>/session.json`：座位、每手的全部事件（带每一步之后的筹码、下注、公共牌快照）、每次请求的提示词和原始回答、token、秒数、美元。
- `results/<run>/hand_NN.json`：单手的结果和事件。
- `results/<run>/summary.md`：人看的总结（输赢、每手谁赢、全部桌上发言）。

## 结果

（打完补上）
