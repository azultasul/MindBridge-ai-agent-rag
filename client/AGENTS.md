# Repository Guidelines (Client)

## Project Structure & Module Organization
- `client/src/app/`: Next.js App Router entry (`layout.js`, `page.js`, `globals.css`).
- `client/src/components/`: UI components grouped by domain (`chat/`, `video/`).
- `client/src/hooks/`: data/agent hooks (`useChat`, `useVideoAnalysis`, `useSampleQuery`).
- `client/src/lib/`: API clients and shared utilities.
- `client/src/stores/`: state stores for analysis/chat.
- `client/src/assets` or `client/src/styles` (if present): extra static styling resources.

## Build, Test, and Development Commands
Run from `client/`.
- Install deps: `pnpm install`
- Dev server: `pnpm dev` (http://localhost:3000)
- Production build: `pnpm build`
- Production start: `pnpm start`
- Linting: `pnpm lint`

## Coding Style & Naming Conventions
- Indentation: 2 spaces; use ES modules.
- Components: `PascalCase` filenames and exports (e.g., `ChatWindow.js`).
- Hooks: `useSomething` naming and colocated in `client/src/hooks`.
- Stores: keep action names verb-based (`setX`, `resetX`) in `client/src/stores`.
- Prefer Tailwind utility classes in JSX; keep global CSS in `client/src/app/globals.css`.

## Testing Guidelines
- No formal test runner is configured yet.
- When adding tests, colocate with the target module or use a `__tests__/` folder, and document how to run them in this file.

## Development Tips
- Configure `.env` from `client/.env.example`.
- Required env: `NEXT_PUBLIC_API_BASE_URL` for API requests.
- For API calls, use helpers in `client/src/lib` rather than inline `fetch` where possible.

## Commit & Pull Request Guidelines
- Commit prefixes observed in history include `Add:` and `sample:`. Keep commits short and imperative.
- PRs should include a brief summary, linked issue (if any), and UI screenshots for visible changes.
