# 实验：真实的模型调用

Day 17、22、24、26、27、28 的课件里各有一步要真实调用模型，先按下面“在课件里真实运行”开本地小助手。其余实验是选做：课件里的数字是示意，想亲眼看真实的 token、缓存和工具调用，就运行这里的脚本。只用 Python 自带的库，不需要安装依赖。

## 用你自己的 API Key

每位学员用自己的 DeepSeek 或阿里云百炼 key。课程仓库里没有任何 key；你的 key 也不要写进文件、发到群里或提交到 GitHub。两种给法：

- 在终端设置环境变量，只对当前终端窗口有效：`export DEEPSEEK_API_KEY="你的 key"`（Windows PowerShell：`$env:DEEPSEEK_API_KEY="你的 key"`）。
- 网页模式里，粘贴到课件的 key 输入框。key 只经过这台电脑上的小助手，不保存、不打印，关掉页面就没了。

## 在课件里真实运行

浏览器不允许网页直接调用 DeepSeek 和百炼（它们的接口不接受网页跨域调用），所以要在电脑上开一个只在本机运行的小助手，由它转发请求：

```bash
cd "attachments/12. agent-practice/lab"
python3 lab22.py web            # 打开 Day 22；Windows：py lab22.py web
python3 lab22.py web --day 24   # 打开 Day 24；26、27、28 同理
python3 lab22.py web --day 17   # 第三周的 Day 17（课件在 attachments/15. architecture-eval/，小助手会自己找到）
```

浏览器会打开 `http://127.0.0.1:8022/`，就是那一天的课件本身。到要真实运行的那一步，点“都跑”或单独“运行”：

| 课件 | 真实对照什么 | 每次请求只差什么 |
| --- | --- | --- |
| Day 17 第 3 步 | 不给决定规则和给 4 条决定规则（4 个情况同时发） | 系统提示里有没有 4 条决定规则 |
| Day 22 第 4 步 | 关闭推理和开启推理 | 推理开关 |
| Day 24 第 3 步 | 全量、按需、按需＋记忆 | 记录怎么给、有没有记忆 |
| Day 26 第 5 步 | 没有 Skill 和有 Skill | 系统提示里有没有 SKILL.md 全文 |
| Day 27 第 4 步 | 单 Agent 和拆成 3 个子 Agent＋主 Agent | 一次调用还是四次调用 |
| Day 28 第 4 步 | 只调用一次和加程序检查（不过就重写一次） | 有没有检查和重写 |

每一次调用的完整请求和返回都保存在 `results/`（文件名以 `day24-web-` 这样开头），里面没有 key。

- 还没有 key、想先看流程：`python3 lab22.py web --mock`（模拟数据，不能用来评分）。
- 用千问：在页面里把服务商换成“千问（百炼）”，填百炼的 key。
- 用完回到终端，按 Ctrl+C 关闭小助手。

小助手只监听本机地址，只接受它自己打开的页面发来的请求，也只把请求转发给 DeepSeek 或百炼的官方接口。

## Day 26：MCP server 模板和 Skill 示例

`mcp_server.py` 把 Day 23 的 3 个只读工具（`read_records`、`compare_prices`、`read_own_product`）包装成本地 MCP server，走标准输入输出（stdio），只用 Python 自带的库。

```bash
python3 mcp_server.py --selftest   # 不用客户端：模拟一次握手、要工具清单、调用工具，打印每一条真实消息
```

接到支持 MCP 的客户端：在客户端的 MCP 设置里添加一个 stdio server，命令是 `python3`，参数是 `mcp_server.py` 的完整路径。很多客户端用下面这种 JSON 配置：

```json
{
  "mcpServers": {
    "tracking": { "command": "python3", "args": ["/你电脑上的完整路径/lab/mcp_server.py"] }
  }
}
```

连上以后，在客户端里问“比较 B0COMPA001 在 2026-09-10 和 2026-09-11 的标价”，看它调用了哪个工具。客户端问你“允许吗”，那一步就是授权。

`skills/competitor-daily-report/SKILL.md` 是一个写好的“竞品日报”Skill：文件夹名和 `name` 相同，正文写什么时候用、执行步骤、输出模板和核对清单。Day 26 课件第 4 步可以改出你自己的版本。

## 命令行实验（选做）

```bash
cd "attachments/12. agent-practice/lab"
python3 --version                    # 能显示版本号即可
export DEEPSEEK_API_KEY="你的 key"
```

