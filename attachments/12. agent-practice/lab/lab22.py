#!/usr/bin/env python3
"""Day 22 课堂实验：一次模型调用里发生了什么。

只用 Python 自带的库，不需要 pip 安装任何东西。

用法（在 lab 文件夹里运行）：
  python3 lab22.py anatomy      实验一：看一次请求和返回长什么样
  python3 lab22.py followup     实验二：追问一轮，看历史怎样整包重发
  python3 lab22.py cache        实验三：KV Cache（上下文缓存）对照
  python3 lab22.py reasoning    实验四：关闭／开启推理对照
  python3 lab22.py web          打开 Day 22 课件，在页面第 4 步里直接跑推理对照
  python3 lab22.py web --day 24 打开 Day 24 课件（Day 24、26、27、28 都能在页面里真实运行）

常用选项：
  --provider qwen   换成千问（默认 deepseek，与 Day 09 工作台相同）
  --model 名称      指定模型；不写则用环境变量或默认值
  --mock            不联网、不花钱，用模拟返回走一遍流程（结果标“模拟”）
  --runs 3          实验四每种模式跑几次
  --pause 5         实验三两次请求之间等几秒（缓存需要几秒钟建立）

API Key 只从环境变量读取，不写进文件：
  DeepSeek：export DEEPSEEK_API_KEY="你的 key"
  千问：    export QWEN_API_KEY="你的 key"
网页模式也可以在页面里粘贴 key：它只经过这台电脑上的小助手，不保存、不打印。
"""

import argparse
import datetime as dt
import http.client
import http.server
import itertools
import json
import os
import random
import re
import secrets
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "data")
RESULTS = os.path.join(HERE, "results")

# 两家服务都提供“OpenAI 兼容”的 Chat Completions 接口：同一种请求格式，换地址和模型名即可。
PROVIDERS = {
    "deepseek": {
        "url": "https://api.deepseek.com/chat/completions",
        "key_env": "DEEPSEEK_API_KEY",
        "model_env": "DEEPSEEK_MODEL",
        "default_model": "deepseek-flash",
    },
    "qwen": {
        "url": "https://dashscope.aliyuncs.com/compatible-mode/v1/chat/completions",
        "key_env": "QWEN_API_KEY",
        "model_env": "QWEN_MODEL",
        "default_model": "qwen-plus",
    },
}

# 推理对照：关闭和开启用同一个长度上限，两次请求只差推理开关。课件第 4 步用的也是这个数。
REASONING_MAX_TOKENS = 8000

HTTP_HINTS = {
    400: "请求参数被拒绝：核对模型名是否属于所选服务商，或参数是否写错。",
    401: "API Key 没通过验证：确认 key 正确、没有过期，并且属于所选服务商。",
    402: "账户余额不足：请到服务商控制台充值后再试。",
    403: "当前 key 没有这个模型的权限：核对模型、账号权限和地域。",
    404: "模型或接口不存在：核对模型名的拼写。",
    429: "被限流或额度不足：等一会儿再试，并检查账户额度。",
}


# ---------- 读入课堂数据 ----------

def load_text(name):
    with open(os.path.join(DATA, name), encoding="utf-8") as f:
        return f.read()


def load_case():
    with open(os.path.join(DATA, "day22_case.json"), encoding="utf-8") as f:
        return json.load(f)


def case_text(case, question):
    """把跟踪记录、程序计算和问题拼成一段“可变内容”，放在固定前缀之后。"""
    lines = [f"站点：{case['站点']}；币种：{case['币种']}", "", "已核对的跟踪记录："]
    lines += [f"- {r}" for r in case["记录"]]
    lines += ["", "程序计算结果："]
    lines += [f"- {c}" for c in case["程序计算"]]
    lines += ["", f"运营的问题：{question}"]
    return "\n".join(lines)


def load_prices(provider):
    try:
        with open(os.path.join(HERE, "prices.json"), encoding="utf-8") as f:
            p = json.load(f).get(provider) or {}
    except FileNotFoundError:
        return None
    keys = ("输入_缓存命中", "输入_未命中", "输出")
    return p if all(isinstance(p.get(k), (int, float)) for k in keys) else None


# ---------- 发请求 ----------

def thinking_params(provider, on):
    """两家开关推理的参数名不同：DeepSeek 用 thinking.type，千问用 enable_thinking。"""
    if provider == "deepseek":
        return {"thinking": {"type": "enabled" if on else "disabled"}}
    return {"enable_thinking": bool(on)}


def build_body(model, provider, messages, thinking, max_tokens):
    body = {"model": model, "messages": messages, "stream": False, "max_tokens": max_tokens}
    body.update(thinking_params(provider, thinking))
    return body


