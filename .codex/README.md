# Codex Project Configuration

This directory holds repository-scoped Codex guidance for `NEXA`.

## Files

- `config.toml`
  Shared, non-secret Codex defaults that are safe to commit.
- `.gitignore`
  Prevents local Codex-only files from being committed accidentally.

## Project Config vs User Config

Put these in project config:

- shared, non-secret defaults that should apply to everyone in this repo
- repo-specific workflow guidance that does not depend on one machine
- commented placeholders for supported keys that the team may choose to enable later

Put these in user config (`%USERPROFILE%\\.codex\\config.toml`):

- model pinning unless the repository truly needs a fixed model
- reasoning-effort preferences unless the repository truly needs a fixed default
- sandbox preferences such as `[windows].sandbox`
- auth state, tokens, secrets, personal automation, and machine-specific paths

## Preferred Working Directory

Assume the repository root as the default working directory.

Then move into app-specific directories only when needed:

- `apps\\api` for FastAPI work
- `apps\\dashboard` for Streamlit work
- `apps\\worker` for worker work

## Safe Command Behavior

- Inspect before changing.
- Prefer read-only discovery commands first.
- Run the minimum state-changing commands needed for the task.
- Explain why before running a state-changing command.
- Avoid destructive commands unless explicitly required.
- After edits, verify in this order:
  1. import or lint sanity
  2. targeted tests
  3. startup check
  4. broader checks only if they add signal

## Paper-Trading-First Workflow

- Paper trading is the default operating mode for this repository.
- Do not enable live trading paths unless the task explicitly requires it.
- ML, backtesting, dashboard, and monitoring work should score, filter, simulate, or observe; they should not place live trades.
- Risk controls remain first-class even in paper mode.

## Repository Conventions

- Preserve current architecture unless there is a blocking reason to change it.
- Prefer backend correctness over UI polish.
- Keep modules small and testable; avoid god classes.
- Use typed API schemas for new routes.
- Use UTC internally for timestamps.
- Use `Decimal` where money precision matters.
- Keep strategy and risk reasoning structured and machine-readable.
- Update all direct consumers if an interface must change in the same task.
- Prefer Windows CMD-compatible run instructions first.

## Notes On `config.toml`

The project `config.toml` intentionally keeps only one active setting today:

- `personality = "pragmatic"`

Other keys are left as commented placeholders because they are known from the current local Codex config but should not be forced repo-wide yet.

If a future Codex release documents additional project-safe keys, add them here only after verifying they are supported.
