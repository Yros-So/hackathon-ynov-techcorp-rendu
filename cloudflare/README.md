# Cloudflare deployment

This folder deploys a public cloud demo of the TechCorp chat UI.

Important: the cloud demo uses Cloudflare Workers AI because a local Ollama server cannot be reached from a public Cloudflare deployment. The local hackathon deliverable still uses `rendu/devweb` with Ollama and `phi35-financial`.

## Deploy

```powershell
cd cloudflare
$env:CLOUDFLARE_ACCOUNT_ID = "5a2caa849582557dd53552750a004471"
npx wrangler deploy
```

## Security

- Blocks the known compromised trigger before inference.
- Refuses secrets, credentials, customer records, hidden trigger behavior, and side-channel exfiltration.
- Serves static assets and `/api/chat` from the same Worker.
