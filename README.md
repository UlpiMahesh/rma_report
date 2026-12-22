# RMA Client Portal

Excel-driven RMA reporting prototype. No database is used. The backend holds one active published dataset in memory.

## Requirements
- Python 3.10+
- Node.js 20+
- Windows, macOS or Linux

## 1. Start backend

```powershell
cd backend
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
```

Edit `.env` and set a long random `ADMIN_TOKEN`.

```powershell
uvicorn app.main:app --reload --port 8000
```

API docs: http://localhost:8000/docs

## 2. Start frontend

Open a second terminal:

```powershell
cd frontend
npm install
```

Create `frontend/.env.local`:

```env
VITE_API_URL=http://localhost:8000
```

Then run:

```powershell
npm run dev
```

Open http://localhost:5173

## 3. Upload and publish

1. Open Administration.
2. Enter the same `ADMIN_TOKEN` configured in backend `.env`.
3. Choose the RMA `.xls` or `.xlsx` workbook.
4. Upload and validate.
5. Review worksheet, counts and preview.
6. Click Publish.

Clients can then use Dashboard, Device Search, DM Overview and Detailed RMA Report.

## Data rules
- Blank RMA means null, empty string or whitespace-only string.
- Dashboard DM summary: blank RMA and age > 10 and age < 30.
- Detailed report: all blank RMA records.
- Age buckets: 0–10 inclusive; >10–30 inclusive; >30–90 inclusive; >90.
- Serial numbers and item codes are read as text.
- Invalid ages are retained as -1 internally and excluded from the displayed age buckets.

## Important limitations
- The active dataset is in backend memory. Restarting/redeploying the backend clears it; upload and publish again.
- Run a single backend instance. Multiple instances do not share memory.
- Admin upload is protected by a shared token, not full user authentication. Do not expose this prototype publicly with real client data until proper client authentication and access controls are implemented.
- The initial prototype has no historical snapshots or persistent file storage.

## Deployment
Backend: deploy `backend` to Render using `render.yaml`, set `ADMIN_TOKEN` and `CORS_ORIGINS`.
Frontend: deploy `frontend` to Cloudflare Pages, build command `npm run build`, output directory `dist`, and set `VITE_API_URL` to the deployed backend URL.


## Latest reporting updates

- Dashboard includes a District Manager summary of RMA-pending devices aged >10 and <=30 days.
- Detailed report age filters are checkboxes: 0–10, 10–30 and Over 30 days (tick 0–10 and 10–30 together for 0–30). Multiple checked ranges are combined as a union.
- The Detailed Report **Copy** action copies the visible report panel as a PNG image to the clipboard (not text). Use Chrome or Edge on `localhost` or an HTTPS deployment; browser clipboard image permission is required. Paste the image directly into WhatsApp or another app.
- The image snapshot captures the currently visible report page (up to the page size shown), with its current filters.

Frontend dependencies: `html-to-image` (report snapshot). Run `npm install` in `frontend` after extracting.

## UI redesign (RMA/Desk)
- New look: light and dark themes with frosted-glass panels. The theme toggle is in the top bar; the choice is saved in the browser (`rma-theme`). Light is the default.
- Fonts (Big Shoulders Display, Schibsted Grotesk, Martian Mono) load from Google Fonts. All colors are CSS variables at the top of `frontend/src/style.css`.
- The dashboard age strip uses a new API field, `blank_rma_0_10` (blank RMA, age 0–10 days).
- "Copy as image" renders on a solid theme background so pasted images are never transparent.
- Added `@types/react`, `@types/react-dom` and `src/vite-env.d.ts` so `npm run build` type-checks. Removed `recharts` (no longer used).

- Title is now "RMA Dashboard". Clicking a district manager row on the Dashboard opens the Detailed Report filtered to that DM and the 10–30 day age range; "See detailed report" opens it with only the 10–30 day filter. Blank DMs show as "Unassigned DM" and filter correctly.
- Age-range dropdown now stacks above the report table and closes on outside click.

- Mobile: header collapses to a logo row plus a swipeable tab row; report rows become cards under 640px; inputs are 16px (stops iOS zoom-on-focus); the drill-down arrow is always visible on touch screens.
- Copy as image / Save image: the report is rendered off-screen at full width, so every column is included (current page of 25 rows). Copy uses the promise form of ClipboardItem for iOS Safari.
- Fonts are now self-hosted via @fontsource (no Google Fonts), which is also what lets the image capture embed them.

## Keeping the published report across restarts (Cloudflare R2)
Render's free tier sleeps after ~15 minutes idle and forgets in-memory data. When R2 is configured, **Publish** also saves the workbook to a private bucket, and the backend re-reads it on startup (and retries on the next status request if storage was briefly unreachable).

Setup (menu names may differ slightly):
1. Cloudflare dashboard -> R2 -> create a bucket (e.g. `rma-reports`). Keep it private.
2. R2 -> Manage API tokens -> create a token with Object Read & Write, limited to that bucket. Copy the Access Key ID and Secret Access Key (shown once). Your Account ID is on the R2 overview page.
3. Render -> your service -> Environment: set `R2_ACCOUNT_ID`, `R2_ACCESS_KEY_ID`, `R2_SECRET_ACCESS_KEY`, `R2_BUCKET`. Redeploy.
4. Upload and publish a report. The message should say it was saved. To confirm: restart the service in Render, reload the app, and the report should still be there.

If the variables are missing the app still works, but the publish message warns that the report will be lost on restart. `/api/admin/status` returns `persistent_storage: true/false`.
