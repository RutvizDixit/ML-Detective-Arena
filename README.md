# ML Detective Arena

A browser-playable educational game about Supervised, Unsupervised and Reinforcement Learning.

## Local desktop run

```bash
python -m pip install -r requirements.txt
python main.py
```

## Build for the browser

```bash
python -m pip install -r requirements.txt
python -m pygbag --build .
```

For local browser testing, run `python -m pygbag .` and open the local URL printed by Pygbag.

## Gemini setup

The game sends question-generation requests to `/api/generate`. The Vercel Python function reads `GEMINI_API_KEY` from the server environment and calls Gemini. Never put the API key in `main.py`, JavaScript, or a committed `.env` file.

In Vercel, add these Environment Variables:

- `GEMINI_API_KEY` — your Google AI Studio API key
- `GEMINI_MODEL` — optional; defaults to `gemini-3.5-flash-lite`

The existing offline question bank is used if the Gemini request fails.

## Deploy with GitHub + Vercel

1. Create a GitHub repository and upload the contents of this folder.
2. In Vercel, choose **Add New → Project**, import that GitHub repository, and deploy.
3. Add the two environment variables above in **Project Settings → Environment Variables**.
4. Redeploy after adding the variables.

The Vercel build command and static output folder are configured in `vercel.json`.
