# Good Engineering Skill

Good Engineering is a skill for coding agents that detects a repository's current engineering posture, sets up deterministic guardrails across seven engineering pillars, and maintains them continuously as the codebase evolves.

Shipping quickly with coding agents without strong foundations tends to accumulate subtle defects, copied workarounds, bloated instruction files, and endless manual diff review. This skill flips that dynamic by pushing engineering judgment upward into deterministic, repository-owned code: type systems, clear module boundaries, custom lint rules with actionable remediation messages, automated testing and verification harnesses, fast unified local/CI gates, and shrink-only ratchets for legacy debt—leaving only irreducible judgment calls to minimal, eval-backed prose.

It is language-agnostic and stack-neutral. It adapts to TypeScript/JavaScript, Rust, Go, Python, Java/Kotlin, Swift, C/C++, and polyglot monorepos across web, desktop, mobile, backend/API, CLI, and library projects, using each repository's native toolchain instead of imposing proprietary products.

## The Determinism Ladder & Seven Pillars

Every `init`, `maintenance`, and `audit` run evaluates and hardens the repository across seven pillars, prioritizing cheaper, deterministic controls before probabilistic prose or manual review:

| Pillar | Core Goal | Representative Controls |
|---|---|---|
| **1. Codebase Shape** | Make the right thing the easy thing | Illegal states unrepresentable, branded/refined types, deep modules containing high-nuance footguns, explicit runtime/feature directory boundaries, AST codemods, comment & unsolicited-markdown discipline, module-size ratchets |
| **2. Static Analysis** | Catch problems before anything runs | Strict type checking & type-escape ratchets, custom lint rules with fix guidance, deterministic formatting, enforced import-boundary DAG (no cycles; no cross-runtime imports even for types), dead-code/unused-export detection, secret/license/doc-ref guards |
| **3. Testing** | Prove behavior on examples and beyond | Behavior-first integration & E2E suites over mocked unit tests, golden/snapshot tests, property-based testing & fuzzing (including UI property-based testing), model-based/differential/contract tests, targeted mutation testing, benchmarks |
| **4. Formal Methods** | Prove critical invariants on all inputs | Surgical TLA+/Quint/Alloy model checking for concurrent/distributed protocols, Lean/Kani/Dafny proofs or Z3/SMT checks for subtle algorithmic/policy kernels, user-facing statechart visualizations |
| **5. Runtime & Production** | Verify what actually happens when it runs | User-facing Feature Map + reusable Driver CLI + captured proof artifacts (screenshots, recordings, snapshots), runtime boundary assertions, deterministic simulation & record/replay, deploy/release/post-release verification (smoke, load/soak, canary, feature flags, observability, RUM) |
| **6. The Feedback Loop** | Make every check fast and usable | Single canonical local `ready` gate mirrored in CI, hermetic pinned toolchains & lockfiles, sandboxed execution, fast affected/incremental test loops with anti-flake randomization/repeats, evals for prompts/skills/rules |
| **7. Agent Judgment** | Reserve prose strictly for irreducible judgment | Concise, non-duplicative `AGENTS.md`, artifact-centric review + periodic spot-reading, and a repeatable promotion loop turning recurring review feedback into deterministic checks |

Controls that do not apply to a repository's surface or complexity (such as formal verification on a static site or canary deployments on a pure utility library) are recorded explicitly as `na` or `deferred` with a reason rather than installed as pointless ceremony.

## How It Works

The skill pairs concise, modular agent instructions (`skill/SKILL.md` + `skill/references/`) with a zero-dependency Python scanner and state manager (`skill/scripts/scanner.py`).

### Primary Modes

1. **`init` — Detect, Analyze, and Set Up**
   - Runs `scanner.py detect` to identify languages, package managers, monorepo tools, application surfaces, existing checks, and quantitative hygiene baselines (type escapes, oversized modules, comments, TODOs, root markdown clutter, agent prose length).
   - Classifies all 32 controls across the 7 pillars as `active`, `adopt-now`, `ratchet`, `deferred`, or `na`.
   - Presents a wave-ordered Setup Plan (Foundations → Verification & Testing → Advanced & Judgment), implements controls using native tools, installs shrink-only baselines for legacy debt so CI passes on day one, proves each new guardrail catches a deliberate fault, and stamps `.good-engineering/state.json` and `.good-engineering/REPORT.md`.

