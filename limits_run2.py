#!/usr/bin/env python3
"""Ladders: make each skill harder until it fails. Ground truth is computed by code. Writes limits.json."""
import json, random, re, time, urllib.request
out = []
def ask(p, effort="low", max_tokens=16000):
    body = {"model": "qwen4-35b", "messages": [{"role": "user", "content": p}], "max_tokens": max_tokens, "temperature": 0.1,
            "chat_template_kwargs": {"enable_thinking": True, "reasoning_effort": effort}}
    r = json.load(urllib.request.urlopen(urllib.request.Request("http://127.0.0.1:8096/v1/chat/completions", json.dumps(body).encode(), {"Content-Type": "application/json"}), timeout=700))
    return r["choices"][0]["message"].get("content") or "", r.get("usage", {})

def cups(n):
    rnd = random.Random(n); cups = list("ABCDEFG"); steps = []
    for _ in range(n):
        i, j = rnd.sample(range(7), 2); cups[i], cups[j] = cups[j], cups[i]; steps.append(f"swap positions {i+1} and {j+1}")
    want = "".join(cups)
    return ("Seven cups in positions 1-7 hold letters A B C D E F G. Apply in order:\n" + "\n".join(steps) +
            "\nEnd your answer with: FINAL=<the 7 letters in position order>"), lambda a: (re.findall(r"FINAL\s*=\s*\**([A-G]{7})", a.replace(" ", "")) or [""])[-1] == want

def mult(d):
    rnd = random.Random(100 + d); a, b = rnd.randrange(10**(d-1), 10**d), rnd.randrange(10**(d-1), 10**d)
    return f"Compute {a} * {b} exactly, without tools. End with: FINAL=<number>", lambda s: (re.findall(r"FINAL\s*=\s*\**([\d,]+)", s) or [""])[-1].replace(",", "") == str(a * b)

def trace(n):   # fixed: constants + prime modulus, so values never collapse to 0
    rnd = random.Random(200 + n); v = {k: rnd.randint(1, 9) for k in "abcde"}; lines = [f"{k} = {x}" for k, x in v.items()]
    for _ in range(n):
        x, y, z = (rnd.choice("abcde") for _ in range(3)); op = rnd.choice("+-"); m, c = rnd.randint(2, 5), rnd.randint(1, 96)
        lines.append(f"{x} = ({m} * {y} {op} {z} + {c}) % 997"); v[x] = eval(f"({m} * {v[y]} {op} {v[z]} + {c}) % 997")
    assert len(set(v.values())) >= 4, "test collapsed"
    return ("Trace this Python by hand:\n" + "\n".join(lines) + "\nEnd with: FINAL=a,b,c,d,e (the five values)"), \
        lambda s: (re.findall(r"FINAL\s*=\s*\**([\d,]+)", s.replace(" ", "")) or [""])[-1].strip(",") == ",".join(str(v[k]) for k in "abcde")

def logdoc(k):  # k = target thousand tokens
    rnd = random.Random(300 + k); n = int(k * 1000 / 26.0)
    lines = [f"2026-11-{rnd.randint(1,28):02d} host{rnd.randint(100,899)} service check ok latency={rnd.randint(2,90)}ms queue={rnd.randint(0,9)}" for _ in range(n)]
    x, y = rnd.randint(1000, 4000), rnd.randint(1000, 4000)
    lines.insert(n // 20, f"NOTE: backup server heron-4 holds {x} GB.")
    lines.insert(n // 2, "NOTE: heron-4 patch window is 02:00.")
    lines.insert(n - 5, f"NOTE: backup server ibis-2 holds {y} GB.")
    return "\n".join(lines) + "\n\nHow many GB do the two backup servers hold in total, and what is heron-4's patch window?", \
        lambda a: str(x + y) in a.replace(",", "") and "02:00" in a

RUNS = [("trace", trace, [20, 60, 150], "low"), ("cups", cups, [10, 18], "low"), ("cups_highthink", cups, [25], "high")]
for name, make, levels, effort in RUNS:
    for lv in levels:
        p, check = make(lv); t = time.time()
        try:
            a, u = ask(p, effort); ok = check(a); n, pt = u.get("completion_tokens"), u.get("prompt_tokens"); note = a[-200:]
        except Exception as e:
            ok, n, pt, note = False, None, None, f"ERROR {e}"
        out.append({"ladder": name, "level": lv, "pass": ok, "secs": round(time.time() - t, 1), "out_tokens": n, "note": note})
        json.dump(out, open("limits2.json", "w"), indent=1)
        print(f"RESULT {name} {lv}: {'PASS' if ok else 'FAIL'} {time.time()-t:.0f}s out={n}", flush=True)
        if not ok: break
print("RESULT ALLDONE", flush=True)
