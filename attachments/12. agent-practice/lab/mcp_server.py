#!/usr/bin/env python3
"""Day 26：把 Day 23 的 3 个只读工具包装成本地 MCP server（stdio）。

平时不用自己运行，由支持 MCP 的客户端启动它。客户端配置示例（路径换成你电脑上的完整路径）：
  {"mcpServers": {"tracking": {"command": "python3", "args": ["/完整路径/lab/mcp_server.py"]}}}

自测（不需要客户端）：
  python3 mcp_server.py --selftest    模拟客户端走一遍：握手、要工具清单、调用一次工具，打印每一条真实消息

规则：每行一条 JSON-RPC 2.0 消息；标准输出只写协议消息，日志一律写到标准错误。
只用 Python 自带的库；工具函数和工具说明直接复用 lab23.py。
"""

import json
import sys

import lab23  # Day 23 写好的工具函数（read_records、compare_prices、read_own_product）和工具说明

SERVER = {"name": "tracking", "version": "0.1.0"}
VERSIONS = ["2025-11-25", "2025-06-18", "2025-03-26", "2024-11-05"]  # 支持的协议版本，新的在前
INSTRUCTIONS = "竞品跟踪表的只读工具：读跟踪记录、比较同一 ASIN 两天的标价、读自家商品。数据为教学模拟。"


def log(text):
    print(text, file=sys.stderr, flush=True)


def tools():
    """把 Day 23 的工具说明换成 MCP 的格式：name、description、inputSchema。"""
    out = []
    for spec in lab23.tool_specs(vague=False):
        f = spec["function"]
        out.append({"name": f["name"], "description": f["description"], "inputSchema": f["parameters"],
                    "annotations": {"readOnlyHint": True}})
    return out


def call_tool(name, args):
    func = lab23.FUNCS.get(name)
    if not func:
        return {"content": [{"type": "text", "text": f"没有这个工具：{name}"}], "isError": True}
    allowed = func.__code__.co_varnames[:func.__code__.co_argcount]
    try:
        result = func(**{k: v for k, v in (args if isinstance(args, dict) else {}).items() if k in allowed})
    except Exception as e:  # 工具出错时把原因交回模型，不让 server 崩掉
        return {"content": [{"type": "text", "text": f"工具执行出错：{e}"}], "isError": True}
    failed = isinstance(result, dict) and "错误" in result
    return {"content": [{"type": "text", "text": json.dumps(result, ensure_ascii=False)}], "isError": failed}


def handle(msg):
    """处理一条消息；通知（没有 id）不回复，返回 None。"""
    if not isinstance(msg, dict) or msg.get("jsonrpc") != "2.0":
        return {"jsonrpc": "2.0", "id": None, "error": {"code": -32600, "message": "Invalid Request"}}
    method, mid = msg.get("method"), msg.get("id")
    if mid is None:
        return None
    params = msg.get("params") or {}
    if method == "initialize":
        asked = params.get("protocolVersion")
        result = {"protocolVersion": asked if asked in VERSIONS else VERSIONS[0],
                  "capabilities": {"tools": {}}, "serverInfo": SERVER, "instructions": INSTRUCTIONS}
    elif method == "ping":
        result = {}
    elif method == "tools/list":
        result = {"tools": tools()}
    elif method == "tools/call":
        result = call_tool(params.get("name"), params.get("arguments") or {})
    else:  # 比如新版客户端先发的 server/discover：回答“没有这个方法”，客户端会退回 initialize 握手
        return {"jsonrpc": "2.0", "id": mid, "error": {"code": -32601, "message": f"Method not found: {method}"}}
    return {"jsonrpc": "2.0", "id": mid, "result": result}


def send(obj):
    sys.stdout.write(json.dumps(obj, ensure_ascii=False) + "\n")
    sys.stdout.flush()


def serve():
    log("tracking MCP server 已启动，等待客户端的消息……")
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            msg = json.loads(line)
        except json.JSONDecodeError:
            send({"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": "Parse error"}})
            continue
        reply = handle(msg)
        if reply is not None:
            send(reply)
    log("客户端断开，server 退出。")


def selftest():
    """不用客户端，按真实顺序发几条消息，看 server 怎样回答。"""
    script = [
        {"jsonrpc": "2.0", "id": 0, "method": "server/discover"},
        {"jsonrpc": "2.0", "id": 1, "method": "initialize",
         "params": {"protocolVersion": "2025-11-25", "capabilities": {}, "clientInfo": {"name": "selftest", "version": "1.0"}}},
        {"jsonrpc": "2.0", "method": "notifications/initialized"},
        {"jsonrpc": "2.0", "id": 2, "method": "tools/list"},
        {"jsonrpc": "2.0", "id": 3, "method": "tools/call",
         "params": {"name": "compare_prices", "arguments": {"asin": "B0COMPA001", "date_a": "2026-09-10", "date_b": "2026-09-11"}}},
        {"jsonrpc": "2.0", "id": 4, "method": "tools/call",
         "params": {"name": "compare_prices", "arguments": {"asin": "B0COMPA001", "date_a": "2026-09-10"}}},
    ]
    for msg in script:
        print("→ 客户端：" + json.dumps(msg, ensure_ascii=False))
        reply = handle(msg)
        print("← server：" + (json.dumps(reply, ensure_ascii=False) if reply else "（通知，不用回复）") + "\n")
    print("最后一条故意少填 date_b：server 返回 isError=true 和“怎么改”，模型可以据此重新调用。")


if __name__ == "__main__":
    for stream in (sys.stdin, sys.stdout, sys.stderr):  # 协议要求 UTF-8；Windows 默认编码不是 UTF-8
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")
    selftest() if "--selftest" in sys.argv[1:] else serve()
