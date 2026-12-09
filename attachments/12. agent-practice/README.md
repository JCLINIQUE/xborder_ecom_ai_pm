# 12. Agent 机制与工程实践（第四周，Day 22–29）

把主项目的日报任务一步步做成“日报 Agent”。课程安排见 [index.html 第四周](../../index.html#week-4)。每天一份可互动的自学课件，下载后用浏览器打开即可，不用写代码；需要真实调用模型的那一步，用本地小助手在课件里直接运行（见 [lab/README.md](lab/README.md)）。

| 日期 | 自学课件 | 在课件里真实运行 |
| --- | --- | --- |
| Day 22 | [一次模型调用里发生了什么](<Day22-一次模型调用.html>)：请求的组成、模型不记得上一轮、KV Cache、推理值不值 | 第 4 步：`python3 lab22.py web` |
| Day 23 | [手写最小 Agent](<Day23-手写最小Agent.html>)：Agent 循环、你来当程序、工具说明、先列计划、停止条件 | 选做：`lab23.py` |
| Day 24 | [上下文与记忆](<Day24-上下文与记忆.html>)：一轮上下文里有什么、在 113 条记录里找变化、四种常用做法、记忆的读写规则；第 8 步是 Day 25 的任务单 | 第 3 步：`python3 lab22.py web --day 24`（全量、按需、按需＋记忆） |
| Day 25 | 独立练习：用自己的主项目跑完上下文对照，任务单和记录表在 Day 24 课件第 8 步 | — |
| Day 26 | [Skills 与 MCP](<Day26-Skills与MCP.html>)：工具、Skill、MCP 各管什么，MCP 的真实消息，Skill 怎样省上下文，写一个 SKILL.md | 第 5 步：`--day 26`（有没有 Skill）；课后接通 [MCP server 模板](lab/mcp_server.py)，参考 [Skill 示例](lab/skills/competitor-daily-report/SKILL.md) |
| Day 27 | [子 Agent 与多 Agent](<Day27-子Agent与多Agent.html>)：两个好处三个代价、交接格式、交接出错、该不该拆 | 第 4 步：`--day 27`（单 Agent 与拆开） |
| Day 28 | [Harness Engineering](<Day28-Harness工程.html>)：Prompt／Context／Harness 三层、读失败轨迹、运行规则的代价、长任务 | 第 4 步：`--day 28`（加不加程序检查） |
| Day 29 | 独立练习：把本周结果整合进 PRD 的“Agent 技术方案” | — |

真实运行要用你自己的 API Key（DeepSeek 或阿里云百炼）。仓库里没有任何 key，也请不要把你的 key 写进文件或提交到 GitHub。

在 GitHub 网页上点开 `.html` 文件只会显示源代码。请下载后用浏览器打开，或通过仓库的 GitHub Pages 访问。

案例数据沿用 Day 04 PRD 的 A-1／A-2 模拟案例；Day 24、27 用的 14 天跟踪表（`lab/data/tracking_14d.json`）也是教学模拟数据，不代表真实店铺。
