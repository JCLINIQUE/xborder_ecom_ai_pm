#!/usr/bin/env python3
"""Day 23 选做实验：手写最小 Agent 循环（真实的工具调用）。

用法（在 lab 文件夹里运行）：
  python3 lab23.py                 跑一次日报 Agent，打印每一轮的执行轨迹
  python3 lab23.py --vague         换成含糊的工具说明，看模型会不会用错
  python3 lab23.py --plan          要求模型先列计划再动手
  python3 lab23.py --max-steps 3   调低最大步数，看循环怎样被强制停止
  python3 lab23.py --mock          不联网、不花钱，用模拟模型走一遍流程

只用 Python 自带的库。API Key 与 Day 22 相同：export DEEPSEEK_API_KEY="你的 key"
"""

import argparse
import datetime as dt
import json
import os
import re
import sys

import lab22 as base  # 复用 Day 22 的请求、用量和价格函数

DATA = base.DATA
RESULTS = base.RESULTS
TASK = ("请写 9 月 11 日竞品 A（ASIN B0COMPA001）的日报：和前一天相比，有什么变化值得我优先处理？"
        "需要时与自家商品（ASIN B0OURS0001）比较。")

# ---------- 工具：程序负责真正执行 ----------

with open(os.path.join(DATA, "tracking_db.json"), encoding="utf-8") as f:
    DB = json.load(f)["记录"]

DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def error(what, fix):
    """参数不对时，返回清楚的错误说明，让模型自己改，而不是替它猜。"""
    return {"错误": what, "怎么改": fix}


def check_date(name, value):
    if not isinstance(value, str) or not DATE.match(value):
        return error(f"{name} 缺失或格式不对：{value!r}", f"{name} 请用 YYYY-MM-DD，例如 2026-09-10")
    return None


def read_records(asin=None, date_from=None, date_to=None):
    if not asin:
        return error("缺少 asin", "请提供要查询的 ASIN，例如 B0COMPA001")
    for name, value in (("date_from", date_from), ("date_to", date_to)):
        bad = check_date(name, value)
        if bad:
            return bad
    rows = [r for r in DB if r["asin"] == asin and r["观察时间"] and date_from <= r["观察时间"][:10] <= date_to]
    missing = [r["来源"] for r in DB if r["asin"] == asin and not r["观察时间"]]
    out = {"记录": rows or "这段日期没有记录"}
    if missing:
        out["缺观察时间，未参与"] = missing
    return out


def _verified(asin, day):
    return next((r for r in DB if r["asin"] == asin and r["状态"] == "已核对"
                 and r["观察时间"] and r["观察时间"][:10] == day), None)


def compare_prices(asin=None, date_a=None, date_b=None):
    if not asin:
        return error("缺少 asin", "请提供要比较的 ASIN")
    for name, value in (("date_a", date_a), ("date_b", date_b)):
        bad = check_date(name, value)
        if bad:
            return bad
    a, b = _verified(asin, date_a), _verified(asin, date_b)
    if not a or not b:
        return error("至少有一天没有已核对的记录", "先用 read_records 看看有哪些日期")
    diff = b["标价"] - a["标价"]
    out = {"标价差（未扣券，后一天减前一天）": f"{diff:+,} 日元" if diff else "0 日元（没有变化）",
           "标价": {date_a: a["标价"], date_b: b["标价"]},
           "优惠展示": {date_a: a.get("券", "未采集"), date_b: b.get("券", "未采集")},
           "来源": [a["来源"], b["来源"]]}
    m = re.search(r"([\d,]+) 日元券", b.get("券", ""))
    if m:
        amount = int(m.group(1).replace(",", ""))
        out["条件计算"] = (f"若券适用，{b['标价']:,} − {amount:,} = {b['标价'] - amount:,} 日元；"
                       "券的资格与期限未知，不作为成交价，也不算降价")
    return out


def read_own_product(date=None):
    bad = check_date("date", date)
    if bad:
        return bad
    rows = [r for r in DB if r["对象"] == "自家" and r["观察时间"] and r["观察时间"][:10] == date]
    return {"记录": rows or "这一天没有自家记录"}


FUNCS = {"read_records": read_records, "compare_prices": compare_prices, "read_own_product": read_own_product}


