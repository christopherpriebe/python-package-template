# Python package template

A Copier template for typed Python packages with optional Rust bindings. The
root of this repo is the template's own tooling; everything under `template/`
is Jinja source that Copier renders into a new project.

## Layout

- `copier.yml`: questions, defaults, validators. `python_max` is the newest
  CPython a generated project tests against.
- `template/`: the rendered project. Files ending in `.jinja` are rendered;
  everything else is copied verbatim. A file name wrapped in
  `{% if cond %}...{% endif %}` is omitted when the condition is false.
- `template/CLAUDE.md.jinja` and `template/.claude/`: the agent setup every
  generated project ships with. A change here reaches every project on its
  next `copier update`, so keep it general and keep it short.
- `noxfile.py`: the self-test. Renders both variants and runs their full nox
  suites; the `hooks` session tests the hook scripts in `tests/`.
- `README.md`: user-facing docs. Its "Layout of a generated project" and
  "Choices baked in" sections describe `template/`; update them in the same
  change as the template.
- `ROADMAP.md`: the owner's direction for this template. Read its
  "Direction and decisions" section before planning a change, and move an
  item to "Decided and built" when it lands.

## Branches

`master` is the only long-lived branch; there is no `dev`. Work happens on a
`dev-<slug>` branch cut from `master`, and a session's work, however long,
lands on `master` as one squash-merged commit (`git merge --squash`).
Nothing else is committed to `master` directly. Tag a released state `v*`
so projects can `copier update` to it. Pushing is the owner's.

## Testing changes

    uvx nox                        # every variant, every default session
    uvx nox -s "generated(variant='pure')"  # one variant: pure, rust or proprietary
    uvx nox -- -s lint typecheck   # pass a session selection through
    uvx nox -s hooks               # tests for template/.claude/hooks/

The self-test renders from `HEAD`, so the repo needs at least one commit;
uncommitted changes are included. To inspect a render by hand:

    uvx copier copy --defaults --vcs-ref=HEAD --data project_name=Check \
      --data author_name=A --data author_email=a@example.com \
      --data use_rust=true . /tmp/render

## Conventions

- Render-time logic is limited to `use_rust`, `license`, `github_owner`,
  `python_min`, and `crate_name`. Taste preferences are not Copier
  questions; they are edited in the generated files.
- GitHub Actions `${{ }}` expressions need `{% raw %}` blocks.
- Tool version floors live in `template/pyproject.toml.jinja` and
  `template/.pre-commit-config.yaml.jinja`, action versions in the release
  workflow. Bump deliberately and run the self-test.
- When a new CPython ships, bump `python_max` in `copier.yml` and the
  `python_min` choices list.
- Never patch a rendered project to fix a template bug; fix the template and
  re-render.
- Hook scripts under `template/.claude/hooks/` are copied verbatim and are
  linted and type-checked by the generated project's own gate. Their tests
  live in `tests/` at the root of this repo, so generated projects do not
  carry tests for template machinery.

## Why the agent setup is small

It follows the 2026 evidence rather than the maximal version:

- Context files do not improve task success and cost over 20% more
  inference (Gloaguen et al., arXiv 2602.11988; Khatri, arXiv 2607.27250).
  Agents do follow instructions in them, so `CLAUDE.md` holds commands and
  non-default conventions only, and never a repository overview.
- Instruction adherence decays within a session (McMillan, arXiv
  2605.10039). Hooks and a read-only reviewer enforce what prose cannot.
- A reporting channel for defective tests plus a no-hacking policy cut
  reward hacking from 23.6% to 5.3% across eight models (arXiv 2608.29460).
  Both are in `CLAUDE.md` and the agent briefs.
- Multi-agent pipelines rarely beat one strong agent (MAST, arXiv
  2503.13657). Subagents exist for isolation and verification, and for a
  cheaper implementation tier by the maintainer's choice.
- Unattended runs keep three things outside the agent: the gate (a clean
  clone, run by nox), delivery (nox pushes and opens the pull request; the
  agent is denied both), and the merge (a human). Agents left to grade
  themselves have passed tests with `return true` (StrongDM's software
  factory), and agent pull requests merge less often than human ones
  (AIDev studies, arXiv 2602.08915).

Grow the rules from failures that recur, not from speculation.
