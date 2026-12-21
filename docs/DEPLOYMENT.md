# Public-view deployment guide

CampusBite is a Vite frontend + FastAPI backend + SQLite. For a competition walkthrough, a single VM or PaaS pair is enough.

## Option A — Local demo (judges on your laptop)

```bash
cd backend
python -m venv .venv
.venv\Scripts\activate   # Windows
pip install -r requirements.txt
copy ..\.env.example .env
uvicorn app.main:app --reload --port 8000

cd ../frontend
npm install
npm run dev
```

Open http://localhost:5173

## Option B — Public URL (Render + Netlify/Vercel, or one Railway service)

### Backend (Render / Railway / Fly)

1. Set root to `backend`.
2. Start command: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`
3. Disk or persistent volume for `campusbite.db` if you want groups to survive restarts.
4. Environment:
   - `CORS_ORIGINS=https://your-frontend.example`
   - `SWIGGY_MCP_MODE=simulated` unless OAuth is allowlisted
   - Never put a real access token in a public screenshot

### Frontend (Vercel / Netlify)

1. Root: `frontend`
2. Build: `npm run build`
3. Publish: `dist`
4. Either proxy `/api` to the backend or set the frontend to call the public API origin.

If the frontend is on another domain, change `frontend/src/api.js` fetch paths to the backend origin, or add a Vite `define` for `VITE_API_BASE`.

### SQLite caveat

SQLite on ephemeral PaaS disks resets. For a 48-hour judging window that is acceptable. For a week-long pilot, use Postgres by changing `DATABASE_URL`.

## Live Swiggy Food MCP

Follow https://mcp.swiggy.com/builders/docs/start/authenticate/

1. Dynamic client registration / allowlisted `redirect_uri` (`http://localhost` is OK for local).
2. OAuth 2.1 PKCE: `/api/mcp/oauth/start` then `/api/mcp/oauth/callback`.
3. Put the access token in `SWIGGY_MCP_ACCESS_TOKEN` (server env only).
4. `SWIGGY_MCP_MODE=live`
5. Email builders@swiggy.in for production redirect allowlisting before recording a “live order” video.

Until that handshake succeeds, the UI must keep the **Simulated Swiggy Food MCP** banner.

## Health checks

- `GET /api/health`
- `GET /api/mcp/status` → `mode: simulated|live`
- Create group → join → optimise → confirm → place (simulated warning present)
