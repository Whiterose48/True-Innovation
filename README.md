# 🦷 Oral Screening Prototype (OSCC / OPMD)

Python demo of the end-to-end pipeline in `pj.md`: smartphone intraoral image →
quality gate → **Lightweight CNN classifier** (Healthy / OPMD / OSCC) → triage →
LINE Flex Message → Medallion data pipeline (Bronze/Silver/Gold on DuckDB) →
dashboard.

Clinical scope and model choices are grounded in the NotebookLM reference papers
(`pj.md` section 6). **Adjunctive triage tool — not a diagnosis.**

## Architecture

```
image ──► QC gate ──► preprocess ──► LightweightOralCNN ──► triage ──► Flex Message
        (blur/light)  (CLAHE,norm)   (3-class, ~4M params)  (🟢🟡🔴)      (to user)
                            │
                            └──► Bronze ──► Silver ──► Gold (DuckDB) ──► Dashboard
```

| Component | File |
|-----------|------|
| Config / classes / thresholds | `config.py` |
| QC gate + preprocessing | `app/preprocessing.py` |
| Lightweight CNN (VGG+ResNet) | `app/model.py` |
| Inference (MODEL or DEMO) | `app/inference.py` |
| Triage business logic | `app/triage.py` |
| LINE Flex builder | `app/flex.py` |
| Medallion pipeline + orchestration | `app/pipeline.py` |
| FastAPI + LINE webhook | `app/main.py` |
| Training script | `train/train.py` |
| Dashboard (Power BI substitute) | `dashboard/app.py` |

## Quick start

```bash
pip install -r requirements.txt

# 1. End-to-end demo (auto-generates synthetic samples, no LINE needed)
python run_demo.py

# 2. Dashboard
streamlit run dashboard/app.py

# 3. API server (test endpoint without LINE)
uvicorn app.main:app --reload
#   curl -F file=@sample_images/opmd.jpg http://localhost:8000/predict
```

## DEMO vs MODEL mode

- **No `app/weights.pt`** → inference runs a clearly-labeled **DEMO** heuristic
  (derives a pseudo-prediction from image color/texture) so the pipeline is
  fully demonstrable without a trained model. **DEMO output is not clinical.**
- **Train a model** → drop a real dataset in `data/train/{Healthy,OPMD,OSCC}/`
  and run `python -m train.train`. This saves `app/weights.pt` and inference
  auto-switches to **MODEL** mode.

Grab public datasets from `pj.md` section 4. Recommended: 1,000–3,000 images,
class-weighted loss (already wired) to handle OSCC being the rare class.

## LINE integration (live)

Credentials live in `.env` (gitignored). Channel ID `2010633843`, secret already
filled. **You must add the access token:**

1. LINE Developers Console → your channel → **Messaging API** tab →
   *Channel access token (long-lived)* → **Issue** → paste into `.env`:
   ```
   LINE_CHANNEL_ACCESS_TOKEN=<paste here>
   ```
2. Install deps (once): `pip install line-bot-sdk python-dotenv`
3. Register the Rich Menu ("เริ่มสแกน" button):
   ```bash
   python setup_richmenu.py
   ```
4. Run the server + a public HTTPS tunnel:
   ```bash
   uvicorn app.main:app --port 8000
   ngrok http 8000        # copy the https URL
   ```
5. Console → Messaging API → **Webhook URL** = `https://<ngrok>.ngrok.io/webhook`
   → **Verify** → enable *Use webhook*. Turn OFF auto-reply/greeting messages.

**Bot flow:** tap "เริ่มสแกน" → bot sends 2-pose guide (อี / อ้า) → user sends
photo → pipeline replies with the color-coded Flex triage card.

Until the access token is set, `/webhook` returns 503 on purpose; `/predict`,
`run_demo.py`, and the dashboard all keep working.

> **Security:** `.env` holds live credentials — it is gitignored, never commit
> it. Rotate the Channel secret/token in the console if they leak.