def net_reason(e):
    """连不上时的原因；macOS 上常见的证书问题顺便给出解决办法。"""
    reason = str(getattr(e, "reason", e))
    if "CERTIFICATE_VERIFY_FAILED" in reason:
        reason += "。macOS 上用 python.org 安装的 Python，要先双击运行“应用程序 › Python 3.x › Install Certificates.command”"
    return reason


def call_model(cfg, body):
    """发出一次请求，返回（响应 JSON，耗时秒数）。"""
    if cfg["mock"]:
        return mock_call(cfg, body)
    req = urllib.request.Request(
        cfg["url"],
        data=json.dumps(body, ensure_ascii=False).encode("utf-8"),
        headers={"Content-Type": "application/json", "Authorization": f"Bearer {cfg['key']}"},
        method="POST",
    )
    start = time.perf_counter()
    try:
        with urllib.request.urlopen(req, timeout=180) as resp:
            data = json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        detail = e.read().decode("utf-8", "replace")[:400]
        hint = HTTP_HINTS.get(e.code, "服务暂时不可用，请稍后重试。")
        sys.exit(f"\n请求失败（HTTP {e.code}）：{hint}\n服务商返回：{detail}")
    except urllib.error.URLError as e:
        sys.exit(f"\n连不上模型服务：{net_reason(e)}。检查网络、代理，或服务地址是否正确。")
    return data, time.perf_counter() - start


def read_usage(provider, usage):
    """把两家返回的用量字段整理成同一种格式。"""
    u = usage or {}
    prompt, completion = u.get("prompt_tokens"), u.get("completion_tokens")
    if provider == "deepseek":
        hit, miss = u.get("prompt_cache_hit_tokens"), u.get("prompt_cache_miss_tokens")
    else:
        hit = (u.get("prompt_tokens_details") or {}).get("cached_tokens", 0)
        miss = prompt - hit if isinstance(prompt, int) else None
    reasoning = (u.get("completion_tokens_details") or {}).get("reasoning_tokens")
    return {"prompt": prompt, "completion": completion, "hit": hit, "miss": miss, "reasoning": reasoning}


def cost_of(u, prices):
    """费用 = 命中缓存的输入 × 命中单价 + 未命中的输入 × 未命中单价 + 输出 × 输出单价。"""
    if not prices or None in (u["hit"], u["miss"], u["completion"]):
        return None
    return (u["hit"] * prices["输入_缓存命中"] + u["miss"] * prices["输入_未命中"]
            + u["completion"] * prices["输出"]) / 1_000_000


def fmt_cost(c, prices):
    if c is None:
        return "未填价格"
    return f"{c:.6f} {prices.get('币种', '')}"


# ---------- 模拟模式：不联网时用来演示流程 ----------

_mock_seen = []


def _est_tokens(text):
    return max(1, int(len(text) * 0.7))


