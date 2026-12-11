# xborder_ecom_ai_pm

跨境电商运营转向跨境电商 AI 产品经理的教学计划与配套材料。

课程共 **46 天、约 92 小时**，包含 29 次交流和 17 天独立练习。围绕学员的真实运营场景，逐步完成调研、需求提炼、产品功能设计、PRD、原型、Demo、评测与迭代；第四周把主项目做成 Agent、逐项练习 Agent 机制，第六周独立完成多 Agent Capstone，并整理成可讲解的项目材料。

## 从哪里开始

1. **看课程安排**：[index.html](index.html) 是课程首页，讲学完能做到什么、对应岗位、六项能力和你的起点；[schedule.html](schedule.html) 是 Day 01–Day 46 的教学安排。下载到本地后，用浏览器打开即可查看，无需启动服务。
2. **找当天材料**：按下方的材料目录阅读方法、案例和模板；在 GitHub 上点击 Markdown 文件即可阅读。
3. **第一次使用 Git**：先看 [给非技术人员的 GitHub 使用手册](<attachments/0. github-basics/给非技术人员的GitHub使用手册.md>)，其中包含 Windows / Mac 打开命令窗口、首次克隆、分支操作、上传和常见报错说明。

## 课程怎么推进

| 阶段 | 主要内容 |
| --- | --- |
| 第一周 · Day 01–07 | Day 01–03：调研 → 候选需求 → 功能推导与业务初稿；Day 04：竞品追踪工作台 PRD、页面与状态设计；随后制作 Demo |
| 第二周 · Day 08–14 | Day 08 原型走查与用户试用；从模型能力认识产品形态与人机协作；Day 10 以「知 AI」示范制作概念学习 PWA，练习正常与异常交互并补充同一份 PRD |
| 第三周 · Day 15–21 | 请求与数据流、Workflow／Agent 与执行图、PRD 评审；离线评测、评分校准与一轮对照迭代 |
| 第四周 · Day 22–29 | Agent 机制与工程实践：模型调用与 KV Cache、手写 Agent 循环与工具调用、上下文与记忆、Skills 与 MCP、子 Agent 与多 Agent、Harness；每项都用开发样例做对照实验 |
| 第五周 · Day 30–36 | 评测复盘与试用版本选择、业务价值与实验分析、Skill／MCP 演示与交付评审、项目终验 |
| 第六周 · Day 37–44 | Capstone：独立完成多 Agent 商家经营周复盘（主管 Agent + 竞品价格、广告、库存专员），与单 Agent 对照，终验并答辩 |
| 结课 · Day 45–46 | 材料定稿、独立讲解与完整模拟 |

Day 01–04 聚焦**日常竞品跟踪如何辅助运营决策**。Day 01 先区分产品开发／选品的市场调研与运营的日常跟踪，再示范访谈和报告；Day 02 从核验、比较与判断中提出 2–3 条候选需求，标明证据缺口并推荐一项；Day 03 先浏览完整 PRD 框架，再从一条价格／促销跟踪需求推导功能，参照同一方案的示例写成业务版 PRD 初稿。Day 04 将数据整理与辅助判断展开为工作台 PRD：截图／Excel／Word 导入 → 提取核对 → 跟踪表与比较 → 模型辅助解读 → 运营取舍。首版解读价格／促销，输出发现、关注理由、待核实项与有条件的处理方向；确定不做爬虫，不自动执行经营动作。

现有材料提供了跟踪流程和判断思路，完整的连续记录与真实处理案例仍待补充。课堂模拟样例单独标注，不作为已验证的需求或收益；桌麦市场报告归入市场调研参考，不与跟踪证据混用。

业务版是同一份 PRD 的第一版，先写清业务行为与验收，再随学习补充 AI 交互、架构、数据和评测。Day 04 设计“资料准备 → 分析工作台”的页面、状态和规则，Day 05–07 制作并完善 Demo；Day 08 再正式走查正常完成、部分失败、修改后三条路径，将发现回写 PRD，并准备用户试用。原型中的提取和模型结果均为教学模拟；目录内旧 SSD 原型仅作历史参考。

