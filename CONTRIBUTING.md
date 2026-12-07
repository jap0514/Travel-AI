# Contributing

## Branch Strategy

Create short-lived branches from `main`:

- `feature/<scope>` for product capabilities.
- `fix/<scope>` for defects.
- `refactor/<scope>` for behavior-preserving code changes.
- `docs/<scope>` for documentation.
- `test/<scope>` for test coverage.

Use lower-case, hyphen-separated names, for example `feature/replanning-scope`.

## Commit Messages

Use Conventional Commits:

```text
feat(replanning): add affected-scope detection
fix(java): release Sentinel entry on failure
docs(repo): document local configuration
```

Keep each commit focused. Do not mix formatting-only churn with behavior changes.

## Pull Requests

A pull request should:

1. Explain the problem and the chosen approach.
2. List the affected components and configuration changes.
3. Include tests or explain why tests are not applicable.
4. Include screenshots for user-visible client changes.
5. Pass the local quality gate and CI.
6. Contain no secrets, runtime databases, build output, or private IDE files.

## Code And Configuration

- Preserve existing service boundaries unless an architecture decision justifies a change.
- Prefer environment variables and typed configuration over hardcoded values.
- Add comments only where the intent is not obvious from the code.
- Keep public API and database migrations backward compatible when possible.
- Update `.env.example`, README, and relevant documentation with configuration changes.
- Never log access tokens, passwords, API keys, full request credentials, or personal data.

## Definition Of Done

- The change is implemented and reviewed.
- Relevant tests pass.
- No new high-severity security or dependency issues are introduced.
- Documentation is updated.
- Operational impact and rollback considerations are documented for risky changes.
