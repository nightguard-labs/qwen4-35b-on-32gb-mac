# Qwen4-35B-A3B on a 32 GB MacBook: what it can do, and where it breaks

Tests run on an M1 Pro with 32 GB, using [oMLX](https://github.com/jundot/omlx) 0.8.5 and the
[mlx-community oQ4e](https://huggingface.co/mlx-community/Qwen4-35B-A3B-oQ4e-mtp) build, with the n-gram table kept on SSD.
All scoring is done by code, never by a model. **Each test was run once**, so treat exact numbers and break points as rough.

## Does it fit?
- About 22 GB in memory. It loads in about 10 s and writes about **38 tokens/s**.
- The default memory guard refused to load it. I had to set `--memory-guard-gb 25`.
- macOS shows memory pressure "warning" while it is loaded. Swap barely grew. This is a real risk on 32 GB: use `watchdog.sh`.
- Setting: `qwen4_ple_ssd_offload: true`. The model also needs `xgrammar` installed and "trust remote code" on (read the code first).

```
omlx serve --model-dir <dir> --host 127.0.0.1 --port 8096 --memory-guard-gb 25 --no-cache
```

## Basic set (10 easy tasks, `eval.py`)
| Run | Score | Time |
|---|---|---|
| Qwen4, thinking on (low) | 10/10 | 51 s |
| Qwen4, thinking off | 9/10 (missed multi-step arithmetic) | 33 s |
| LFM2.5-24B | 10/10 | 144 s |

## Hard coding (5 problems, tests checked against reference solutions, `claims.py`)
| Model | Solved | Time |
|---|---|---|
| Claude Opus 5.5 (cloud) | 5/5 | 53 s |
| Qwen4-35B (local) | 5/5 | 181 s |
| LFM2.5-24B (local) | did not finish: no answer to problem 1 after 12,000 tokens, then my time limit ended the run | |

A 5/5 tie means these problems were **too easy to separate the two**, not that the models are equal.

Also passed: facts from a 23K-token log, reading text and counting shapes in an image, one tool call,
and not inventing an answer about a made-up `nmap` option.

## Limits (`limits_run1.py`, `limits_run2.py`)
| Test | Passed | Broke at |
|---|---|---|
| Find facts in a long log | 16K, 31K, 48K, 62K tokens | not reached (62K took 226 s) |
| Multiply two numbers by hand | 4, 8, 14 digits | 22 digits: used all 16K output tokens |
| Trace code by hand | 20, 60 lines | 150 lines |
| Track 7 cups through swaps | 10 swaps | 18 swaps (25 also failed with effort "high") |

Following many small steps is the weak spot. Give it a code runner for counting, math and state.

## A mistake in my own test
In the first tracing test the values collapsed to zero partway through, so the 150 and 350 line "passes" meant nothing.
`limits_run1.py` is kept as it ran. **Ignore its `trace` results.** `limits_run2.py` is the fixed version.

## Not tested
1M-token context, running on 16-18 GB, long agent work, the speed difference with the n-gram table in memory.

## Run it
Start the server, then `python3 eval.py qwen`, `python3 claims.py qwen`, `python3 claims.py extras` (needs Pillow).
Model-written code runs inside `sandbox-exec` with no network, no file writes and no access to `/Users`.
The `lfm` runs expect an Ollama-style server on port 11435. Results (answers removed) are in `results/`.
