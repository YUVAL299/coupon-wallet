# Contributing

## Branches

`main` is always deployable and protected. All work happens on short-lived branches merged through pull requests:

- `feat/<topic>` new functionality
- `fix/<topic>` bug fixes
- `chore/<topic>` tooling, CI, dependencies
- `docs/<topic>` documentation

## Commits

[Conventional Commits](https://www.conventionalcommits.org/): `feat(bot): parse forwarded photos`, `fix(reminders): skip used coupons`. Keep commits small and focused.

## Pull requests

- One topic per PR, linked to its issue (`Closes #12`).
- Fill in the PR template.
- CI (lint, type check, tests, Docker build) must pass.
- Squash-merge into `main`.

## Releases

Tag `vMAJOR.MINOR.PATCH` (semantic versioning) on `main`.

## Secrets

Never commit tokens or keys. Use `.env` locally (git-ignored) and the host's secret settings in production. If a secret is ever committed, rotate it immediately.

## Design rules

- Every coupon belongs to one user; every repository method takes `user_id`.
- External systems (Telegram, LLM, database) sit behind abstract interfaces and are injected into services.
- All user-facing text is Hebrew and lives in the message catalogue, not in handlers.
