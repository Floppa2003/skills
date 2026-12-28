# Reusable skills

This repository is the canonical storage for reusable personal skills shared by
Codex and ChatGPT Web.

- Codex discovers `skills/*/SKILL.md` natively and follows its own local or
  project `AGENTS.md`.
- ChatGPT Web uses the generated [`CHATGPT.md`](CHATGPT.md) only as a routing
  manifest for the same skill files.

## Add or update a skill

For a GitHub-sourced skill, create a review branch and register it through the
managed updater so provenance, the reviewed source commit, and the canonical
tree hash stay synchronized:

```bash
git switch -c update/<skill-name>
python3 skill_updater/update_skills.py add \
  --name <skill-name> --repo <owner/repo> --path <path> --ref <ref>
```

For a locally authored skill, commit its directory and registry entry together.
After editing the skill, run the following command from the repository root
with `SKILL_NAME` set to its directory name. Copy the result into that entry's
`installed_hash` in `skill_updater/registry.json` and commit the registry
alongside the skill.

```bash
python3 - "${SKILL_NAME:?Set SKILL_NAME to the skill directory name}" <<'PYTHON'
import sys
from pathlib import Path
from skill_updater.update_skills import tree_hash

print(tree_hash(Path("skills") / sys.argv[1]))
PYTHON
```

Keep Codex-managed `.system` skills and generated dependencies out of the
repository. For both workflows, match the `SKILL.md` frontmatter `name` to
the directory name, then regenerate and validate the ChatGPT routing manifest.

```bash
python3 scripts/build_chatgpt_md.py
python3 scripts/build_chatgpt_md.py --check
python3 scripts/validate_repository.py
```

Commit the skill changes and regenerated `CHATGPT.md` together.

## Upstream updates and local deployment

`skill_updater/registry.json` records each original upstream, reviewed Codex
overlay, source commit, and canonical tree hash. The scheduled upstream workflow
updates a dedicated review branch and prints its compare URL; it never updates
`main` directly. Open and review the pull request from that URL. A complete
partial refresh can publish validated updates while preserving blocked skills;
the run remains failed and retains a diagnostic artifact naming the blockers.
Global failures or failed validation prevent publication.

Keep overlays limited to necessary compatibility and behavioral differences.
Preserve compatible upstream text; remove only provable redundancy, never
constraints or caveats. Keep normal patch context, verify replay against the
pinned upstream, and review conflicts instead of forcing patches through.

```bash
python3 skill_updater/update_skills.py refresh --check
python3 skill_updater/update_skills.py refresh --apply
python3 scripts/build_chatgpt_md.py
```

Run `refresh --apply` only from a dedicated review branch. The command refuses
to modify `main` or `master`.

### Runtime tools

The optional `runtime_tools` registry section tracks Git-pinned CLI dependencies
separately from native skills. Currently `ub-mode-tools` contains crapper, dryer
and mutator in one uv-managed Python 3.12 environment. Supporting packages are
fixed, not automatically upgraded.

The optional `release_tools` section pins Agent Desktop stable release tags,
source commits, asset sizes and SHA-256 digests for macOS/Linux targets. Refresh
reads release metadata only and refuses same-tag drift. Validation verifies the
archive and GitHub build attestation, then probes version and binary-owned
guides in disposable roots with service credentials removed. The first adoption
of an existing native installation compares its files to the verified archive.
Local receipts under `release-tools` track integrity separately from approved
versions; modified or foreign installations are preserved and reported.
Existing native files are backed up before any executable deployment probe,
including unchanged installs and first adoption. Read-only startup checks use
an isolated copy. Full embedded guides use the shared compatibility scanner:
actionable unavailable-runtime directives block validation; documentary matches
are recorded for review.

Refresh proposes new source commits without executing their code. Read-only CI
installs those exact commits in disposable uv roots and checks real coverage,
duplicate and mutation controls. Run the same validation locally with
`python3 skill_updater/update_skills.py validate-runtimes`.

Merged-main deployment uses the registered runtime adapter, detects source/entrypoint drift, probes the
result and restores the previous environment if installation, probing or skill
deployment fails. Its generated local receipts are deployment observations,
not another source of approved versions. An interrupted update is recovered
on the next authorized apply; checks never perform recovery. Keep local command
changes for review rather than forcing them through a deploy.

Managed commands hold a kernel writer lease even if their updater parent dies;
recovery waits for that lease before restoring files. Transaction tokens prevent
late commands from an older update from starting afterward. Audit checks the
actual isolated Python interpreter as well as package and command integrity.

The `agent-desktop-cli` skill is a local router, not a copied upstream manual.
It reads version-matched core/platform guidance from the installed CLI and keeps
native Computer Use preferred when available. No MCP server or OS permission
grant is enabled by installation or runtime validation. Native probes establish
version and guide availability, not general GUI correctness or permissions.

Tool execution is not guaranteed read-only: upstream coverage can install
dependencies in the inspected project. CI is not an OS-level sandbox; builds
execute the selected upstream code with service tokens removed from their
environment. Only install source revisions you are willing to trust.

After review and merge, deploy the canonical `main` state to Codex:

```bash
skill_updater/sync_and_deploy.sh
```
