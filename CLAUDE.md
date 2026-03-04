# CLAUDE.md — AI Assistant Guide for `summits_of_olympus`

This file provides context and working conventions for AI assistants (e.g., Claude Code) operating in this repository.

---

## Project Overview

**Repository:** `jamesfe/summits_of_olympus`
**Current state:** Initial / empty — no source files have been committed yet as of the creation of this document.

As the project grows, this file should be updated to reflect the actual codebase structure, tech stack, and workflows.

---

## Repository Structure

```
summits_of_olympus/
└── CLAUDE.md          # This file — AI assistant guide
```

This section should be updated as directories and source files are added.

---

## Git Workflow

### Branch naming

Feature and AI-generated branches follow this convention:

```
claude/<task-slug>-<session-id>
```

Example: `claude/claude-md-mmbazao3g6l5jgx2-ubP8Z`

- All AI-driven development work **must** be done on the designated `claude/` branch.
- Never push directly to `main` or any shared branch without explicit permission.

### Commit style

- Use concise, imperative commit messages (e.g., `Add CLAUDE.md with initial project guide`).
- Each logical change should be a separate commit.
- Do not amend published commits; create new ones instead.

### Push

Always push with tracking:

```bash
git push -u origin <branch-name>
```

If the push fails due to a network error, retry up to 4 times with exponential backoff (2s, 4s, 8s, 16s).

---

## Development Conventions

> These are placeholder conventions. Update this section when the tech stack, languages, and tooling are decided.

### Code style

- Follow the language-specific style guide for whatever languages are introduced.
- Prefer editing existing files over creating new ones.
- Avoid over-engineering: only implement what is directly requested.
- Do not add docstrings, comments, or type annotations to code you did not change.

### Testing

- Run the project's test suite before committing code changes.
- All tests must pass before pushing to a feature branch.
- Document how to run tests here once the test framework is established.

### Linting / formatting

- Document linter commands here once tooling is set up (e.g., `npm run lint`, `ruff check .`, `go vet ./...`).

---

## Instructions for AI Assistants

1. **Read before editing.** Always read a file before modifying it.
2. **Stay on the designated branch.** Work only on the `claude/` branch specified in your task context.
3. **Commit and push when done.** After completing implementation tasks, commit with a clear message and push with `git push -u origin <branch-name>`.
4. **Keep changes minimal.** Do not refactor, add comments, or clean up code beyond the scope of the task.
5. **Do not delete or overwrite in-progress work.** Investigate unexpected state before taking destructive actions.
6. **Security.** Never introduce command injection, XSS, SQL injection, or other common vulnerabilities.
7. **Update this file.** When significant structural or workflow changes are made to the repository, update `CLAUDE.md` to reflect them.

---

## Updating This File

Whenever any of the following change, update the relevant section above:

- Project/module structure
- Tech stack or language
- Test runner or linting tooling
- Branch/PR workflow
- CI/CD pipeline
