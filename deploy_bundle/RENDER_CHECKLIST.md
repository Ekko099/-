# Render Publish Checklist

You are ready to publish this app to Render.

## Prerequisites

- A GitHub account
- This project pushed to a GitHub repository
- A Render account

## Steps

1. In this folder, create a Git repo:

```bash
git init
git add .
git commit -m "Prepare lead platform for Render"
```

2. Push the repo to GitHub.

3. Open Render and choose **New +** → **Web Service**.

4. Connect the GitHub repo and let Render read `render.yaml`.

5. Deploy the service.

6. After deployment, copy the public URL from Render.

## What Render uses

- `render.yaml` for service config
- `requirements.txt` for dependencies
- `lead_platform_app_v3.py --prod` for production startup

## If you want the fastest path

Use the GitHub CLI or the GitHub website to create the repository, then connect it to Render.
