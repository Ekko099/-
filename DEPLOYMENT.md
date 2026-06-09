# Lead Platform Deployment

This app can run in two simple ways:

## Local / LAN

```bash
python lead_platform_app_v3.py --host 0.0.0.0 --port 7860
```

Open:

- Local machine: `http://127.0.0.1:7860`
- LAN devices: `http://<your-lan-ip>:7860`

Health check:

- `http://<host>:7860/healthz`

## Production

### Option 1: Waitress

```bash
python lead_platform_app_v3.py --prod --host 0.0.0.0 --port ${PORT:-7860}
```

### Option 2: Procfile platforms

Use the included `Procfile` with any platform that supports it.

### Option 3: Docker

Build and run with the included `Dockerfile`.

## Notes

- The app stores data in the workspace CSV files.
- For public deployment, put the app behind HTTPS and restrict access if the data is sensitive.
- `lead_platform_app_v3.py` avoids binding to `127.0.0.1` by default so it can be exposed externally.
