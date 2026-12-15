# LeadIntel AI frontend

Start the backend from the repository root:

```sh
uv run uvicorn app.main:app --host 127.0.0.1 --port 8000
```

In another terminal, start the frontend:

```sh
cd frontend
npm run dev
```

The Vite development server proxies `/api` requests to `127.0.0.1:8000`.
Production hosting must route `/api` to the backend separately. The workspace
uses the real agent; use fictional customer information. The lead panel displays
the accumulated information, completeness, and qualification reasons returned
by the API.

Run `npm run build`, `npm run lint`, and `npm test` from the frontend directory
to validate. The tests use Node.js 22.6 or newer for built-in TypeScript support.
