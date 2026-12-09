# Repository Engineering Guide

Keep this file short and high-signal. Never repeat rules already enforced by the formatter, linter, type checker, or boundary analyzer. When a rule written here recurs in review, promote it into a deterministic check and delete the line below.

## Canonical Verification Commands

Run the unified gate before every commit or pull request:

```sh
# Fast inner loop (affected files and tests)
<affected-command>

# Full pre-merge gate (mirrors CI)
<ready-command>

# Runtime verification against the real app (see docs/feature-map.md)
<driver-command>
```

## Architectural Boundaries

- **Dependency direction:** `<shared> <- <domain> <- <application> <- <adapters/ui>` (enforced by `<boundary-check-command>`).
- **Runtime isolation:** Never import across isolated runtime boundaries (even type-only imports); place shared contracts in `<shared-dir>`.
- **Nuanced primitives:** Keep low-level primitives (`<list-restricted-primitives>`) inside `<primitives-dir>`; feature code uses the safe wrappers.

## Engineering Standards

- **Types & schemas:** Parse untrusted inputs at boundaries into domain types; do not widen types or add suppression comments without a tracked reason.
- **Tests:** Prioritize behavior-facing integration, contract, snapshot, and property tests over mocked internal unit tests. Pin failing seeds permanently.
- **Comments & docs:** Avoid narrative comments and unsolicited markdown files. Use structured `invariant(<ref>):`, `workaround(<url>):`, or `external(<spec>):` comments only where a non-obvious invariant would otherwise break.
- **Ratchets:** Existing baseline files may only shrink; run `<ratchet-update-command>` only after reducing debt.

## On-Demand References

- Feature Map: `docs/feature-map.md`
- Architecture & statecharts: `docs/architecture/`
- Formal specifications (when present): `specs/`
- Engineering posture state: `.good-engineering/state.json`
