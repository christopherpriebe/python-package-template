# Roadmap

Where this template stands and what could come next. Nothing here is a
commitment unless it is under "Decided".

## Direction and decisions

The owner's calls, newest first. Agents read this section before planning:
build what is decided, never reopen what is settled, and put anything that
needs the owner's OK under "Waiting for the owner" instead of building it.
The owner edits this section. Agents change it only to record a call the
owner made in conversation, to move an item to "Decided and built" when it
lands, and to add to "Waiting for the owner".

### Decided, being built

Nothing at the moment.

### Decided and built

- **Unreviewed work has Claude as its author (2026-12-07).** The AI
  disclosure already said so, but only `/autopilot` did it: `/marathon`
  committed under the owner's name with a co-author trailer, so a whole
  unattended run read as the owner's work. `CLAUDE.md` now ties authorship
  to review: work the user reviews in the session keeps their identity and
  the trailer, and every `/marathon` commit and anything the user says they
  won't review uses `git commit --author="Claude <noreply@anthropic.com>"`,
  which the allowlist already covers.
- **The owner steers agents through `ROADMAP.md` (2026-12-07).** Every
  generated project ships `ROADMAP.md` with this same "Direction and
  decisions" section (`template/ROADMAP.md.jinja`). `CLAUDE.md` tells agents
  to read it before planning; `/plan` records the owner's calls there;
  `/marathon` builds the decided items before it looks for other work and
  skips what is settled; `/autopilot improve` never picks a settled item.
  Agents put anything that needs the owner's OK under "Waiting for the
  owner". Taken from Diurna, where it was first used.
- **The self-test's session names are right in the docs (2026-12-07).**
  `CLAUDE.md` and the `noxfile.py` docstring named `generated-pure` and
  `generated-rust`, which no longer exist; the sessions are
  `generated(variant='pure')`, `generated(variant='rust')` and
  `generated(variant='proprietary')`.

### Settled: not planned

- **No `dev` branch here (2026-12-07).** This repo keeps only `master`;
  each session's work lands on it as one squash-merged commit. Generated
  projects keep their own `main`/`dev` model.

### Waiting for the owner

- **Tag a release.** Generated projects pick up the ROADMAP change on
  `copier update` once `master` is tagged `v*` (and pushed).

## Known issues

None recorded.

## Ideas

None recorded.
