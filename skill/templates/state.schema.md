# Engineering State Schema (`.good-engineering/`)

Repositories initialized with `good-engineering` store lightweight state in `.good-engineering/` so subsequent maintenance runs can measure drift, enforce shrink-only ratchets, and track which controls are active, deferred, or not applicable.

## Files

- `.good-engineering/state.json` — Canonical machine-checked snapshot managed exclusively through `scanner.py`.
- `.good-engineering/history.jsonl` — Append-only audit log of `init` and `maintenance` runs.
- `.good-engineering/REPORT.md` — Human-readable summary of current posture, commands, baselines, and next steps.

## `state.json` Structure

```json
{
  "schema_version": 1,
  "initialized_at": "2026-01-15T10:00:00Z",
  "updated_at": "2026-02-01T14:30:00Z",
  "last_commit": "<git-sha>",
  "stack": {
    "languages": { "typescript": 84 },
    "package_managers": ["pnpm"],
    "monorepo_tools": ["js-workspaces"],
    "surfaces": ["web", "backend-api"],
    "ci_files": [".github/workflows/ci.yml"],
    "test_file_count": 28,
    "integration_e2e_file_count": 12,
    "snapshot_file_count": 4
  },
  "baselines": {
    "type_escape_total": 14,
    "oversized_module_count": 2,
    "todo_count": 6,
    "comment_lines": 180,
    "unsolicited_root_markdown_count": 0,
    "agent_prose_total_lines": 92
  },
  "controls": {
    "static.import-boundaries": {
      "pillar": "static_analysis",
      "title": "Enforced import-boundary / dependency graph",
      "status": "active",
      "evidence": "path:.dependency-cruiser.cjs",
      "reason": ""
    },
    "formal.model-checking": {
      "pillar": "formal_methods",
      "title": "Model checking (TLA+, Quint, Alloy)",
      "status": "na",
      "evidence": "",
      "reason": "Stateless CRUD web app with no distributed coordination or consensus logic."
    }
  }
}
```

## Control Status Values

- `active`: Installed, verified catching faults, and enforced in the local gate and CI.
- `ratcheted`: Enforced strictly on new code with a shrink-only baseline for pre-existing legacy debt.
- `deferred`: Valuable later once stated prerequisites are met (`reason` required).
- `na`: Genuinely inapplicable to this project's stack or surface (`reason` required).
- `missing`: Not yet configured or verified.

## Evidence Conventions

- Prefix local files with `path:<relative-path>` (e.g., `path:.dependency-cruiser.cjs`) so `scanner.py check-state` verifies the file still exists on every maintenance run.
- For script/command evidence, record the exact command (e.g., `cmd:pnpm run ready`).
