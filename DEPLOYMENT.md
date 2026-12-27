# Public deployment ($0/month)

IslamAI was built as a local-first Windows app. This guide runs the same app
on the public internet without a monthly bill. The retrieval pipeline
(Chainlit, LangGraph, BGE embeddings, FAISS) and the answer model are the same
ones the local app uses.

## Architecture

```text
visitor ──HTTPS──▶ your domain (Cloudflare DNS)
                     │  Cloudflare Tunnel (free, outbound-only, no open ports)
                     ▼
        Oracle Cloud Always Free VM (Ampere A1, Ubuntu, Docker)
          ├─ islamai container: Chainlit + LangGraph + BGE + FAISS (CPU)
          │    state (model cache, FAISS indexes) in the islamai-data volume
          └─ cloudflared container
                     │
                     ▼
        OpenRouter (or the Gemini API) for answer generation
```

| Piece | Why this one | Cost |
| --- | --- | --- |
| Oracle Always Free A1 VM | The only free host with enough RAM for PyTorch, BGE and FAISS (about 2 GB). Free Hugging Face Docker Spaces closed to new apps in 2026, and the Render, Koyeb and Railway free tiers give 512 MB. | $0. A free-only account is never charged unless you choose to upgrade it. |
| Cloudflare Tunnel | HTTPS on your own domain, no inbound ports, and you can move to another host later by moving the token. Does not use Workers quotas. | $0 |
| OpenRouter | Same Gemini model as local, billed from prepaid credit. Alternatively use a `:free` model, which gives 1,000 requests/day once you have bought $10 of credit. | Prepaid credit or $0 |

## What changed in the code, and why

Each change is off by default, so the local Windows app behaves exactly as before.

| Change | File | Reason |
| --- | --- | --- |
| `ISLAMAI_PUBLIC=1` public mode | `src/core/config.py`, `src/app.py` | Locally, one trusted `local-user` owns the saved history. Shown publicly, every visitor would share that history. Public mode registers neither the header-auth hook nor the SQLite data layer, so each visitor gets a private chat that is not saved. |
| Server-only API key in public mode | `src/app.py` (`_ensure_google_key`) | The local key form saves to the server `.env`, which would let any visitor replace your key. Public mode reads the key from the environment only and never shows the form. |
| Question limits | `src/core/usage_limits.py`, `src/app.py` (`on_message`) | Protects your API credit from abuse: `ISLAMAI_MAX_MESSAGES_PER_CHAT` (default 20) and a site-wide `ISLAMAI_MAX_MESSAGES_PER_DAY` (default 300). |
| `LLM_PROVIDER=openrouter` | `src/core/graph.py` (`make_chat_model`), `pyproject.toml` (`langchain-openai`) | OpenRouter is OpenAI-compatible, so `ChatOpenAI` with a different `base_url` works. The graph, tools and prompt don't change. `google` stays the default. |
| Linux lock targets | `pyproject.toml` `[tool.uv] environments` | The lock was Windows-only. Adding Linux x86_64 and aarch64 lets the container install the same pinned, CPU-only packages. |
| Container files | `Dockerfile`, `.dockerignore`, `deploy/` | Reproducible deploys that you can move between hosts. |

## One-time setup

### 1. Oracle Cloud VM

1. Sign up at <https://www.oracle.com/cloud/free/>. Pick a home region near your
   visitors; Always Free VMs must live there. **Do not upgrade to Pay As You Go**
   if you want a guarantee of no charges.
2. Compute > Instances > Create. Image: Ubuntu 24.04. Shape: `VM.Standard.A1.Flex`
   (marked *Always Free eligible*), **1 OCPU, 6 GB RAM**. The app's memory use
   (about 2 GB) should stay above 20% of 6 GB, which keeps the VM out of Oracle's idle-reclaim rule
   (CPU, network *and* memory all under 20% for 7 days). Boot volume: 50 GB.
   If you see "Out of capacity", retry later or pick another availability domain.
3. Add your SSH public key. No ingress rules are needed beyond SSH, because the tunnel
   connects outward.
4. SSH in and install Docker:

   ```bash
   curl -fsSL https://get.docker.com | sudo sh
   sudo usermod -aG docker $USER && newgrp docker
   ```

### 2. Lock file (one time, on your Windows PC)

The lock must include the new Linux targets. With the pinned uv:

```powershell
uv lock
git commit -am "build: lock Linux targets for public deployment" && git push
```

### 3. Cloudflare Tunnel

1. Your domain must use Cloudflare DNS (add the site on the free plan if it doesn't).
2. Cloudflare dashboard > Zero Trust > Networks > Tunnels > Create a tunnel >
   Cloudflared. Name it `islamai` and copy the token.
3. Add a public hostname, for example `islam.yourdomain.com`, with service
   `http://islamai:8000`.

### 4. Run it

```bash
git clone https://github.com/sak0x7d5/LearnIslamAI.git && cd LearnIslamAI
cp deploy/.env.example deploy/.env && nano deploy/.env   # keys + tunnel token
docker compose -f deploy/docker-compose.yml up -d --build
docker compose -f deploy/docker-compose.yml logs -f islamai
```

The first visit builds the Quran and Hadith indexes, which takes several minutes
on the free VM. They are kept in the `islamai-data` volume, so restarts are fast.

### Updating

```bash
git pull && docker compose -f deploy/docker-compose.yml up -d --build
```

## Moving elsewhere later

Any Linux host with about 3 GB RAM and Docker works: run the same compose file
and reuse the tunnel token. DNS doesn't change.

## Before you announce it

`docs/RELEASE_READINESS.md` still lists corpus redistribution rights (the
English Quran and Hadith translations) as unresolved. Running the app publicly
displays that text to the public, so clear those rights or accept the risk first.
