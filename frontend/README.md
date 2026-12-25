# agenda_rest_api — Frontend

Next.js 16 (App Router) + React 19 + TypeScript + Tailwind CSS, with the AI chat
interface, auth, and dashboard for **agenda_rest_api**.

## Prerequisites

- [Bun](https://bun.sh) (recommended) or Node.js 22.12+ (Node 22, 24 or 26 for the full test toolchain)
- The backend running at `http://localhost:8000` (see the project root `README.md` — `make dev`)

## Getting Started

```bash
bun install        # install dependencies
bun dev            # start the dev server on http://localhost:3000
```

Or run it in Docker from the project root: `make dev-frontend`.

## Environment

Copy `.env.example` to `.env.local` and adjust as needed:

| Variable | Description |
|----------|-------------|
| `BACKEND_URL` | Backend HTTP base URL (server-side calls / proxying) |
| `BACKEND_WS_URL` | Backend WebSocket URL for the chat stream |
| `NEXT_PUBLIC_AUTH_ENABLED` | Toggle auth UI (`true` when JWT/OAuth is enabled) |

## Scripts

```bash
bun dev              # dev server (hot reload)
bun run build        # production build
bun run start        # serve the production build
bun run lint         # ESLint
bun run lint:fix     # ESLint with autofix
bun run format       # Prettier
bun run type-check   # tsc --noEmit
bun run test:e2e     # Playwright end-to-end tests
```

## Project Structure

```
src/
├── app/            # Next.js App Router — locale-prefixed routes ([locale]/…)
├── components/     # React components (chat, auth, dashboard, marketing, ui, …)
├── hooks/          # useChat, useWebSocket, and friends
├── lib/            # API clients, query keys, helpers
├── stores/         # Zustand state
├── types/          # Shared TypeScript types
├── i18n.ts         # next-intl configuration
└── middleware.ts   # locale routing + auth guards
```

## Internationalization

Routes are locale-prefixed (`/{locale}/…`) via [next-intl](https://next-intl-docs.vercel.app/).
Add a locale by extending `i18n.ts` and providing its message catalog.

## Deployment (Vercel)

```bash
npx vercel --prod
```

In the Vercel dashboard set `BACKEND_URL`, `BACKEND_WS_URL`, and
`NEXT_PUBLIC_AUTH_ENABLED=true`. See the project root `docs/deploy.md` for details.

## Housing Agenda Tracker (local demo)

The housing workspace is separate from the template authentication and API
routes. Use the mock frontend without starting FastAPI or connecting to a database:

```sh
bun install
HOUSING_DEMO=1 bun dev --hostname localhost
```

Open <http://localhost:3000/> (redirects to `/housing` when
`HOUSING_DEMO=1`) or visit <http://localhost:3000/housing> directly.

- Dashboard: date-range metrics, source diagnostics and related links
- Agenda items: text/city/source/date/match filters, sorting, pagination and CSV
- Item details: matched terms highlighted, synthetic document and provenance
- Keywords: add, edit, toggle and remove rules; matches recompute immediately
- Scrape sources: local add/edit/pause/remove; no network access by the crawler
- Scrape history: filters, outcomes, counts, duration and illustrative run logs

The synthetic dataset is in `src/lib/housing/mock-data.ts`, domain models
in `src/types/housing.ts`, and the UI mutation boundary in
`src/components/housing/workspace.tsx`. Replace the mock repository only after
agreeing the backend API contract; the current demo never calls it. Changes
persist during navigation in the housing workspace and reset on refresh.

Design references: [CivicObserver](https://civic.observer/) (local-document
search and filters); [Granicus/Legistar](https://customercare.legistar.com/Page.aspx?M=D)
(meeting/agenda context); [Quorum](https://www.quorum.us/products/state/)
(keyword/issue tracking and export); [Airflow](https://airflow.apache.org/docs/apache-airflow/stable/ui.html)
(run health, outcomes, duration and diagnostic detail). The UI keeps the provided
navy sidebar and practical table layout while improving scanability, explicit data
provenance, accessibility and mobile navigation.

Dependency note: frontend dependencies use stable registry versions (December 24, 2026). Compatible stable bounds: TypeScript ~6.0.3 (eslint-config-next peer <6.1), ESLint ~9.39.5 (React, import and accessibility plugin peers <10), OpenTelemetry API ~1.9.1 (SDK peer <1.10), and Lucide React ^0.577.0 (the 1.x release drops brand icons imported by existing marketing pages). Next.js retains Webpack for the existing MDX/bundle-analyzer config. Bind to `localhost` in development to avoid the Next.js / next-intl locale rewrite loop when using `127.0.0.1` as the hostname ([Next.js issue #94745](https://github.com/vercel/next.js/issues/94745)).