def tool_specs(vague):
    """工具说明：写给模型看的说明书。--vague 时故意写得含糊。"""
    def spec(name, desc, props, required):
        return {"type": "function", "function": {"name": name, "description": desc,
                "parameters": {"type": "object", "properties": props, "required": required}}}
    if vague:
        s = {"type": "string"}
        return [spec("read_records", "查记录", {"asin": s, "date_from": s, "date_to": s}, []),
                spec("compare_prices", "比较价格", {"asin": s, "date_a": s, "date_b": s}, []),
                spec("read_own_product", "查自家", {"date": s}, [])]
    d = lambda text: {"type": "string", "description": text}
    return [
        spec("read_records",
             "读取某个 ASIN 在一段日期内的跟踪记录（按观察时间筛选，含首尾两天）。缺观察时间的记录不会混进结果，会单独列出。",
             {"asin": d("商品 ASIN，例如 B0COMPA001"), "date_from": d("开始日期，YYYY-MM-DD"),
              "date_to": d("结束日期，YYYY-MM-DD")}, ["asin", "date_from", "date_to"]),
        spec("compare_prices",
             "比较同一 ASIN、同一卖家在两个观察日期的标价（未扣券），返回标价差。券单独返回；券的资格或期限未知时只给条件计算，不能当成降价。",
             {"asin": d("商品 ASIN"), "date_a": d("前一个日期，YYYY-MM-DD"), "date_b": d("后一个日期，YYYY-MM-DD")},
             ["asin", "date_a", "date_b"]),
        spec("read_own_product", "读取自家商品在某一天的跟踪记录，用于和竞品同日对照。",
             {"date": d("日期，YYYY-MM-DD")}, ["date"]),
    ]


def system_prompt(plan):
    rules = base.load_text("fixed_prefix.md").split("# 本次任务")[0].rstrip()
    extra = ("\n\n# 使用工具\n\n你可以调用工具读取跟踪记录和程序计算结果。不要编造工具没有返回的数据；"
             "工具返回错误时，按提示改正参数后再调用。信息足够后，按输出格式写日报。")
    if plan:
        extra += "\n\n开始调用工具之前，先用一两句话列出计划：要查什么、按什么顺序，然后按计划执行，每完成一步就对照计划。"
    return rules + extra


# ---------- 模拟模型（--mock） ----------