想先熟悉流程，可以在命令后面加 `--mock`：不联网、不花钱，但结果是预先写好的，不能写进结论。

想算费用，先到服务商官网价格页核对单价，填进 `prices.json`（每百万 tokens）；留空时只显示 token 数。运行结果都保存在 `results/`。

### Day 22：一次模型调用

| 命令 | 看什么 |
| --- | --- |
| `python3 lab22.py anatomy` | 一次请求和完整返回；`usage` 里输入、输出、命中、未命中各多少 |
| `python3 lab22.py followup` | 追问一轮后，第 2 轮的输入包含了第 1 轮的全部内容 |
| `python3 lab22.py cache` | 连发 6 次：相同内容、只改结尾、开头加时间，比较命中和耗时 |
| `python3 lab22.py reasoning` | 关闭和开启推理各跑 3 次（同样的上下文和长度上限），生成逐条评分表 |

### Day 23：手写最小 Agent

`lab23.py` 是一个约 200 行的 Agent 循环：模型提出工具调用，程序执行三个只读工具（`read_records`、`compare_prices`、`read_own_product`），把结果追加进 messages，直到模型写出日报或达到最大步数。数据在 `data/tracking_db.json`，和课件第 2 步的跟踪表一致。

| 命令 | 看什么 |
| --- | --- |
| `python3 lab23.py` | 每一轮谁在做什么：模型调用了哪个工具、程序返回了什么、累计 token 和缓存命中 |
| `python3 lab23.py --vague` | 工具说明写得含糊时，模型会不会漏填参数、用错工具 |
| `python3 lab23.py --plan` | 要求先列计划后，调用顺序和次数有没有变化 |
| `python3 lab23.py --max-steps 3` | 上限太低时，循环怎样被强制停止 |

工具参数不对时，程序返回“错误＋怎么改”，不会替模型猜；读一读轨迹里模型是怎样根据错误说明改正的。

### 换成千问

```bash
export QWEN_API_KEY="你的 key"
python3 lab22.py cache --provider qwen
python3 lab23.py --provider qwen
```

千问用 `prompt_tokens_details.cached_tokens` 报告缓存命中，脚本已统一换算。千问开启思考要用流式调用：命令行的 `reasoning` 实验只支持 DeepSeek，网页模式两家都能比较。

## 常见报错

| 提示 | 先检查 |
| --- | --- |
| 没找到 API Key | 是否在同一个终端窗口里设置了环境变量 |
| HTTP 401 | key 是否完整、是否属于所选服务商 |
| HTTP 402 | 账户余额 |
| HTTP 429 | 稍等再试，或把 `--runs` 调小 |
| 连不上模型服务 | 网络和代理设置 |
| CERTIFICATE_VERIFY_FAILED | macOS 上用 python.org 安装的 Python：先双击运行“应用程序 › Python 3.x › Install Certificates.command” |
| 页面提示“连不上本地小助手” | 终端里的小助手是否还开着；重新运行 `python3 lab22.py web` |
| 页面提示“小助手重启过” | 刷新页面 |
| 端口被占用 | 加 `--port 8123` 换一个端口 |
| 没找到 Day N 的课件 | 课件和 lab 文件夹要在同一个上级文件夹里；`--day` 后面写数字，例如 `--day 24` |
| MCP 客户端连不上 | 先跑 `python3 mcp_server.py --selftest`；配置里要写完整路径；Windows 把 `python3` 换成 `py` 或 `python` |

缓存是服务商“尽力而为”的功能，前一两次没命中很正常；可以加 `--pause 15` 拉长间隔再试，如实记录结果。

资料：[MCP：动手写 server](https://modelcontextprotocol.io/docs/develop/build-server) · [Skills 开放标准](https://agentskills.io/specification) · [DeepSeek 上下文缓存](https://api-docs.deepseek.com/zh-cn/guides/kv_cache) · [DeepSeek 思考模式](https://api-docs.deepseek.com/zh-cn/guides/thinking_mode) · [DeepSeek 工具调用](https://api-docs.deepseek.com/zh-cn/guides/tool_calls) · [百炼上下文缓存](https://help.aliyun.com/zh/model-studio/context-cache) · [百炼深度思考](https://www.alibabacloud.com/help/zh/model-studio/deep-thinking)。核对日期：2026-12-09。
