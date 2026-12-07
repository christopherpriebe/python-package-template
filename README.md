# Python package template

A [Copier](https://copier.readthedocs.io/) template for typed Python packages,
with optional Rust bindings.

- **uv** for environments, locking, building, and publishing
- **ruff** with a curated, strict rule set, including pydoclint (`DOC`)
- **ty** with every rule set to error
- **pytest** with pytest-xdist and pytest-cov
- **nox** for full local runs: lint, type check, tests on every supported
  Python, combined coverage, Rust checks, docs
- **Sphinx** docs with the Read the Docs theme, Google-style docstrings
- **pre-commit** hooks that run ruff and ty from `uv.lock`
- **Rust (optional)**: Cargo workspace with a pure-Rust core crate and a PyO3
  bindings crate, built by maturin as an abi3 wheel
- **Release workflow**: the only GitHub Actions workflow; builds and publishes to
  PyPI on a `v*` tag
- **Claude Code setup**: a short committed `CLAUDE.md`, path-scoped rules,
  model-tiered subagents, skills for plan/feature/fix-gate/release/marathon,
  a format-on-edit hook, a stop-gate hook, a usage-aware status line and
  guard for multi-hour runs, and a permission allowlist

## Create a project

```console
uvx copier copy --trust gh:<you>/<this-repo> my-project
```

`--trust` is not required today (the template runs no tasks), but is harmless.
Copier asks for the project name, author, license, minimum Python, and whether
to include Rust. Then:

```console
cd my-project
git init -b main
uv sync
uv run pre-commit install
uv run nox
git add -A && git commit -m "chore: scaffold from python-package-template"
git switch -c dev
```

`uv sync` runs before the first commit so the lock files are part of it; the
release workflow builds with `--locked`. `main` holds releases, `dev`
accumulates squash-merged feature pull requests, and features live on
`dev-<name>` branches cut from `dev`.

To skip retyping your name and email every time, put defaults in Copier's
settings file (`~/.config/copier/settings.yml` on Linux,
`~/Library/Application Support/copier/settings.yml` on macOS):

```yaml
defaults:
  author_name: Your Name
  author_email: you@example.com
  github_owner: your-github-user
```

## Update an existing project

Projects record the template version in `.copier-answers.yml`. After changing
the template, tag it (`git tag v1.1.0 && git push --tags`), then in a project:

```console
uvx copier update
```

Copier merges template changes with your edits and leaves conflicts marked.
Without tags it follows the newest commit instead.

In a project with the agent setup, `/update-template` does the same with an
agent: it runs the update on a branch, resolves conflicts (the template wins
for tooling, the project for its own code), runs the gate, and summarizes
what changed. If the template's history was rewritten and the recorded
commit is gone, it falls back to `copier recopy` and restores the project's
own files.

## Layout of a generated project

```text
.
├── pyproject.toml          # metadata, dependency groups, ruff, ty, pytest, coverage
├── noxfile.py              # lint, typecheck, tests, coverage, rust, docs, build, bump, ci, pr, autopilot
├── .pre-commit-config.yaml
├── .github/workflows/release.yml   # omitted for Proprietary
├── CLAUDE.md               # agent entry point: commands, definition of done, model tiers
├── ROADMAP.md              # the owner's direction for agents, known issues, ideas
├── .claude/
│   ├── settings.json       # permissions and hooks
│   ├── settings.autopilot.json   # extra denials for unattended runs
│   ├── rules/              # python, tests, dependencies, rust (Rust variant)
│   ├── agents/             # scout, implementer, reviewer
│   ├── skills/             # plan, feature, fix-gate, release, marathon, autopilot, update-template
│   ├── hooks/              # format, stop gate, status line, usage guard, role guard, marathon driver
│   └── workflows/          # feature-workflow.js
├── src/<package>/
│   ├── __init__.py
│   ├── _core.py            # pure Python variant
│   ├── _core.pyi           # Rust variant: stubs for the extension
│   └── py.typed
├── tests/
├── docs/                   # Sphinx: conf.py, index, api, development
├── Cargo.toml              # Rust variant: workspace, lints, pyo3
└── crates/
    ├── <crate>/            # pure Rust library
    └── <crate>-py/         # PyO3 bindings -> <package>._core
```

## Choices baked in

**Ruff rules.** Selected: `A ANN ARG ASYNC B BLE C4 D DTZ E EM ERA F FBT FLY
FURB G I ICN INP ISC LOG N PERF PGH PIE PL PT PTH PYI RET RSE RUF S SIM SLF
SLOT T10 T20 TID TRY UP W YTT`, plus pydoclint `DOC201 DOC202 DOC402 DOC403
DOC501 DOC502` (preview, opted in one rule at a time). Ignored: `D105` and
`D107` (no docstrings on dunder methods), `E501` (formatter's job), `FBT003`,
and `ISC001` (formatter conflict). Tests may use `assert`, magic numbers, and
skip docstrings. Not selected: `C90`, `TC`, `COM`, `Q`, `CPY`, `TD`, `FIX`,
`EXE`, `FA`, and framework rules (`AIR`, `DJ`, `FAST`, `NPY`, `PD`, `INT`).

**ty.** `all = "error"`, warnings fail the run, and `# type: ignore` is not
honored, so suppressions must be `# ty: ignore[rule]`. The `typecheck` nox
session runs ty once per supported Python version.

**pytest.** Native `[tool.pytest]` config with `strict = true`,
`--import-mode=importlib`, `-n auto --dist worksteal`, and warnings as errors.
Use `-n0` to run serially when debugging.

**Coverage.** Branch coverage, combined across Python versions, failing under
90%.

**Versioning.** Static version in `pyproject.toml`. `nox -s bump -- minor` runs
`uv version --bump` and, with Rust, updates the Cargo workspace version and
`Cargo.lock` to match. The release workflow refuses a tag that doesn't match.

**Rust.** Edition 2024, `clippy::pedantic` plus `unwrap_used`/`expect_used`/
`panic`/`todo` as warnings, `unsafe_code` denied, `missing_docs` warned;
clippy runs with `--deny=warnings`. PyO3 uses the `abi3-py3XX` feature for the
minimum Python, so each platform gets one wheel. `uv sync`/`uv run` rebuild
the extension when anything under `crates/` changes.

**Agents.** `CLAUDE.md` stays short and holds commands, the definition of done,
and a model-tier table (opus plans and reviews, sonnet implements, haiku reads;
never fable unless asked). Style rules live in `.claude/rules/` and load only
when a matching path is touched. A commit you review in the session carries a
`Co-Authored-By: Claude` trailer under your own identity; one you don't, such as
every `/marathon` step, has Claude as its author. Subagents pin a model and a tool set: the
reviewer cannot edit, the scout can only read, the implementer never touches
`tests/`. A defective test is reported, never edited. Hooks format every edited
file and refuse to end a turn while ruff, ty, or the tests fail. For
multi-hour work, `/marathon` keeps a run ledger and commits a checkpoint per
step; the status line records the subscription usage windows, a guard warns
at 80% and allows only checkpoint actions at 92%, and a stop hook keeps an
active run moving. Given a time budget ("work for the next 12 hours"), the
run records a deadline, checks up front that every step can build on the
machine and reports what is blocked, and when a batch of steps is done with
time left it plans the next batch from evidence (unfinished requests, the
roadmap, a reviewer audit); it stops early and says so when nothing worth
doing is left. The deadline is wall-clock and never a usage target: the run
still pauses at 80% and resumes after the window resets, as long as the
session stays open (`claude --bg` survives a closed terminal). Personal
overrides go in
`CLAUDE.local.md` and `.claude/settings.local.json`, both gitignored.

**Direction.** `ROADMAP.md` opens with "Direction and decisions", the
owner's calls in four lists: decided and being built, decided and built,
settled as not planned, and waiting for the owner. You steer agents by
editing it. `/plan` records the calls you make there, `/marathon` builds
what is decided before it looks for other work, and every agent leaves what
is settled alone and puts anything that needs your OK under "Waiting for
the owner" instead of building it.

**Unattended runs.** Everything runs locally; there is no remote CI.
`uv run nox -s autopilot -- <task>` starts a headless Claude run on one
task (a description, a plan file, `#<issue>`, `improve`, or
`resume <slug>`). It cannot ask, so it takes the conservative reading of an
open question and records it, or stops and writes why. Its commits carry
Claude as the only author, on a `dev-<slug>` branch, cannot edit the gate or the agent setup,
and cannot push or merge. When it finishes, the `pr` session runs the full
gate on a clean clone of the commit, pushes the branch, and opens a pull
request against `dev` whose description is written for someone reviewing the
feature rather than the code. Appended to it, read from git rather than
from the agent: every deleted or edited test, added skip, and gate file
change. Merging is always yours. `uv run nox -s ci -- <ref>` is the same
clean-clone gate on its own, for checking a branch before you merge it.
`AUTOPILOT_BUDGET_USD` caps a run's spend and `AUTOPILOT_MODEL` picks the
model (default `opus`). For continuous improvement, schedule
`uv run nox -s autopilot -- improve` with cron; it makes one small
improvement at a time and does nothing while the previous one is unmerged.

## Maintaining the template

- Bump `python_max` in `copier.yml` when a new CPython is released.
- Bump tool floors in `template/pyproject.toml.jinja` and action versions in
  the release workflow as needed.
- Run `uvx nox` here to render the pure, Rust, and Proprietary variants and
  run their full checks.
- `uvx nox -s hooks` runs the tests in `tests/` for the hook scripts under
  `template/.claude/hooks/`.
- The agent setup under `template/.claude/` reaches every project on
  `copier update`; keep it general, and grow rules from recurring failures
  rather than speculation.
- Branches differ from generated projects: this repo has only `master`.
  Work happens on `dev-<name>` branches cut from it, each session lands on
  `master` as one squash-merged commit, and released states are tagged
  `v*`.

## AI disclosure

Much of the code in this repository, including the template itself, is
written by AI coding agents working under my direction. I decide what gets
built and take full responsibility for all of it. Not every change is
reviewed line by line, and the git history says which ones were: a change I
reviewed is committed under my name with a `Co-Authored-By: Claude` trailer,
and a change made without that review has Claude as its only author. Every
change passes the same automated gate regardless of who wrote it, and any
defect is mine to fix. The same statement, in the third person, is rendered
into every project generated from this template.