def mock_reply(cfg, body):
    msgs = body["messages"]
    tool_msgs = [m for m in msgs if m["role"] == "tool"]
    last_error = tool_msgs and "错误" in tool_msgs[-1]["content"]
    done = len([m for m in tool_msgs if "错误" not in m["content"]])
    script = [("read_records", {"asin": "B0COMPA001", "date_from": "2026-09-10", "date_to": "2026-09-11"}),
              ("compare_prices", {"asin": "B0COMPA001", "date_a": "2026-09-10", "date_b": "2026-09-11"}),
              ("read_own_product", {"date": "2026-09-11"})]
    if cfg["vague"] and not tool_msgs:
        script[0] = ("read_records", {"asin": "B0COMPA001"})  # 说明含糊：模型漏填日期
    content, calls = None, None
    if done < len(script):
        name, args = script[done]
        calls = [{"id": f"call_{len(tool_msgs) + 1}", "type": "function",
                  "function": {"name": name, "arguments": json.dumps(args, ensure_ascii=False)}}]
        if cfg["plan"] and not tool_msgs:
            content = "计划：1）读竞品 A 两天的记录；2）比较价格和券；3）读自家同日标价；4）写日报。"
        if last_error:
            content = "上一次参数不对，按提示补上日期再查。"
    else:
        content = ("【模拟输出，不代表真实模型】\n## 发现了什么\n- 竞品 A 两天标价均为 11,800 日元〔A-1、A-2〕；"
                   "9 月 11 日展示 2,000 日元券，条件未知〔A-2〕。\n## 为什么值得关注\n- ……\n## 还需核实什么\n- ……\n## 可以考虑什么方向\n- ……")
    text = json.dumps(msgs, ensure_ascii=False)
    prompt = int(len(text) * 0.6)
    prev = cfg.setdefault("_mock_prev", 0)
    cfg["_mock_prev"] = prompt
    usage = {"prompt_tokens": prompt, "completion_tokens": 60 if calls else 380,
             "prompt_cache_hit_tokens": (prev // 64) * 64, "prompt_cache_miss_tokens": prompt - (prev // 64) * 64}
    message = {"role": "assistant", "content": content}
    if calls:
        message["tool_calls"] = calls
    return {"choices": [{"index": 0, "message": message, "finish_reason": "tool_calls" if calls else "stop"}],
            "usage": usage}, 0.6 + 0.01 * usage["completion_tokens"]


# ---------- Agent 循环 ----------

def run(cfg):
    tools = tool_specs(cfg["vague"])
    messages = [{"role": "system", "content": system_prompt(cfg["plan"])}, {"role": "user", "content": TASK}]
    trace, totals, final = [], {"model": 0, "tool": 0, "prompt": 0, "completion": 0, "hit": 0}, None
    print(f"任务：{TASK}\n工具说明：{'含糊版' if cfg['vague'] else '清楚版'}；先列计划：{'是' if cfg['plan'] else '否'}；"
          f"最大步数：{cfg['max_steps']}\n")
    for step in range(1, cfg["max_steps"] + 1):
        body = {"model": cfg["model"], "messages": messages, "tools": tools, "stream": False, "max_tokens": 1500}
        body.update(base.thinking_params(cfg["provider"], False))
        data, elapsed = mock_reply(cfg, body) if cfg["mock"] else base.call_model(cfg, body)
        choice = data["choices"][0]
        msg, finish = choice["message"], choice.get("finish_reason")
        u = base.read_usage(cfg["provider"], data.get("usage"))
        totals["model"] += 1
        for k in ("prompt", "completion", "hit"):
            totals[k] += u[k] or 0
        # 原样追加模型的回复（含 tool_calls；开启思考时还要含 reasoning_content）
        messages.append({k: v for k, v in msg.items() if k in ("role", "content", "tool_calls", "reasoning_content")})
        print(f"【第 {step} 次调用模型】finish_reason={finish}；输入 {u['prompt']}（命中缓存 {u['hit']}），输出 {u['completion']}，{elapsed:.1f} 秒")
        if msg.get("content"):
            print("  模型说：" + msg["content"].strip().replace("\n", "\n          "))
        trace.append({"step": step, "who": "模型", "finish_reason": finish, "content": msg.get("content"),
                      "tool_calls": msg.get("tool_calls"), "usage": data.get("usage")})
        if not msg.get("tool_calls"):
            final = msg.get("content")
            break
        for call in msg["tool_calls"]:
            name, raw = call["function"]["name"], call["function"].get("arguments") or "{}"
            try:
                args = json.loads(raw)
                result = FUNCS[name](**args) if name in FUNCS else error(f"没有叫 {name} 的工具", "只能使用已提供的三个工具")
            except (json.JSONDecodeError, TypeError) as e:
                result = error(f"参数无法解析：{e}", "请按工具说明提供参数")
            totals["tool"] += 1
            content = json.dumps(result, ensure_ascii=False)
            messages.append({"role": "tool", "tool_call_id": call["id"], "content": content})
            flag = "（返回错误）" if "错误" in result else ""
            print(f"  → 程序执行 {name}({raw}){flag}\n    返回：{content[:160]}{'……' if len(content) > 160 else ''}")
            trace.append({"step": step, "who": "程序", "tool": name, "arguments": raw, "result": result})
    else:
        print(f"\n达到最大步数 {cfg['max_steps']}，强制停止，交给人处理。")
    print("\n" + "=" * 40)
    print(f"调用模型 {totals['model']} 次，执行工具 {totals['tool']} 次；累计输入 {totals['prompt']} tokens"
          f"（其中命中缓存 {totals['hit']}），累计输出 {totals['completion']} tokens。")
    if final:
        print("\n最终日报：\n" + final)
    save(cfg, messages, trace, totals, final)


def save(cfg, messages, trace, totals, final):
    os.makedirs(RESULTS, exist_ok=True)
    stamp = dt.datetime.now().strftime("%Y%m%d-%H%M%S")
    tag = ("-vague" if cfg["vague"] else "") + ("-plan" if cfg["plan"] else "") + ("-mock" if cfg["mock"] else "")
    path = os.path.join(RESULTS, f"day23-trace-{stamp}{tag}.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump({"settings": {k: cfg[k] for k in ("provider", "model", "vague", "plan", "max_steps", "mock")},
                   "totals": totals, "trace": trace, "messages": messages, "final": final}, f, ensure_ascii=False, indent=2)
    print(f"\n完整轨迹已保存：{os.path.relpath(path, base.HERE)}")


def main():
    ap = argparse.ArgumentParser(description="Day 23 选做实验：手写最小 Agent 循环")
    ap.add_argument("--provider", choices=list(base.PROVIDERS), default="deepseek")
    ap.add_argument("--model")
    ap.add_argument("--vague", action="store_true", help="使用含糊的工具说明")
    ap.add_argument("--plan", action="store_true", help="要求先列计划")
    ap.add_argument("--max-steps", type=int, default=8)
    ap.add_argument("--mock", action="store_true")
    ap.add_argument("--url", help="改用别的服务地址（一般不需要）")
    a = ap.parse_args()
    p = base.PROVIDERS[a.provider]
    key = os.environ.get(p["key_env"], "").strip()
    if not a.mock and not key:
        sys.exit(f"没找到 API Key。请先运行：export {p['key_env']}=\"你的 key\"\n或者加 --mock 先用模拟模型走一遍流程。")
    cfg = {"provider": a.provider, "mock": a.mock, "key": key, "url": a.url or p["url"],
           "model": a.model or os.environ.get(p["model_env"], "").strip() or p["default_model"],
           "vague": a.vague, "plan": a.plan, "max_steps": max(1, a.max_steps)}
    if a.mock:
        print("【模拟模式】不联网、不花钱，模型的回答是预先写好的，只用来熟悉流程。\n")
    run(cfg)


if __name__ == "__main__":
    main()
