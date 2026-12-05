# Qwen4 Ollama Serverless Worker

Custom RunPod serverless worker for Qwen4 on Ollama 0.40.21+.

## Why this exists

The official `runpod-workers/worker-ollama` is pinned to Ollama 0.32.15 (last updated Oct 2026). Qwen4 requires Ollama ≥ 0.40.21 (released Dec 3–4, 2026).

## Deploy

1. Push this repo to GitHub
2. In RunPod console → Serverless → New Endpoint → GitHub
3. Select this repo, branch `main`, Dockerfile path `/Dockerfile`
4. Set min workers = 0 (scale to zero)
5. GPU: 24 GB+ (ADA_24 / ADA_80_PRO / H100 recommended)
6. Env: `OLLAMA_MODEL=qwen4` (default)

## Test

```bash
curl -X POST "https://api.runpod.ai/v2/<ENDPOINT_ID>/runsync" \
  -H "Authorization: Bearer <API_KEY>" \
  -H "Content-Type: application/json" \
  -d '{
    "input": {
      "messages": [{"role": "user", "content": "Hello"}]
    }
  }'
```

## Notes

- First cold start pulls ~36–37 GB model (slow). Subsequent starts are faster if volume is attached.
- Scale-to-zero works. Idle cost is near zero.
- OpenAI-compatible via Ollama's `/api/chat`.