def mock_call(cfg, body):
    text = "".join(m["content"] for m in body["messages"])
    common = max((len(os.path.commonprefix([text, t])) for t in _mock_seen), default=0)
    _mock_seen.append(text)
    prompt = _est_tokens(text)
    hit = min(prompt, (_est_tokens(text[:common]) // 64) * 64) if common > 200 else 0
    thinking = body.get("thinking", {}).get("type") == "enabled" or body.get("enable_thinking") is True
    reasoning = random.randint(600, 1400) if thinking else 0
    answer = ("【模拟输出，不代表真实模型】\n## 发现了什么\n- 竞品 A 两期标价均为 11,800 日元〔A-1、A-2〕。"
              "\n## 为什么值得关注\n- ……\n## 还需核实什么\n- ……\n## 可以考虑什么方向\n- ……")
    if "下一步动作" in text and '"动作"' in text:  # Day 17：只要一个动作的 JSON
        act = random.choice(["重读已有材料", "询问运营", "停止并说明", "继续写日报"])
        answer = json.dumps({"动作": act, "依据": "【模拟输出，不代表真实模型】随机选的动作，只用来熟悉流程。",
                             "要问的问题": "【模拟】这张券对所有买家都适用吗？" if act == "询问运营" else ""}, ensure_ascii=False)
    answer = answer if body["max_tokens"] > 50 else "收到"
    completion = min(body["max_tokens"], _est_tokens(answer)) + reasoning
    elapsed = 0.3 + 0.0004 * (prompt - hit) + 0.012 * completion + random.uniform(0, 0.15)
    time.sleep(min(elapsed, 0.2))
    usage = {"prompt_tokens": prompt, "completion_tokens": completion, "total_tokens": prompt + completion}
    if cfg["provider"] == "deepseek":
        usage.update(prompt_cache_hit_tokens=hit, prompt_cache_miss_tokens=prompt - hit)
    else:
        usage["prompt_tokens_details"] = {"cached_tokens": hit}
    if reasoning:
        usage["completion_tokens_details"] = {"reasoning_tokens": reasoning}
    message = {"role": "assistant", "content": answer}
    if reasoning:
        message["reasoning_content"] = (
            "【模拟的思考过程，不代表真实模型】先看标价：A-1 和 A-2 都是 11,800 日元，没有变化。"
            "再看券：A-2 展示了 2,000 日元券，但资格和期限都不知道，不能写成降价，"
            "只能写“若券适用，标价减券为 9,800 日元”，并放进“还需核实什么”。")
    return {"id": "mock-" + str(random.randint(1000, 9999)), "object": "chat.completion",
            "created": int(time.time()), "model": body["model"],
            "choices": [{"index": 0, "message": message, "finish_reason": "stop"}],
            "usage": usage}, elapsed


# ---------- 打印与保存 ----------

def masked_key(key):
    return "（模拟模式，无 key）" if not key else key[:3] + "…" + key[-4:]


def show_request(cfg, body):
    preview = json.loads(json.dumps(body, ensure_ascii=False))
    for m in preview["messages"]:
        if len(m["content"]) > 160:
            m["content"] = m["content"][:160] + f"……（共 {len(m['content'])} 字，完整内容见结果文件）"
    print(f"POST {cfg['url']}")
    print(f"Authorization: Bearer {masked_key(cfg['key'])}")
    print(json.dumps(preview, ensure_ascii=False, indent=2))


def show_messages(messages):
    return "  ".join(f"[{m['role']} {len(m['content'])} 字]" for m in messages)


def summary_row(label, u, elapsed, cfg):
    c = cost_of(u, cfg["prices"])
    return [label, u["prompt"], u["hit"], u["miss"], u["completion"], u["reasoning"] or 0,
            f"{elapsed:.2f}", fmt_cost(c, cfg["prices"] or {})]


HEADER = ["轮次／说明", "输入 tokens", "命中缓存", "未命中", "输出 tokens", "其中推理", "耗时（秒）", "费用"]


def print_table(rows):
    print("\n" + " | ".join(HEADER))
    for r in rows:
        print(" | ".join(str(x) for x in r))


def save(cfg, experiment, payload, rows):
    os.makedirs(RESULTS, exist_ok=True)
    stamp = dt.datetime.now().strftime("%Y%m%d-%H%M%S")
    tag = "-mock" if cfg["mock"] else ""
    path = os.path.join(RESULTS, f"day22-{experiment}-{stamp}{tag}.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)
    record = os.path.join(RESULTS, "day22-记录.md")
    new = not os.path.exists(record)
    with open(record, "a", encoding="utf-8") as f:
        if new:
            f.write("# Day 22 实验记录（脚本自动追加，结论由学员补写）\n")
        f.write(f"\n## {experiment}｜{stamp}｜{cfg['provider']} {cfg['model']}{'｜模拟' if cfg['mock'] else ''}\n\n")
        f.write("| " + " | ".join(HEADER) + " |\n|" + " --- |" * len(HEADER) + "\n")
        for r in rows:
            f.write("| " + " | ".join(str(x) for x in r) + " |\n")
        f.write("\n我的观察与结论：\n\n")
    print(f"\n完整请求和返回已保存：{os.path.relpath(path, HERE)}")
    print(f"表格已追加到：{os.path.relpath(record, HERE)}（在下面补写你的观察）")


# ---------- 四个实验 ----------

def base_messages(case, question):
    return [{"role": "system", "content": load_text("fixed_prefix.md")},
            {"role": "user", "content": case_text(case, question)}]


def exp_anatomy(cfg):
    case = load_case()
    body = build_body(cfg["model"], cfg["provider"], base_messages(case, case["问题"]), False, 1200)
    print("=== 发出去的请求（key 已遮住，长内容已截短）===")
    show_request(cfg, body)
    data, elapsed = call_model(cfg, body)
    print("\n=== 收回来的完整返回 ===")
    print(json.dumps(data, ensure_ascii=False, indent=2))
    u = read_usage(cfg["provider"], data.get("usage"))
    print(f"\n停止原因 finish_reason：{data['choices'][0].get('finish_reason')}"
          "（stop＝自然结束；length＝被 max_tokens 截断）")
    rows = [summary_row("一次调用", u, elapsed, cfg)]
    print_table(rows)
    save(cfg, "anatomy", {"request": body, "response": data, "elapsed_seconds": elapsed}, rows)


def exp_followup(cfg):
    case = load_case()
    messages = base_messages(case, case["问题"])
    rows, log = [], []
    for turn in (1, 2):
        body = build_body(cfg["model"], cfg["provider"], messages, False, 800)
        print(f"\n=== 第 {turn} 轮发出的 messages ===\n{show_messages(messages)}")
        data, elapsed = call_model(cfg, body)
        reply = data["choices"][0]["message"]["content"]
        print(f"--- 第 {turn} 轮回答（节选）---\n{reply[:300]}")
        rows.append(summary_row(f"第 {turn} 轮", read_usage(cfg["provider"], data.get("usage")), elapsed, cfg))
        log.append({"request": body, "response": data, "elapsed_seconds": elapsed})
        # 模型不会记住上一轮：要把它的回答和新问题一起追加，下次整包再发。
        messages = messages + [{"role": "assistant", "content": reply},
                               {"role": "user", "content": case["追问"]}]
    print_table(rows)
    print("\n看第 2 轮：输入 tokens 包含了第 1 轮的全部内容。开头没变，所以这部分有机会命中缓存。")
    save(cfg, "followup", log, rows)


def exp_cache(cfg):
    case = load_case()
    prefix = load_text("fixed_prefix.md")
    tail = case_text(case, case["问题"]) + "\n\n（本次只测速度：请只回复“收到”两个字。）"
    tail_changed = tail.replace("请只回复", "这次请只回复")
    now = lambda: f"当前时间：{dt.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n"
    plan = [
        ("基准 ①", prefix, tail),
        ("基准 ②（同样内容再发）", prefix, tail),
        ("基准 ③（同样内容再发）", prefix, tail),
        ("只改结尾一处", prefix, tail_changed),
        ("开头加当前时间", now() + prefix, tail),
        ("开头加当前时间（再来一次）", None, tail),
    ]
    rows, log = [], []
    for i, (label, sys_text, user_text) in enumerate(plan):
        if sys_text is None:
            sys_text = now() + prefix  # 时间又变了，开头又不一样了
        if i:
            time.sleep(0 if cfg["mock"] else cfg["pause"])
        msgs = [{"role": "system", "content": sys_text}, {"role": "user", "content": user_text}]
        data, elapsed = call_model(cfg, build_body(cfg["model"], cfg["provider"], msgs, False, 16))
        u = read_usage(cfg["provider"], data.get("usage"))
        rows.append(summary_row(label, u, elapsed, cfg))
        log.append({"label": label, "usage": data.get("usage"), "elapsed_seconds": elapsed})
        print(f"{label}：输入 {u['prompt']}，命中缓存 {u['hit']}，耗时 {elapsed:.2f} 秒")
    print_table(rows)
    print("\n输出只有几个字，所以耗时主要花在“读入输入”上，可以近似看作首字延迟。"
          "\n缓存是“尽力而为”：前一两次没命中很正常，隔几秒再发更容易命中。")
    save(cfg, "cache", log, rows)


def exp_reasoning(cfg):
    if cfg["provider"] != "deepseek" and not cfg["mock"]:
        sys.exit("千问开启思考时要用流式调用，本脚本只对 DeepSeek 做推理对照。请加 --provider deepseek。")
    case = load_case()
    messages = base_messages(case, case["问题"])
    rows, log, answers = [], [], []
    for on in (False, True):
        for i in range(1, cfg["runs"] + 1):
            label = f"{'开启' if on else '关闭'}推理 #{i}"
            body = build_body(cfg["model"], cfg["provider"], messages, on, REASONING_MAX_TOKENS)
            data, elapsed = call_model(cfg, body)
            msg = data["choices"][0]["message"]
            u = read_usage(cfg["provider"], data.get("usage"))
            rows.append(summary_row(label, u, elapsed, cfg))
            log.append({"label": label, "response": data, "elapsed_seconds": elapsed})
            answers.append((label, msg.get("content", ""), msg.get("reasoning_content")))
            print(f"{label}：输出 {u['completion']}（推理 {u['reasoning'] or 0}），耗时 {elapsed:.2f} 秒")
    print_table(rows)
    save(cfg, "reasoning", log, rows)
    write_scoring_sheet(cfg, case, answers)


def write_scoring_sheet(cfg, case, answers):
    """把每次回答和评分清单写进一个文件，方便逐条打分。"""
    stamp = dt.datetime.now().strftime("%Y%m%d-%H%M%S")
    path = os.path.join(RESULTS, f"day22-推理对照评分-{stamp}{'-mock' if cfg['mock'] else ''}.md")
    checks = case["评分清单"]
    with open(path, "w", encoding="utf-8") as f:
        f.write("# Day 22 推理对照：逐条评分\n\n每项符合记 1，不符合记 0，并写一句理由。\n\n")
        f.write("| 回答 | " + " | ".join(f"{i}" for i in range(1, len(checks) + 1)) + " | 合计 |\n")
        f.write("|" + " --- |" * (len(checks) + 2) + "\n")
        for label, _, _ in answers:
            f.write(f"| {label} |" + "  |" * len(checks) + "  |\n")
        f.write("\n评分项：\n\n" + "\n".join(f"{i}. {c}" for i, c in enumerate(checks, 1)) + "\n")
        for label, content, reasoning in answers:
            f.write(f"\n---\n\n## {label}\n\n{content}\n")
            if reasoning:
                f.write(f"\n<details><summary>思考过程（只用来理解模型，不作为结论依据）</summary>\n\n{reasoning}\n\n</details>\n")
    print(f"逐条评分表：{os.path.relpath(path, HERE)}")

# ---------- 网页模式：在课件里直接运行 ----------
# 浏览器不允许网页直接调用 DeepSeek／百炼（对方不返回跨域许可），所以由这个只在本机运行的
# 小助手转发：页面 → 127.0.0.1 → 服务商。Key 只在这台电脑上经过，不保存、不打印。

PAGE_DIR = os.path.realpath(os.path.dirname(HERE))   # 课件所在的文件夹
LAB_SLOT = b"/*__LAB__*/null"                        # 页面里留给小助手填配置的位置
WEB_FIELDS = ("model", "messages", "max_tokens", "thinking", "enable_thinking")
SERVE_TYPES = {".html": "text/html; charset=utf-8", ".md": "text/plain; charset=utf-8",
               ".json": "application/json; charset=utf-8", ".css": "text/css; charset=utf-8",
               ".png": "image/png", ".jpg": "image/jpeg", ".svg": "image/svg+xml"}
PAGE_CSP = ("default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; img-src 'self' data:; "
            "connect-src 'self'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'")
NOT_FOUND = "这个本地小助手只提供这一课所在文件夹里的课件和资料。课程首页请直接在文件夹里打开 index.html。"


def web_body(raw):
    """只转发课件需要的字段并检查格式；返回（服务商, 请求体, 这次运行的名字, 错误说明）。"""
    try:
        data = json.loads(raw.decode("utf-8"))
        provider = data["provider"]
        label = re.sub(r"[^0-9A-Za-z\u4e00-\u9fff+＋-]", "", str(data.get("label") or ""))[:24]
        body = {k: v for k, v in data["body"].items() if k in WEB_FIELDS}
        msgs = body["messages"]
        ok = (provider in PROVIDERS
              and isinstance(body.get("model"), str) and 0 < len(body["model"]) <= 100
              and isinstance(msgs, list) and 0 < len(msgs) <= 20
              and all(m.get("role") in ("system", "user", "assistant") and isinstance(m.get("content"), str)
                      for m in msgs)
              and sum(len(m["content"]) for m in msgs) <= 100_000
              and type(body.get("max_tokens")) is int and 1 <= body["max_tokens"] <= 32_000
              and body.get("thinking", {"type": "enabled"}) in ({"type": "enabled"}, {"type": "disabled"})
              and isinstance(body.get("enable_thinking", True), bool))
    except (ValueError, KeyError, TypeError, AttributeError):
        ok = False
    if not ok:
        return None, None, None, "请求内容不符合课件的格式。"
    body["messages"] = [{"role": m["role"], "content": m["content"]} for m in msgs]
    body.update(stream=True, stream_options={"include_usage": True})
    return provider, body, label, None


def thinking_on(body):
    return (body.get("thinking") or {}).get("type") == "enabled" or body.get("enable_thinking") is True


def sse(obj):
    return ("data: " + json.dumps(obj, ensure_ascii=False) + "\n\n").encode("utf-8")


def mock_stream(provider, body):
    """模拟模式：把 mock_call 的结果切成小块，像真实服务一样一段段发出来。"""
    data, _ = mock_call({"provider": provider}, body)
    msg = data["choices"][0]["message"]
    head = {"id": data["id"], "object": "chat.completion.chunk", "model": body["model"]}

    def piece(delta, finish=None):
        return sse({**head, "choices": [{"index": 0, "delta": delta, "finish_reason": finish}]})

    yield piece({"role": "assistant", "content": ""})
    for field, text, pause in (("reasoning_content", msg.get("reasoning_content") or "", 0.12),
                               ("content", msg["content"], 0.05)):
        for i in range(0, len(text), 12):
            time.sleep(pause)
            yield piece({field: text[i:i + 12]})
    yield piece({}, "stop")
    yield sse({**head, "choices": [], "usage": data["usage"]})
    yield b"data: [DONE]\n\n"


class StreamTally:
    """边转发边记下回答、思考过程、用量和时间点，用来保存结果。"""

    def __init__(self):
        self.start = time.perf_counter()
        self.first = self.answer_at = self.finish = self.usage = None
        self.content, self.reasoning = [], []
        self.done = False  # 收到 [DONE] 才算完整结束

    def feed(self, line):
        text = line.decode("utf-8", "replace").strip()
        if text.startswith("data:") and text[5:].strip() == "[DONE]":
            self.done = True
        if not text.startswith("data:") or self.done:
            return
        try:
            obj = json.loads(text[5:])
        except ValueError:
            return
        if not isinstance(obj, dict):
            return
        self.usage = obj.get("usage") or self.usage
        now = time.perf_counter() - self.start
        for ch in obj.get("choices") or []:
            d = ch.get("delta") or {}
            if d.get("reasoning_content"):
                self.reasoning.append(d["reasoning_content"])
                self.first = self.first or now
            if d.get("content"):
                self.content.append(d["content"])
                self.first = self.first or now
                self.answer_at = self.answer_at or now
            self.finish = ch.get("finish_reason") or self.finish


def save_web(lab, provider, body, label, tally, status):
    os.makedirs(RESULTS, exist_ok=True)
    stamp = dt.datetime.now().strftime("%Y%m%d-%H%M%S")
    name = f"day{lab['day']:02d}-web-{stamp}-{next(lab['count']):02d}-{label or ('on' if thinking_on(body) else 'off')}"
    path = os.path.join(RESULTS, name + ("-mock" if lab["mock"] else "") + ".json")
    seconds = lambda x: None if x is None else round(x, 2)
    payload = {
        "label": label or None, "provider": provider, "url": "（模拟模式）" if lab["mock"] else lab["urls"][provider], "status": status,
        "request": body,  # 请求体里没有 key：key 只放在请求头里，不保存
        "response": {"content": "".join(tally.content), "reasoning_content": "".join(tally.reasoning),
                     "finish_reason": tally.finish, "usage": tally.usage},
        "seconds": {"total": seconds(time.perf_counter() - tally.start), "first_token": seconds(tally.first),
                    "answer_start": seconds(tally.answer_at)},
    }
    with open(path, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)
    return path


def make_handler(lab):
    class Handler(http.server.BaseHTTPRequestHandler):
        server_version, sys_version = "lab22-web", ""

        def log_message(self, *args):  # 不打印默认访问日志（里面本来也没有 key）
            pass

        def allowed(self, post=False):
            """只接受本机这个地址打开的课件发来的请求，挡住其他网站借道调用。"""
            if self.headers.get("Host") not in lab["hosts"]:
                return False
            site = self.headers.get("Sec-Fetch-Site")
            if post:
                origin = self.headers.get("Origin")
                token = self.headers.get("X-Lab-Token", "").encode("utf-8")
                return (site in (None, "same-origin") and origin in (None, *lab["origins"])
                        and secrets.compare_digest(token, lab["token"].encode("utf-8")))
            navigate = self.headers.get("Sec-Fetch-Mode") == "navigate" and self.headers.get("Sec-Fetch-Dest") == "document"
            return navigate or site in (None, "same-origin", "none")

        def reply(self, code, data, ctype, extra=None):
            self.send_response(code)
            headers = {"Content-Type": ctype, "Content-Length": str(len(data)), "Cache-Control": "no-store",
                       "X-Content-Type-Options": "nosniff", "Referrer-Policy": "no-referrer", **(extra or {})}
            for k, v in headers.items():
                self.send_header(k, v)
            self.end_headers()
            self.wfile.write(data)

        def reply_json(self, code, obj):
            self.reply(code, json.dumps(obj, ensure_ascii=False).encode("utf-8"), "application/json; charset=utf-8")

        def do_GET(self):
            if not self.allowed():
                return self.reply(403, "只接受在本机打开的课件页面。".encode("utf-8"), "text/plain; charset=utf-8")
            path = urllib.parse.unquote(urllib.parse.urlsplit(self.path).path)
            if path == "/favicon.ico":  # 浏览器会自动要图标，这里没有
                return self.reply(204, b"", "image/x-icon")
            rel = lab["page_file"] if path == "/" else path.lstrip("/")
            root = lab["root"]
            full = os.path.realpath(os.path.join(root, rel))
            ext = os.path.splitext(full)[1].lower()
            if (any(part.startswith(".") for part in rel.split("/")) or ext not in SERVE_TYPES
                    or not full.startswith(root + os.sep) or not os.path.isfile(full)):
                return self.reply(404, NOT_FOUND.encode("utf-8"), "text/plain; charset=utf-8")
            with open(full, "rb") as f:
                data = f.read()
            extra = {}
            if ext == ".html":
                extra["Content-Security-Policy"] = PAGE_CSP
                cfg = json.dumps(lab["page"], ensure_ascii=False).replace("</", "<\\/").encode("utf-8")
                data = data.replace(LAB_SLOT, cfg, 1)
            self.reply(200, data, SERVE_TYPES[ext], extra)

        def do_POST(self):
            if urllib.parse.urlsplit(self.path).path != "/api/chat":
                return self.reply_json(404, {"source": "helper", "error": "没有这个接口。"})
            if not self.allowed(post=True):
                return self.reply_json(403, {"source": "helper",
                                             "error": "小助手重启过，或这一页不是从小助手打开的：请刷新页面。"})
            length = int(self.headers.get("Content-Length") or 0)
            if not 0 < length <= 400_000:
                return self.reply_json(413, {"source": "helper", "error": "请求为空或太大。"})
            provider, body, label, err = web_body(self.rfile.read(length))
            if err:
                return self.reply_json(400, {"source": "helper", "error": err})
            key = (self.headers.get("X-Api-Key") or "").strip() or lab["env_keys"][provider]
            if not lab["mock"] and not key:
                return self.reply_json(400, {"source": "helper", "error": (
                    f"还没有 API Key：在页面里粘贴你自己的 key，或在终端设置 {PROVIDERS[provider]['key_env']} 后重新启动小助手。")})
            if key and not (key.isascii() and key.isprintable() and " " not in key and len(key) <= 300):
                return self.reply_json(400, {"source": "helper", "error": "API Key 里有多余的字符：重新复制一次，不要带空格或换行。"})
            self.relay(provider, body, label, key)

        def relay(self, provider, body, label, key):
            tally = StreamTally()
            name = label or f"{'开启' if thinking_on(body) else '关闭'}推理"
            what = f"[{dt.datetime.now():%H:%M:%S}] {name} · {provider} · {body['model']}："
            if lab["mock"]:
                source = mock_stream(provider, body)
            else:
                req = urllib.request.Request(
                    lab["urls"][provider], data=json.dumps(body, ensure_ascii=False).encode("utf-8"), method="POST",
                    headers={"Content-Type": "application/json", "Accept": "text/event-stream",
                             "Authorization": f"Bearer {key}"})
                try:
                    source = urllib.request.urlopen(req, timeout=120)
                except urllib.error.HTTPError as e:
                    print(f"{what}失败（HTTP {e.code}）{HTTP_HINTS.get(e.code, '')}")
                    return self.reply_json(502, {"source": "provider", "status": e.code,
                                                 "error": HTTP_HINTS.get(e.code, "服务暂时不可用，请稍后重试。"),
                                                 "detail": e.read().decode("utf-8", "replace")[:400]})
                except (urllib.error.URLError, OSError) as e:
                    print(f"{what}连不上模型服务：{net_reason(e)}")
                    return self.reply_json(502, {"source": "network",
                                                 "error": f"小助手连不上模型服务：{net_reason(e)}。检查网络和代理。"})
            self.send_response(200)
            for k, v in {"Content-Type": "text/event-stream; charset=utf-8", "Cache-Control": "no-store",
                         "X-Content-Type-Options": "nosniff"}.items():
                self.send_header(k, v)
            self.end_headers()
            status, broken = "完成", None
            try:
                for line in source:
                    try:
                        self.wfile.write(line)
                        self.wfile.flush()
                    except OSError:  # 页面点了“停止”或被关掉：不再读，服务商那边也随之停止
                        status = "页面中途停止"
                        break
                    tally.feed(line)
                else:
                    if not tally.done:
                        broken = "没有收到结束标记，回答可能不完整"
            except (OSError, http.client.HTTPException) as e:
                broken = str(e) or type(e).__name__
            finally:
                source.close()
            if broken:
                status = "和模型服务的连接中途断开"
                try:
                    self.wfile.write(sse({"error": {"message": f"{status}：{broken}。"}}))
                except OSError:
                    pass
            path = save_web(lab, provider, body, label, tally, status)
            print(f"{what}{status}，{time.perf_counter() - tally.start:.1f} 秒（已保存 {os.path.relpath(path, HERE)}）")

    return Handler


def page_dirs():
    """先找本文件夹（第四周），再找课程仓库 attachments 下的其他课件文件夹（比如第三周）。
    lab 被单独挪到别处时，只找本文件夹，不去翻无关的目录。"""
    parent = os.path.dirname(PAGE_DIR)
    if os.path.basename(parent) != "attachments":
        return [PAGE_DIR]
    others = sorted(os.path.join(parent, d) for d in os.listdir(parent)
                    if not d.startswith(".") and os.path.isdir(os.path.join(parent, d)))
    return [PAGE_DIR] + [d for d in map(os.path.realpath, others) if d != PAGE_DIR and d.startswith(parent + os.sep)]


def find_page(day):
    for d in page_dirs():
        pages = sorted(f for f in os.listdir(d) if f.startswith(f"Day{day:02d}-") and f.endswith(".html"))
        if pages:
            return d, pages[0]
    return None, None


def available_days():
    days = set()
    for d in page_dirs():
        for f in os.listdir(d):
            if f.startswith("Day") and f.endswith(".html") and f[3:5].isdigit():
                with open(os.path.join(d, f), "rb") as fh:
                    if LAB_SLOT in fh.read():
                        days.add(f[3:5].lstrip("0"))
    return sorted(days, key=int)


def run_web(a):
    """启动本地小助手，并用浏览器打开 Day 22 课件。"""
    import webbrowser
    env_keys = {name: os.environ.get(p["key_env"], "").strip() for name, p in PROVIDERS.items()}
    provider = a.provider or ("qwen" if env_keys["qwen"] and not env_keys["deepseek"] else "deepseek")
    models = {name: os.environ.get(p["model_env"], "").strip() or p["default_model"] for name, p in PROVIDERS.items()}
    urls = {name: p["url"] for name, p in PROVIDERS.items()}
    if a.model:
        models[provider] = a.model
    if a.url:
        urls[provider] = a.url
    root, page = find_page(a.day)
    if not page:
        sys.exit(f"没找到 Day {a.day} 的课件。能在页面里真实运行的有：Day {'、'.join(available_days())}。"
                 "请保持课程仓库的文件夹结构不变（lab 在 attachments/12. agent-practice/ 里）。")
    with open(os.path.join(root, page), "rb") as f:
        if LAB_SLOT not in f.read():
            sys.exit(f"Day {a.day} 的课件不需要小助手：直接用浏览器打开 {os.path.join(root, page)} 就行。"
                     f"需要小助手的有：Day {'、'.join(available_days())}。")
    lab = {"token": secrets.token_urlsafe(24), "mock": a.mock, "env_keys": env_keys, "urls": urls,
           "count": itertools.count(1), "page_file": page, "root": root, "day": a.day}
    server = None
    for port in ([a.port] if a.port else range(8022, 8032)):
        try:
            server = http.server.ThreadingHTTPServer(("127.0.0.1", port), make_handler(lab))
            break
        except OSError:
            continue
    if server is None:
        sys.exit("端口被占用：加 --port 换一个端口，例如 --port 8123。")
    server.daemon_threads = True
    port = server.server_address[1]
    lab["hosts"] = {f"127.0.0.1:{port}", f"localhost:{port}"}
    lab["origins"] = {f"http://{h}" for h in lab["hosts"]}
    lab["page"] = {"token": lab["token"], "mock": a.mock, "provider": provider, "models": models,
                   "envKeys": {k: bool(v) for k, v in env_keys.items()},
                   "keyEnv": {k: p["key_env"] for k, p in PROVIDERS.items()}}
    url = f"http://127.0.0.1:{port}/"
    print(f"Day {a.day} 本地小助手已启动：{url}")
    print("浏览器会自动打开这个地址；没有打开的话，把地址复制到浏览器。")
    if a.mock:
        print("【模拟模式】不联网、不花钱，回答和数字都是预先写好的，只用来熟悉流程。")
    else:
        found = [PROVIDERS[k]["key_env"] for k, v in env_keys.items() if v]
        print(f"API Key：已从终端读取 {'、'.join(found)}（页面看不到它）。" if found else
              "API Key：终端里没有设置。请在页面第 4 步粘贴你自己的 key，它只在这台电脑上用，不保存。")
    print("用完回到这个窗口，按 Ctrl+C 关闭。\n")
    if not a.no_open:
        webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n小助手已关闭。")
    finally:
        server.server_close()


def main():
    ap = argparse.ArgumentParser(description="Day 22 课堂实验")
    ap.add_argument("experiment", choices=["anatomy", "followup", "cache", "reasoning", "web"])
    ap.add_argument("--provider", choices=list(PROVIDERS), help="默认 deepseek")
    ap.add_argument("--model")
    ap.add_argument("--mock", action="store_true")
    ap.add_argument("--runs", type=int, default=3)
    ap.add_argument("--pause", type=float, default=5)
    ap.add_argument("--url", help="改用别的服务地址（一般不需要）")
    ap.add_argument("--port", type=int, help="网页模式的端口（默认 8022，被占用时自动往后找）")
    ap.add_argument("--no-open", action="store_true", help="网页模式不自动打开浏览器")
    ap.add_argument("--day", type=int, default=22, help="网页模式打开第几天的课件，例如 --day 24（默认 22）")
    a = ap.parse_args()
    if a.experiment == "web":
        return run_web(a)
    a.provider = a.provider or "deepseek"
    p = PROVIDERS[a.provider]
    key = os.environ.get(p["key_env"], "").strip()
    if not a.mock and not key:
        sys.exit(f"没找到 API Key。请先运行：export {p['key_env']}=\"你的 key\"\n"
                 "或者加 --mock 先用模拟数据走一遍流程。")
    cfg = {
        "provider": a.provider, "mock": a.mock, "key": key, "runs": a.runs, "pause": a.pause,
        "url": a.url or p["url"],
        "model": a.model or os.environ.get(p["model_env"], "").strip() or p["default_model"],
        "prices": load_prices(a.provider),
    }
    if a.mock:
        print("【模拟模式】不联网、不花钱，所有数字都是编的，只用来熟悉流程。\n")
    {"anatomy": exp_anatomy, "followup": exp_followup,
     "cache": exp_cache, "reasoning": exp_reasoning}[a.experiment](cfg)


if __name__ == "__main__":
    main()
