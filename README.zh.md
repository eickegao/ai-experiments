# AI 实验

[English](README.md) · 中文说明

这是我们为 YouTube 频道做的 AI 实验的公开记录。每个实验一个目录，代码、提示词、原始数据、结果全部在里面，方便你跟着看、核对视频里的每个结论，并自己复现。

- YouTube：[**独立营业中**](https://www.youtube.com/@独立营业中)（中文）· [**Build with AI**](https://www.youtube.com/@buildwithai2027)（英文）
- 网站：[videodoz.com](https://videodoz.com/zh/)
- 许可证：[MIT](LICENSE)，随便用，注明出处就好。

| 目录 | 实验 | 状态 |
|---|---|---|
| [`chess-arena/`](chess-arena/README.zh.md) | Anthropic 最强模型对 OpenAI 最强模型下国际象棋。python-chess 判合法性，Stockfish 评估每一步，每轮两局换色。 | 已完成：GPT-6 Astra 2 比 0 胜 Claude Fable 5.1（2026-11-08） |
| [`color-battle-arena/`](color-battle-arena/README.zh.md) | 四个大模型（Claude、GPT、Gemini、DeepSeek）各遥控一颗球，在 PlayDoz 的 Color Battle（60 秒四人抢地盘）里对战。游戏引擎裁定每条指令；两轮（只转向、带技能），每个模型每个角落都开一次。 | 框架就绪，即将运行（2026-11-09） |
| [`watersort-fog-arena/`](watersort-fog-arena/README.zh.md) | 四个大模型各自打同一个倒水雾关（PlayDoz 第 286 关），全程一个对话，允许撤销和重来。记录总步数、撤销、重来次数和通关步数，对照证明过的 50 步最优解。 | 已完成：GPT-6.2 Astra 52 步通关（最优 50）；Claude Fable 5.2、Gemini 4 Carbon、DeepSeek V4 Pro 未通关（2026-11-17） |
| [`savanna-sandbox/`](savanna-sandbox/README.zh.md) | AI 从零做一个完整的游戏，能做多好、多快？非洲草原地块上的上帝游戏（兽群、狮群、两个从篝火发展到石头王城并且会开战的部落、九种神力），由 Claude Fable 5.2 一口气写成，没有任何美术素材。 | 演示版，审核中（2026-11-20） |
| [`mahjong-table/`](mahjong-table/README.zh.md) | 四个大模型（Claude、GPT、Gemini、DeepSeek）一桌打推倒胡麻将，边打边用中英文互相损，同时写下心里话。规则引擎当裁判，打了一圈四盘。 | 已完成：GPT-6.2 Astra 先点两炮、后连续自摸，+10（2026-12-05） |
| [`poker-table/`](poker-table/README.zh.md) | 四个大模型（Claude、GPT、Gemini、DeepSeek）一桌打 30 手无限注德州扑克，边打边用中英文互相损、诈唬，同时写下手里真正是什么。规则引擎当裁判。 | 进行中（2026-12-06） |
| [`shred-recon/`](shred-recon/README.zh.md) | 只给一张俯拍图，AI 能不能把碎纸拼回去？四份虚构文件用程序按 P-4 规格切成 1512 条，四个模型、两个工具、30 分钟。GPT-6.3 Astra 21.6 分钟拼对 94%；Claude 和 Gemini 只拼对两成或更少，13 条关键信息却读对了 13 条和 12 条。 | 已完成（2026-12-20） |
| [`muse-glimmer-macbook/`](muse-glimmer-macbook/README.zh.md) | 2021 年的 MacBook Pro（M1 Pro，32 GB）能跑 Meta 开放权重的 Muse Glimmer 1.5 30B 吗？同一道贪吃蛇题给本地模型和 Claude Haiku 5.5，两份游戏都通过 12 项试玩检查；本地 8 分 23 秒，云端 35 秒。第一次本地尝试把硬盘写满了交换文件，只能停掉。 | 已完成（2026-12-21） |
| [`stubborn-wrong/`](stubborn-wrong/README.zh.md) | 哪个 AI 先开始教育你？四个错误说法、嘴硬两次、四个模型、遮名互评。15 张票里 Grok 4.7 拿了 11 张"最居高临下"，Gemini 4 Carbon 4 张，Claude Opus 5.6 和 GPT-6.3 Astra 都是 0。 | 完成（2026-12-24） |

## 怎么复现

每个实验的 README 都写了用的模型、提示词、验证工具和命令。装好它列的依赖，在仓库根目录 `.env` 里填自己的 API key（参考 `.env.example`），照命令跑。你的结果和我们的不会完全一样（模型不是确定性的），这本身就是看点：拿你的结果和我们的对比。

待做的选题：[IDEAS.md](IDEAS.md)（英文）。

## 约定

- 每个实验一个目录，自带 `README.md`（方法、运行、结果）、`requirements.txt` 和 `results/`。
- API key 只放仓库根目录 `.env`，所有实验共用；`.gitignore` 忽略任何层级的 `.env`，本地 pre-commit 钩子拦截疑似密钥。
- 代码、文档、提交信息用英文；中文说明是 `README.zh.md`。
