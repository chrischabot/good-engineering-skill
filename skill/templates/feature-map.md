# Feature Map

A user-facing map of what this application does, how a user reaches each capability, and what concrete evidence proves it works. Keep this map synchronized with product routes, CLI commands, and API surfaces.

## Driver CLI Quick Reference

Replace `<driver>` with this repository's verification CLI (for example `./scripts/verify-app`).

```sh
# Start / connect to the running application
<driver> start

# Inspect current accessibility tree / UI state / output
<driver> snapshot

# Drive an interaction using user-facing labels (avoid brittle CSS/XPath selectors)
<driver> click --label "Settings"
<driver> fill --label "Search" --value "invoice"

# Capture reviewable proof
<driver> screenshot artifacts/proof.png
<driver> logs --errors-only
```

## Features

| ID | User-Facing Name & Aliases | How a User Reaches It | Preconditions / Seed | What Proves It Works |
|---|---|---|---|---|
| `auth.sign-in` | Sign in / Login | Navigate to `/login` or run `<app> login` | Seeded test account (`user@example.test`) | Authenticated session persisted; redirected to dashboard; zero console/server errors; `proof-login.png` |
| `settings.preferences` | Settings / Preferences panel | Sidebar → **Settings** (`aria-label="Settings"`) | Authenticated session | Preference change persists across full reload; `snapshot` shows updated state; `proof-settings.png` |
| `core.primary-flow` | *(Replace with primary user workflow)* | *(Exact route, button sequence, or CLI command)* | *(Fixture/seed state)* | *(Observable state change, DB/API side effect, snapshot/video/screenshot)* |

## Maintenance Rules

- Add a row whenever a new user-facing route, screen, CLI command, or public API capability ships.
- Delete rows immediately when features are removed.
- Prefer accessible names, ARIA roles, CLI flags, or public endpoints over internal implementation IDs.