2. **`maintenance` — Re-Scan, Sweep, Promote, and Tighten**
   - Runs `scanner.py check-state` and `scanner.py diff-state` against `.good-engineering/state.json` and reviews commits and reverts since the last run.
   - Executes a 7-point sweep:
     1. Gate & CI parity and speed health
     2. Hygiene regression fixes and **shrink-only ratchet tightening** (locking in every reduction in debt)
     3. Codebase gardening sweep for spreading workarounds, stale migrations, and dead code (using AST codemods)
     4. **Prose-to-determinism promotion**: turning recurring review comments or `AGENTS.md` bullets into APIs, custom lint rules, boundary checks, or tests—and deleting the superseded prose
     5. Feature Map, Driver CLI, contract coverage, and statechart freshness
     6. Test flake checks (random order / repeats), seed pinning, mutation score, and benchmarks
     7. Graduating previously `deferred` controls once prerequisites are met
   - Re-runs the full local `ready` gate, updates `.good-engineering/state.json`, and appends an audit record to `.good-engineering/history.jsonl`.

### Focused Modes

- **`audit`** — Read-only 7-pillar scan, drift check, and prioritized gap report with zero file edits.
- **`promote`** — Turn one recurring bug class, review comment, or prose rule into a deterministic check (API redesign, custom lint rule with remediation message, boundary rule, or test), clean up existing occurrences, and delete the prose rule.
- **`verify-setup`** — Build or refresh the user-facing Feature Map (`docs/feature-map.md`) and reusable Driver CLI for self-driving runtime verification.
- **`pillar`** — Harden a single pillar or control (such as import boundaries, dead-code ratchets, mutation testing, or a TLA+/Quint model).

### What It Creates in a Target Repository

```text
<target-repo>/
  .good-engineering/
    state.json        machine-checked posture, control statuses, and shrink-only baselines
    history.jsonl     append-only audit log of init and maintenance runs
    REPORT.md         concise human summary: active gates, commands, baselines, deferred items
  docs/
    feature-map.md    (for runnable apps) user-facing feature map & proof criteria
  AGENTS.md           (optional / trimmed) minimal canonical commands & non-static invariants
  ...                 native configs (formatter, linter, custom rules, boundaries, CI, ready gate)
```

## Install

Clone the repository once:

```sh
git clone https://github.com/chrischabot/good-engineering-skill.git ~/Projects/good-engineering-skill
```

Then link its `skill` folder into the skills directory of each coding-agent host you use.

### Claude Code

```sh
mkdir -p ~/.claude/skills
ln -s ~/Projects/good-engineering-skill/skill ~/.claude/skills/good-engineering
```

Invoke with `/good-engineering`.

### Codex

```sh
mkdir -p ~/.agents/skills
ln -s ~/Projects/good-engineering-skill/skill ~/.agents/skills/good-engineering
```

Invoke with `$good-engineering`.

### Pi

```sh
mkdir -p ~/.pi/agent/skills
ln -s ~/Projects/good-engineering-skill/skill ~/.pi/agent/skills/good-engineering
```

Invoke with `/skill:good-engineering`.

### Cursor

```sh
mkdir -p ~/.cursor/skills
ln -s ~/Projects/good-engineering-skill/skill ~/.cursor/skills/good-engineering
```

Invoke `/good-engineering` or ask Agent to use the skill.

Cursor and Pi also read `~/.agents/skills`, and Cursor also reads `~/.claude/skills`, so a single link made for Codex or Claude Code may already serve them. Ensure each host sees only one copy.

### Updating

Every host links to the same clone, so one pull updates them all:

```sh
git -C ~/Projects/good-engineering-skill pull --ff-only
```

## Usage

### Initialize a repository

Run from the root of any new or existing repository:

```text
/good-engineering init
```

Or specify scope up front:

```text
/good-engineering init -- set up Wave 1 foundations (strict types, Biome, import boundaries, Knip, unified ready gate, and CI) with shrink-only baselines for legacy code, plus a Feature Map for the web app.
```

### Run periodic maintenance

