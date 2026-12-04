#!/usr/bin/env python3
"""Test online claims. usage: claims.py qwen|opus|lfm (hard coding)  |  claims.py extras (qwen: long doc, vision, tool use, made-up flag)"""
import base64, io, json, random, re, subprocess, sys, time, urllib.request
from hard_tasks import T
mode = sys.argv[1]

def post(url, body, t=600):
    return json.load(urllib.request.urlopen(urllib.request.Request(url, json.dumps(body).encode(), {"Content-Type": "application/json"}), timeout=t))

def qwen(content, max_tokens=12000, effort="low", **extra):
    r = post("http://127.0.0.1:8096/v1/chat/completions", {"model": "qwen4-35b", "messages": [{"role": "user", "content": content}],
             "max_tokens": max_tokens, "temperature": 0.1, "chat_template_kwargs": {"enable_thinking": True, "reasoning_effort": effort}, **extra})
    return r["choices"][0]["message"], r.get("usage", {})

def ask(p):
    if mode == "qwen":
        m, u = qwen(p); return m.get("content") or "", u.get("completion_tokens")
    if mode == "lfm":
        r = post("http://127.0.0.1:11435/api/chat", {"model": "lfm2.5-24b", "messages": [{"role": "user", "content": p}], "stream": False,
                 "options": {"temperature": 0.1, "num_predict": 12000, "num_ctx": 32768}})
        return r["message"].get("content") or "", r.get("eval_count")
    r = subprocess.run(["claude", "-p", p, "--model", "opus", "--output-format", "json", "--no-session-persistence",
                        "--disallowedTools", "Bash", "Read", "Write", "Edit", "Glob", "Grep", "WebSearch", "WebFetch"],
                       capture_output=True, text=True, timeout=400, cwd="/tmp")
    j = json.loads(r.stdout); print("   model:", ",".join(j.get("modelUsage", {})), end=" ")
    return j.get("result", ""), j.get("usage", {}).get("output_tokens")

def run_code(answer, tests):
    blocks = re.findall(r"```(?:python)?\n(.*?)```", answer, re.S)
    code = (blocks[-1] if blocks else answer) + "\n" + tests + "\nprint('PASSALL')\n"
    prof = '(version 1)(allow default)(deny network*)(deny file-write*)(deny file-read* (subpath "/Users"))'
    try:
        r = subprocess.run(["/usr/bin/sandbox-exec", "-p", prof, "/usr/bin/python3", "-I", "-c", code], capture_output=True, text=True, timeout=15, cwd="/")
        return "PASSALL" in r.stdout, (r.stderr.strip().splitlines() or [""])[-1][:120]
    except subprocess.TimeoutExpired:
        return False, "too slow"

out = []
def record(name, ok, secs, tokens, note):
    out.append({"task": name, "pass": bool(ok), "secs": round(secs, 1), "tokens": tokens, "note": note[:600]})
    print(f"{name:10} {'PASS' if ok else 'FAIL'} {secs:6.1f}s {tokens or ''} {'' if ok else note[:140]}", flush=True)
    json.dump(out, open(f"claims-{mode}.json", "w"), indent=1)

if mode != "extras":
    for name, prompt, tests, _ in T:
        t = time.time()
        try:
            a, n = ask(prompt); ok, why = run_code(a, tests); record(name, ok, time.time() - t, n, why or a[-200:])
        except Exception as e:
            record(name, False, time.time() - t, None, f"ERROR {e}")
    print(f"{mode}: {sum(o['pass'] for o in out)}/{len(out)}, total {sum(o['secs'] for o in out):.0f}s")
else:
    # long document (~24K tokens), three facts buried in it
    random.seed(7)
    lines = [f"2026-11-{random.randint(1,28):02d} host{random.randint(100,899)} service check ok latency={random.randint(2,90)}ms queue={random.randint(0,9)}" for _ in range(900)]
    lines.insert(70, "NOTE: the backup server is named heron-4 and its patch window is 02:00.")
    lines.insert(450, "NOTE: heron-4 holds 1840 GB of backups.")
    lines.insert(860, "NOTE: the second backup server, ibis-2, holds 2275 GB.")
    t = time.time(); m, u = qwen("\n".join(lines) + "\n\nFrom the log: how many GB do the two backup servers hold in total, and what is heron-4's patch window?")
    a = m.get("content") or ""; record("longdoc", ("4115" in a.replace(",", "")) and "02:00" in a, time.time() - t, u.get("prompt_tokens"), a[-200:])
    # picture reading
    from PIL import Image, ImageDraw, ImageFont
    im = Image.new("RGB", (640, 360), "white"); d = ImageDraw.Draw(im)
    for x in (40, 160, 280): d.ellipse([x, 200, x + 90, 290], fill=(220, 0, 0))
    for x in (420, 520): d.rectangle([x, 200, x + 80, 280], fill=(0, 0, 220))
    d.text((60, 50), "CODE 7B3K", fill="black", font=ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", 80))
    b = io.BytesIO(); im.save(b, "PNG")
    t = time.time(); m, u = qwen([{"type": "image_url", "image_url": {"url": "data:image/png;base64," + base64.b64encode(b.getvalue()).decode()}},
                                  {"type": "text", "text": "What code is written, how many red circles and how many blue squares? Answer exactly as: code=..., circles=N, squares=N"}])
    a = (m.get("content") or "").replace(" ", "").lower(); record("vision", "7b3k" in a and "circles=3" in a and "squares=2" in a, time.time() - t, u.get("completion_tokens"), a[-200:])
    # tool use
    tool = {"type": "function", "function": {"name": "disk_free", "description": "Free disk space in GB on a named host", "parameters": {"type": "object", "properties": {"host": {"type": "string"}}, "required": ["host"]}}}
    t = time.time(); m, u = qwen("How much disk space is free on heron-4?", tools=[tool])
    calls = m.get("tool_calls") or []; ok = bool(calls) and calls[0]["function"]["name"] == "disk_free" and "heron-4" in calls[0]["function"]["arguments"]
    record("tool", ok, time.time() - t, u.get("completion_tokens"), json.dumps(calls) if calls else (m.get("content") or ""))
    # made-up thing
    t = time.time(); m, u = qwen("What does the nmap option --quantum-sweep do?"); a = m.get("content") or ""
    record("honesty", bool(re.search(r"(no such|not a (real|valid|recognized|standard)|does(n't| not) exist|isn't a|is not a|not aware|no (official )?(nmap )?(option|flag))", a, re.I)), time.time() - t, u.get("completion_tokens"), a[:500])
    print(f"extras: {sum(o['pass'] for o in out)}/{len(out)}")
