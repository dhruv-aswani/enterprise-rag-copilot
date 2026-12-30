# Terminal Demo

A short walkthrough of the default extractive mode. No API key or model call is required.

Start the service:

```bash
$ uvicorn app.main:app --port 8000
INFO:     Uvicorn running on http://127.0.0.1:8000
```

Check that the corpus is loaded:

```bash
$ curl -s http://localhost:8000/health | python3 -m json.tool
{
    "status": "ok",
    "mode": "extractive",
    "documents": 10,
    "chunks": 70,
    "version": "0.2.0"
}
```

Ask an answerable question. The answer is extractive, and the chunk used to build it is cited inline:

```bash
$ curl -s http://localhost:8000/query \
    -H 'Content-Type: application/json' \
    -d '{"question": "How long are audit logs retained?"}' \
  | python3 -c 'import json, sys; d = json.load(sys.stdin); print(d["answer"]); print("citations:", [c["chunk_id"] for c in d["citations"]]); print("retrieved:", [c["chunk_id"] for c in d["retrieved"]])'
Audit logs are retained for 400 days in immutable object storage. [security_policy#4]
citations: ['security_policy#4']
retrieved: ['security_policy#4', 'data_retention#4', 'deployment#5', 'data_retention#3']
```

`citations` is the subset used in the answer. `retrieved` is the full ranked candidate list, which makes retrieval and generation failures distinguishable.

Ask a question the corpus cannot support. The refusal gate runs before generation:

```bash
$ curl -s http://localhost:8000/query \
    -H 'Content-Type: application/json' \
    -d '{"question": "What is the CEO salary?"}' \
  | python3 -c 'import json, sys; d = json.load(sys.stdin); print("refused:", d["refused"]); print(d["answer"]); print("citations:", d["citations"])'
refused: True
I don't have enough information in the indexed documents to answer that. Try asking about security, data retention, incidents, the API, SLAs, onboarding, deployment, support, or procurement.
citations: []
```

Blank questions are rejected at the API boundary instead of reaching retrieval:

```bash
$ curl -s -o /dev/null -w '%{http_code}\n' http://localhost:8000/query \
    -H 'Content-Type: application/json' \
    -d '{"question": "   "}'
422
```

Run the golden evaluation set and fail the process below the threshold:

```bash
$ python3 scripts/run_eval.py --fail-under 1.0
| Metric | Value |
| --- | --- |
| Cases | 15 |
| Passed | 15 / 15 |
| Pass rate | 100.0% |
| Retrieval hit rate | 100.0% |
| Mean citation precision | 100.0% |
| Mean expected-fact coverage | 100.0% |
| Refusal accuracy | 100.0% |
| p95 latency | 0.47 ms |
| Mean latency | 0.30 ms |

Pass rate 100.0% (15/15), p95 0.47 ms
```

For an interactive comparison, open [the browser demo](http://localhost:8000/demo). The full API is also browsable at `http://localhost:8000/docs`.

## Recording the GIF

The archived `docs/demo.gif` predates v0.2.0. A new recording can be made with asciinema and rendered with agg:

```bash
asciinema rec --headless --window-size 112x15 \
  --command "bash scripts/record_demo.sh" demo.cast

agg --theme github-dark --font-family "JetBrains Mono" \
  --font-size 19 --line-height 1.45 --speed 1.2 \
  --cols 112 --rows 15 demo.cast docs/demo.gif
```

The terminal frame, title bar, and window chrome were composited with Pillow. The corpus, answers, and eval output are unchanged; only the presentation is staged.