After shipping features or accumulating PRs, run maintenance to catch drift, shrink ratchets, prune workarounds, and promote recurring review lessons:

```text
/good-engineering maintenance
```

```text
/good-engineering maintenance -- focus on shrinking type-escape and dead-code baselines, checking our Feature Map against new routes, and promoting rules from AGENTS.md into lint rules.
```

### Read-only audit

Inspect engineering posture without touching any files:

```text
/good-engineering audit this repository and give me a prioritized gap plan.
```

### Promote a recurring mistake into determinism

```text
/good-engineering promote: stop feature code from calling setTimeout directly; add a custom lint rule with a clear remediation message pointing to our scheduler helper, migrate existing call sites with a codemod, and remove the rule from AGENTS.md.
```

### Build runtime verification for an app

```text
/good-engineering verify-setup: create docs/feature-map.md and a reusable Playwright CLI driver so agents can boot the app, exercise key flows, and save screenshots.
```

### Direct CLI usage (deterministic scanner)

You or your CI pipeline can also invoke the bundled scanner directly:

```sh
python3 ~/Projects/good-engineering-skill/skill/scripts/scanner.py detect . --format md
python3 ~/Projects/good-engineering-skill/skill/scripts/scanner.py diff-state . --strict
python3 ~/Projects/good-engineering-skill/skill/scripts/scanner.py check-state .
```

`diff-state --strict` exits non-zero whenever any tracked baseline regresses or an active control disappears, making it easy to wire directly into CI. Once a repository has `.good-engineering/state.json`, `detect` shows detection merged with the statuses recorded there, so a control marked `na` with a reason no longer reads as missing; `--raw` shows detection alone.

## What It Depends On, and Its Limits

- **Zero external dependencies for the skill itself.** `skill/scripts/scanner.py` requires only the Python 3.8+ standard library, and CI runs its integration tests on a bare Python 3.8 to keep that true. Everything installed inside a target repository uses that repository's own language ecosystem.
- **Static heuristics vs semantic proof.** `scanner.py` gives fast, deterministic baseline counts and tool detection across languages using static inspection; the agent still reads project configs, runs native tools, and fault-tests each guardrail before marking it `active`.
- **No magic silver bullets.** Setting up strict rules without pruning legacy anti-patterns or running tests in CI will not improve quality by itself. Outer-loop automation (scheduled fix bots, auto-merge) is intentionally gated behind a verified inner loop.
- **No silent mutations.** The skill does not commit, push, publish, or overwrite unrelated code unless asked, and it refuses to silently raise shrink-only baselines in `update-state`.

## Development

This repository runs the skill on itself. `.good-engineering/state.json` records every control and its evidence or reason, and [`.good-engineering/REPORT.md`](.good-engineering/REPORT.md) lists the guardrails installed here, the command for each, and the deliberate fault each one was shown to catch. Run `python3 skill/scripts/scanner.py detect .` to see the current posture.

```text
good-engineering-skill/
  skill/                                       what users install
    SKILL.md                                   agent playbook and mode router
    agents/openai.yaml                         Codex / host UI metadata
    scripts/scanner.py                         entry point for the scanner and state manager
    scripts/goodeng/                           scanner package, layered cli > state, render > detect >
                                               controls > stack, hygiene > fsutil > catalog
    references/                                principles, pillar guides, ecosystem matrix, playbooks
    templates/                                 feature map, AGENTS.md snippet, ready gate, ratchet, state schema
  tests/
    integration/                               the scanner driven as a subprocess on fixture repositories
    goldens/                                   captured Markdown output the golden tests compare against
    property/                                  Hypothesis properties for the ratchet, merging and parsing
    contract/                                  checks that SKILL.md, README and the schema match the code
    lint/                                      fixtures for the custom stdlib-only rule
  scripts/ready.sh                             the one gate; CI runs the same script
  scripts/lint/stdlib_only.py                  custom rule: skill/ imports only the Python 3.8 standard library
  docs/feature-map.md                          the scanner's subcommands and the test that proves each
  .good-engineering/                           this repository's own state, history and report
```

The skill itself has nothing to build. Development tools are pinned in `uv.lock`:

```sh
uv sync
sh scripts/ready.sh
```

## License

[MIT](LICENSE).
