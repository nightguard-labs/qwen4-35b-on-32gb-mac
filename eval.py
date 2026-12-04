#!/usr/bin/env python3
"""10 small tasks, scored by code (never by a model). usage: eval.py qwen|lfm  -> results-<name>.json
Model-written code runs caged: no network, no file writes, no reading /Users."""
import json, re, subprocess, sys, time, urllib.request
which = sys.argv[1]

def ask(p):
    if which == "qwen":
        url, body = "http://127.0.0.1:8096/v1/chat/completions", {"model": "qwen4-35b", "messages": [{"role": "user", "content": p}],
                "max_tokens": 900, "temperature": 0.1, "chat_template_kwargs": {"enable_thinking": False}}
    else:
        url, body = "http://127.0.0.1:11435/api/chat", {"model": "lfm2.5-24b", "messages": [{"role": "user", "content": p}],
                "stream": False, "think": False, "options": {"temperature": 0.1, "num_predict": 6000, "num_ctx": 16384}}
    t = time.time()
    r = json.load(urllib.request.urlopen(urllib.request.Request(url, json.dumps(body).encode(), {"Content-Type": "application/json"}), timeout=170))
    if which == "qwen":
        text, n = r["choices"][0]["message"].get("content") or "", r.get("usage", {}).get("completion_tokens", 0)
        tps = r.get("usage", {}).get("generation_tokens_per_second")
    else:
        text, n = r["message"].get("content") or "", r.get("eval_count", 0)
        tps = n / (r["eval_duration"] / 1e9) if r.get("eval_duration") else None
    return re.sub(r"(?s)^.*?</think>", "", text).strip(), time.time() - t, n, tps

def last_num(s):
    m = re.findall(r"-?\d[\d,]*", s); return int(m[-1].replace(",", "")) if m else None

def run_code(answer, tests):
    blocks = re.findall(r"```(?:python)?\n(.*?)```", answer, re.S)
    code = (blocks[-1] if blocks else answer) + "\n" + tests + "\nprint('PASSALL')\n"
    prof = '(version 1)(allow default)(deny network*)(deny file-write*)(deny file-read* (subpath "/Users"))'
    try:
        r = subprocess.run(["/usr/bin/sandbox-exec", "-p", prof, "/usr/bin/python3", "-I", "-c", code], capture_output=True, text=True, timeout=10, cwd="/")
        return "PASSALL" in r.stdout
    except subprocess.TimeoutExpired:
        return False

TASKS = [
 ("math", "Compute 17*23*19-456. Answer with the number only.", lambda a: last_num(a) == 6973),
 ("count", "How many times does the letter r appear in: strawberry raspberry cranberry ? End your answer with the number.", lambda a: last_num(a) == 9),
 ("logic", "A pen and a notebook cost $3.40 together. The notebook costs $3.00 more than the pen. How many CENTS is the pen? End with the number.", lambda a: last_num(a) == 20),
 ("days", "If today is Monday, what day of the week is it 100 days from now? Answer with the day only.", lambda a: "wednesday" in a.lower() and "tuesday" not in a.lower()),
 ("ldaps", "Which TCP port does LDAPS use by default? Number only.", lambda a: last_num(a) == 636),
 ("smish", "A text message pretends to be your bank and asks you to tap a link. What is the Security+ name for this attack? One word.", lambda a: "smishing" in a.lower()),
 ("format", "Name three primary colors of light. Reply with exactly three lowercase words separated by commas, nothing else.", lambda a: [w.strip() for w in a.split(",")] and sorted(w.strip() for w in a.split(",")) == ["blue", "green", "red"]),
 ("intervals", "Write a Python function merge_intervals(intervals) that takes a list of [start, end] pairs in any order and returns the merged list sorted by start. Touching intervals like [1,2] and [2,3] merge. Empty input returns []. Reply with one python code block only.",
  lambda a: run_code(a, "assert merge_intervals([])==[]\nassert [list(x) for x in merge_intervals([[8,10],[1,3],[2,6],[15,18]])]==[[1,6],[8,10],[15,18]]\nassert [list(x) for x in merge_intervals([[1,2],[2,3]])]==[[1,3]]\nassert [list(x) for x in merge_intervals([[1,10],[2,3]])]==[[1,10]]")),
 ("roman", "Write a Python function roman_to_int(s) for valid Roman numerals. Reply with one python code block only.",
  lambda a: run_code(a, "for s,n in [('III',3),('IV',4),('IX',9),('LVIII',58),('MCMXCIV',1994),('MMXXVI',2026),('XL',40)]: assert roman_to_int(s)==n")),
 ("bugfix", "This binary search is buggy. Reply with one python code block containing the fixed function only.\n\ndef search(a, x):\n    lo, hi = 0, len(a)\n    while lo <= hi:\n        mid = (lo + hi) // 2\n        if a[mid] == x:\n            return mid\n        if a[mid] < x:\n            lo = mid\n        else:\n            hi = mid\n    return -1\n",
  lambda a: run_code(a, "A=[1,3,5,7,9,11]\nfor i,v in enumerate(A): assert search(A,v)==i\nfor v in [0,2,8,12]: assert search(A,v)==-1\nassert search([],1)==-1")),
]
out, t0 = [], time.time()
for name, prompt, check in TASKS:
    try:
        a, secs, n, tps = ask(prompt); ok = bool(check(a))
    except Exception as e:
        a, secs, n, tps, ok = f"ERROR {e}", 0, 0, None, False
    out.append({"task": name, "pass": ok, "secs": round(secs, 1), "tokens": n, "tps": tps and round(tps, 1), "answer": a[:1500]})
    print(f"{name:10} {'PASS' if ok else 'FAIL'} {secs:5.1f}s", flush=True)
    json.dump(out, open(f"results-{which}.json", "w"), indent=1)
long = [o["tps"] for o in out if o["tps"] and o["tokens"] > 60]
print(f"{which}: {sum(o['pass'] for o in out)}/10, total {time.time()-t0:.0f}s, decode {sum(long)/len(long):.1f} tok/s" if long else f"{which}: {sum(o['pass'] for o in out)}/10")