[Day 05 · 应用形态、PE 与 Demo 入门](schedule.html#day-05) 先用“导入资料、分析、保存日报”的例子认识**前端、后端、数据库与 API**，顺带区分浏览器、服务器、临时状态和真正保存；补充词汇随课查阅，不要求背诵或搭建技术架构。再用对照表区分 **Application / App、Web 应用、本地运行的 Web 应用、PWA 与 HTML**，认识 `file://`、`localhost` 和 `npm run dev`，不把应用组成、产品形态和开发方式混为一谈。随后写 Prompt 并搭建同一个 Demo，使用说明补齐形态、启动方法、数据保存位置、联网依赖和当前限制。PWA 在 Day 05 只认概念，Day 10 再制作，Day 13 检查手机体验与离线范围；请求链路在 Day 15 详细展开。

[Day 09 · AI 基础①：从模型能力到产品形态](schedule.html#day-09) 以“为什么同样是 AI，用起来却不一样”为主问题。先讲模型能力、训练与推理、上下文和输出局限，再用运营日报例子认识**手动导入、Workflow、爬虫、API、MCP 与 Plugin**。用“问工具清单、填条件调用、接收结果”讲清 MCP，再区分业务 API 与安装／启用的插件功能包；资料仍要解析、核对和筛选，安装、连接与授权分别确认。随后比较 NotebookLM 的资料研究、Lovart 的成果共创、Claude Cowork 的任务委派与 n8n 的流程编排。学员用“如何表达意图、围绕什么工作、谁决定下一步、何时触发与持续多久”四个问题比较产品，区分 AI-native、交互方式与自主程度。当天只解释资料路径与形态选择，不安装插件或新增采集、接入实现；Day 11–12 练交互，Day 15–17 再解释执行架构。

学员将 Day 09 的判断整理为同一组 **3–5 张学习卡**，覆盖模型基础、上下文获取、产品形态与人机协作；每张包含解释、运营例子、来源及核对日期、自测题与解析。至少一张比较产品形态并说明工作台选择理由，一张比较取数方式及其组合关系，不另外增加交付物。Day 10 只将其中符合 OpenAI／Anthropic 官方来源要求的 AI 概念卡编入学习 PWA；产品比较与工作台选择理由保留在课堂笔记。不足 3–5 张时复用示范版已核验的概念内容，不增加额外写卡任务。

[Day 10 · 概念先行的学习 PWA](schedule.html#day-10) 使用 **[「知 AI · 概念学习手册」](https://ai-concept-notebook.jennifer-kuang12.chatgpt.site)** 作为示范（私有入口，需登录并具备访问权限）。按“概念 → 易混点 → 小测 → 可选亚马逊店铺例子 → 复习”学习；每课标注官方文档章节、原文链接、核验日期与适用范围。示范版已有 6 个单元、23 个概念，Day 10 先选 3–5 个；阅读、概念小测、例子练习和复习分别记录。Day 13 检查手机、进度恢复与离线范围。

[Day 10 课堂说明](<attachments/10. ai-learning/Day10-AI知识学习PWA.md>)与教学安排同日归档；**PWA 源码按要求放在 [Day 11 目录](<attachments/11. ai-interaction/ai-knowledge-pwa/README.md>)**。源码归档位置不改变 Day 10 的教学安排。主项目 Demo、学员自建 PWA 和最终项目材料分别记录贡献；示范站不直接计作学员独立成果。

[第四周 · Agent 机制与工程实践](schedule.html#week-4) 把主项目的日报任务做成“日报 Agent”：Day 22 直接调用模型，看 token、KV Cache 与推理的代价；Day 23 手写最小 Agent，练工具调用与计划；Day 24–25 做上下文与记忆对照；Day 26 写 Skill、接 MCP；Day 27 拆出子 Agent；Day 28 把失败变成运行规则（Harness）；Day 29 把 Agent 方案写进 PRD，并用数据选定试用版本。不使用 Agent 框架，老师提供骨架，学员用 vibe coding 修改，每项实验只改一个变量。

[第六周 · Capstone](schedule.html#week-6) 由学员独立完成：在电商商家经营场景做一个多 Agent 每周经营复盘，主管 Agent 统筹竞品价格、广告、库存 3 个专员，输出本周最该处理的 3 件事；用老师准备的、事先埋好问题的模拟店铺数据评测，与单 Agent 对照，最后终验并答辩。

## 材料目录

| 目录 | 内容与入口 |
| --- | --- |
| `attachments/0. github-basics/` | [GitHub 使用手册](<attachments/0. github-basics/给非技术人员的GitHub使用手册.md>)：命令窗口、clone / pull、分支、提交与推送、常见问题 |
| `attachments/1. user-research/` | [怎么做用户调研](<attachments/1. user-research/怎么做用户调研.md>)、[用户调研报告模板](<attachments/1. user-research/用户调研报告模板.md>)、[亚马逊运营调研示例：日常竞品跟踪](<attachments/1. user-research/用户调研报告-亚马逊精品运营-20260914.md>) |
| `attachments/2. product-sense/` | ① [主课件：学方法](<attachments/2. product-sense/Day02产品需求提炼.md>) → ② [四类案例与答案：降价、改图、流量、差评](<attachments/2. product-sense/Day02课堂练习与参考答案.md>) → ③ [提交模板：填需求清单](<attachments/2. product-sense/产品需求清单模板.md>)。选一例主练、一例对照，只交主练案例的一份需求清单。 |
| `attachments/3. prd/` | ① [PRD 写作模板](<attachments/3. prd/PRD写作模板.md>)；② [业务版 PRD 编写指南与示例](<attachments/3. prd/Day03业务版PRD编写指南.md>)；③ [一条需求怎样变成功能](<attachments/3. prd/Day03产品功能设计.md>)。课堂顺序为①看框架 → ③推导 → ②成文；当天交一份业务版 PRD 初稿。 |
| `attachments/4. prototype/` | [业务版 PRD](<attachments/4. prototype/业务版PRD-竞品追踪工作台.md>) → [可点击原型：三条路径](<attachments/4. prototype/竞品追踪工作台-交互原型.html>)。Day 04 设计页面、状态与业务规则；正式走查在 Day 08。 |
| `attachments/5. demo/` | [Day 05 主课件：前后端与数据基础、应用对照表、PE 与 Demo](<attachments/5. demo/Day05-PE与Demo入门.md>)；[原始 HTML Demo](<attachments/5. demo/index.html>)（保留不改）；[桌麦市场调研.xlsx](<attachments/5. demo/桌麦市场调研.xlsx>) 为市场调研参考，不作为 Day 01–03 日常竞品跟踪的证据或练习输入 |
| `attachments/8. walkthrough/` | [Day 08 原型走查指南](<attachments/8. walkthrough/Day08原型走查指南.md>)：对照 Day 04 的 PRD 与原型检查三条路径，再准备用户试用。 |
| `attachments/9. llm & ai_product/` | [AI 如何获取运营上下文：MCP 三步问答、API 与 Plugin 对照](<attachments/9. llm & ai_product/Day09-AI如何获取运营上下文.md>)；[Day 09 材料与工作台代码入口](<attachments/9. llm & ai_product/README.md>) |
| `attachments/10. ai-learning/` | [Day 10 · AI 知识学习 PWA](<attachments/10. ai-learning/Day10-AI知识学习PWA.md>)：示范入口、课堂安排、概念来源要求与 Day 13 手机验收 |
| `attachments/11. ai-interaction/` | [Day 11 材料目录](<attachments/11. ai-interaction/README.md>)；[知 AI PWA 源码与运行说明](<attachments/11. ai-interaction/ai-knowledge-pwa/README.md>)；原有交互讲义保留 |
| `attachments/12. agent-practice/` | [第四周目录](<attachments/12. agent-practice/README.md>)：Day 22、23、24、26、27、28 的互动自学课件；[实验说明](<attachments/12. agent-practice/lab/README.md>)：用本地小助手和你自己的 API Key 在课件里真实运行，附 MCP server 模板和 Skill 示例 |
| `attachments/15. architecture-eval/` | [第三周目录](<attachments/15. architecture-eval/README.md>)：Day 15–19 的互动自学课件（请求与数据流、Workflow 与 Agent、动态执行与 PRD 评审、两次离线评测）；Day 20–21 的任务单在 Day 19 课件末尾；Day 17 可以用你自己的 API Key 在页面里真实运行 |

## 首次下载到电脑

先按 GitHub 手册打开命令窗口：Windows 使用 Git Bash，Mac 使用终端。进入想存放项目的文件夹后，逐行执行：

```bash
git clone 仓库网址
cd 文件夹名
git status
```

把“仓库网址”换成 GitHub 仓库页面 **Code → HTTPS** 下的克隆地址，把“文件夹名”换成克隆生成的目录名称。`git clone` 会自动创建文件夹，不需要提前再建一个同名文件夹。

如果已经克隆过，直接进入已有仓库；后续更新使用 `git pull`，具体分支选择和操作顺序见手册。只有下载 ZIP 解压出的文件时，可以阅读材料，但需要通过 `clone` 获取 Git 仓库才能按手册提交和推送。

## 怎么更新

教案维护根目录的两页：`index.html`（课程首页）和 `schedule.html`（46 天教学安排）；附件按 `attachments/` 下的课程编号目录归档。

1. 修改前先按 GitHub 手册检查仓库状态、更新相应分支；新任务可使用 `update-docs` 这样的分支名。
2. 改教案时，更新对应的页面（逐日安排在 `schedule.html`），并同步该页顶部的“最后更新”日期。
3. 修改已有附件时，尽量保留文件名和路径。确需重命名或移动目录时，同步修正首页、README 和其他文档里的引用。
4. 新增附件时，放入对应编号目录，并在首页对应课程和 README 中补上入口。
5. 用浏览器检查首页，确认课程安排、附件链接和模板说明一致，再提交并推送自己的分支。
6. 通过 Pull Request 评审并合并到 `main`。把分支推送到 GitHub 不等于已经合并到 `main`。

## 发布到 GitHub Pages

如需把课程首页发布成网页，可由仓库维护者在 GitHub 上配置：

1. 打开仓库的 **Settings → Pages**。
2. 在 **Build and deployment → Source** 中选择 **Deploy from a branch**。
3. 选择 **main** 分支和 **/(root)** 文件夹，点击 **Save**。

配置方法见 [GitHub Pages 官方说明](https://docs.github.com/en/pages/getting-started-with-github-pages/configuring-a-publishing-source-for-your-github-pages-site)。部署完成后，以 Pages 页面显示的实际访问地址为准。

按上述配置，后续改动合并并推送到远端 `main` 后，会触发网页更新；仅推送个人分支不会更新正式网页。
