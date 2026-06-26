# HelloAgents Trip Planner

[English](./README.md) | [中文](./README_ZH.md)

An enhanced travel planning app built on top of the Hello-Agents open-source project, with recommendation discovery, Xiaohongshu-powered inspiration, clickable note tracing, and source-aware image fallback.

If this project helps you or inspires your work, please consider giving it a Star.

Suggested GitHub description:
`An enhanced Hello-Agents travel planner with recommendation discovery, Xiaohongshu inspiration, clickable source tracing, and map-based itinerary generation.`

## Overview

This project is a secondary development based on the Hello-Agents open-source project. It keeps the original agent-driven trip planning workflow, then extends it into a more complete travel product experience with inspiration discovery, recommendation browsing, Xiaohongshu-powered context, and clickable source tracing.

## What is improved compared with the original version

1. Added a dedicated Recommendation Explorer page based on recommendation search and Xiaohongshu notes, with clickable source links.
2. Added a featured destinations panel on the right side of the home page so users can start from inspiration before filling the planner form.
3. Added Xiaohongshu note context into the trip generation flow itself, and exposed clickable reference tracing in the final result page.

## Key features

- Agent-based trip planning built on Hello-Agents
- AMap-backed map context and itinerary visualization
- Recommendation discovery with `local`, `xiaohongshu`, and `hybrid` modes
- Streaming trip generation with a visible progress bar and step-by-step status updates
- Clickable Xiaohongshu note references in the generated result
- Popular destinations panel on the home page
- Fallback from Unsplash to Xiaohongshu cover images when external image search fails
- Vue 3 + TypeScript frontend and FastAPI backend

## Screenshots

### Home page

![Home page](./docs/screenshots/home.png)

### Recommendation Explorer

![Recommendation Explorer](./docs/screenshots/recommendations.png)

### Streaming generation progress

The planner includes a visible progress bar, step states, and processing logs while the itinerary is being generated.

![Generation progress](./docs/screenshots/progress.png)

### Result page

![Result page top](./docs/screenshots/result-top.png)

![Result page bottom](./docs/screenshots/result-bottom.png)

## Deployment references

This project’s setup and deployment ideas mainly reference:

- [datawhalechina/hello-agents](https://github.com/datawhalechina/hello-agents)
  - for the agent-oriented project structure and environment-driven runtime setup
- [jackwener/xiaohongshu-cli](https://github.com/jackwener/xiaohongshu-cli)
  - for Xiaohongshu CLI installation, login, and note search integration

## Required API keys

You should prepare the following API keys before deployment:

- LLM API key
  - such as OpenAI, DeepSeek, or any other compatible provider
- AMap Web Service Key
  - create one at [https://console.amap.com/](https://console.amap.com/)
- Unsplash Access Key
  - create one at [https://unsplash.com/developers](https://unsplash.com/developers)

Optional but recommended:

- AMap Web JS Key
  - used by the frontend map view
- Xiaohongshu CLI login session
  - required if you want Xiaohongshu search and reference integration to work

## Project structure

```text
helloagents-trip-planner/
├── backend/
│   ├── app/
│   │   ├── agents/
│   │   ├── api/
│   │   ├── data/
│   │   ├── models/
│   │   └── services/
│   ├── .env.example
│   ├── requirements.txt
│   └── run.py
├── frontend/
│   ├── src/
│   │   ├── services/
│   │   ├── types/
│   │   └── views/
│   ├── .env.example
│   ├── package.json
│   └── vite.config.ts
└── README.md
```

## Example local deployment

### 1. Prerequisites

- Python 3.10+
- Node.js 16+
- AMap API keys
- LLM API key
- Xiaohongshu CLI login if Xiaohongshu search is enabled

### 2. Install Xiaohongshu CLI

Example with `uv`:

```bash
uv tool install xiaohongshu-cli
```

Or with `pipx`:

```bash
pipx install xiaohongshu-cli
```

Then log in:

```bash
xhs login --qrcode
```

### 3. Backend setup

```bash
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

Example `backend/.env`:

```env
AMAP_API_KEY=your_amap_web_service_key
LLM_API_KEY=your_llm_api_key
LLM_BASE_URL=https://api.openai.com/v1
LLM_MODEL_ID=gpt-4o-mini
UNSPLASH_ACCESS_KEY=your_unsplash_access_key
UNSPLASH_SECRET_KEY=your_unsplash_secret_key
XIAOHONGSHU_PROVIDER=xiaohongshu-cli
XIAOHONGSHU_RESULT_LIMIT=6
XIAOHONGSHU_TIMEOUT_SECONDS=25
HOST=0.0.0.0
PORT=8000
DEBUG=false
```

Start the backend:

```bash
python run.py
```

### 4. Frontend setup

```bash
cd frontend
npm install
cp .env.example .env
```

Example `frontend/.env`:

```env
VITE_API_BASE_URL=http://localhost:8000
VITE_AMAP_WEB_JS_KEY=your_amap_web_js_key
```

Start the frontend:

```bash
npm run dev
```

Open:

```text
http://localhost:5173
```

## Main user flows

### Recommendation discovery

- Search by city, preferences, budget level, and travel companions
- Switch between `local`, `xiaohongshu`, and `hybrid`
- Open source links directly from recommendation cards

### Home-page inspiration

- Browse featured mainstream destinations from the right-side panel
- Add a destination directly into the planner form

### Trip generation with source tracing

- Generate a trip plan with map context plus Xiaohongshu inspiration
- Watch the generation progress in real time with a progress bar and staged updates
- View clickable reference cards in the final result page
- Jump to the original Xiaohongshu notes from the result page

## Notes

- Local `.env` files, caches, databases, build outputs, and `node_modules` are ignored from Git.
- When Unsplash search fails, the backend can fall back to Xiaohongshu cover images for safer visual display.

## Acknowledgements

- [datawhalechina/hello-agents](https://github.com/datawhalechina/hello-agents)
- [jackwener/xiaohongshu-cli](https://github.com/jackwener/xiaohongshu-cli)
- [sugarforever/amap-mcp-server](https://github.com/sugarforever/amap-mcp-server)
- [AMap Open Platform](https://lbs.amap.com/)
