# One-Click Public Deployment

Recommended: Render.

## What to do

1. Push this folder to GitHub.
2. Create a new **Web Service** on Render and connect the repository.
3. Render will read `render.yaml` automatically.
4. After deployment finishes, open the public URL Render gives you.

## What is already included

- `requirements.txt` — installs dependencies
- `Procfile` — production start command
- `render.yaml` — Render service config
- `Dockerfile` — optional container deployment

## Local test

```bash
python lead_platform_app_v3.py --host 0.0.0.0 --port 7860
```

Open:

- Local machine: `http://127.0.0.1:7860`
- Other devices on the same network: `http://192.168.2.105:7860`
- Health check: `http://127.0.0.1:7860/healthz`

## Production mode

```bash
python lead_platform_app_v3.py --prod --host 0.0.0.0 --port 7860
```

## Notes

- If you do not want the data public, add access control after deployment.
- If you prefer a different host, the same `requirements.txt` + `Procfile` also works there.
