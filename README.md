# LumaSpace Hologram Campaign Studio

A Streamlit MVP for planning hologram-style ads on building facades. Its
campaign agent coordinates a creative brief, three ad directions, placement
guidance, and a stylized building preview. Campaigns can be saved to a local
workspace library.

[![Deploy to Streamlit](https://static.streamlit.io/badges/streamlit_badge_black_white.svg)](https://share.streamlit.io/deploy?repository=PSivaMallikarjun/Hologram_AI&branch=main&mainModule=app.py)

**Live app:** [Open LumaSpace Hologram Campaign Studio](https://psivamallikarjun-hologram-ai-app-edw8tr.streamlit.app/)

## What it does

- Builds a campaign from the brand, product, audience, objective, tone, offer,
  and site conditions.
- Uses Gemini for ad-copy generation when a `GEMINI_API_KEY` is configured or
  entered in the sidebar. Only text from the campaign brief is sent to Gemini;
  uploaded building images are not.
- Provides a local, deterministic creative assistant when no API key is set.
  This fallback does not call an AI model.
- Checks generated copy for required fields, length, and a small set of
  unsupported-claim flags before displaying it.
- Creates a CSS hologram-style preview over an optional uploaded building
  photo. The preview is a visual concept, not a physical hologram or projection
  mapping simulation. User-provided copy is escaped before it is embedded in
  the isolated preview frame.
- Saves campaign concepts in a local SQLite database, separated by workspace
  name. Workspace labels are not authentication or access control.

## Run locally

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
streamlit run app.py
```

Gemini is optional. Configure a key in the process environment before launching:

```powershell
$env:GEMINI_API_KEY = "your-key"
streamlit run app.py
```

Alternatively, enter the key in the app sidebar; it is held in the current
browser session and is not saved with campaigns. Requests that use Gemini send
the text brief to Google's Gemini API. Do not put secrets or confidential
customer data in campaign fields.

## Deploy on Streamlit Community Cloud

1. Select this GitHub repository and branch `main`.
2. Set `app.py` as the app entry point.
3. Add `GEMINI_API_KEY` under the app's secrets if Gemini copy generation is
   desired.

The SQLite database on hosted Streamlit instances may be ephemeral and is not
a managed multi-tenant database. The app does not include sign-in, tenant
isolation, team roles, billing, campaign approvals, or persistent cloud
storage. Add those before offering it as a production SaaS.

## Test

```powershell
python -m unittest discover -s tests -v
```

## Projection and advertising safety

The UI demonstrates a hologram-inspired visual effect only. It cannot turn a
building into a hologram or replace physical projectors, transparent LED
surfaces, mapping software, or installation engineering. Real installations
require written building-owner permission, appropriate equipment and
structural review, municipal/advertising permits, accessibility and traffic
safety checks, and compliance with brightness, heritage, aviation, and
light-pollution rules. Verify claims and approvals with qualified reviewers
before publishing any creative.
