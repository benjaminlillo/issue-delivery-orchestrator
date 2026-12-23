# Issue Delivery Orchestrator

A Codex and Claude Code plugin for taking a Linear issue through specification, ticket slicing, implementation,
focused validation, manual UI review, pull request creation, and automated review convergence.

Grill extracts the applicable architectural constraints from repository instructions, accepted
ADRs, context maps, and domain documentation into the approved spec. Refactor begins with a
conformance gate against that contract, repairing branch-caused violations and pausing for a user
decision when the spec or sources conflict.

The default `full` delivery target runs that complete flow. An explicit `manual-runtime` target
stops after implementation, refactor, and target-branch integration so the user can review the UI
and prepare the PR manually. Both targets finish by stopping the runtime used during work or
Computer Use, replacing it with a fresh isolated Local Runtime, restarting the required apps, and
leaving their healthy URLs available for user testing.

The plugin is self-contained: its orchestration engine and workflow skills live in this repository.
It supports six fixed workspace modes:

- `codex`: work in a Codex app worktree and review UI through the in-app Browser, with headless
  Playwright assistance limited to demonstrated `file-upload` or `hover` capability gaps.
- `superset`: adopt a Superset worktree and review UI headlessly through the target repository's
  Playwright and the machine's Chrome, without opening windows.
- `vanilla`: adopt any user-prepared checkout or worktree from Codex CLI, without depending on a
  workspace host, and review UI the same way as `superset`.
- `conductor-cloud`: adopt the workspace created by Conductor Cloud and review UI headlessly through
  the target repository's existing Playwright installation and the workspace's system Chrome.
- `t3-runner`: adopt the thread worktree that T3 Code created on a remote T3 Code runner and review
  UI headlessly through the target repository's Playwright and the runner's system Chrome. The
  runner has no desktop; users reach the runtime through the runner's authenticated preview gate.
- `paseo-runner`: the same as `t3-runner` for a workspace that Paseo created on a remote Paseo
  runner, detected from `PASEO_RUNNER=1`.

The orchestrator never creates a worktree. Start the session in a worktree prepared by Codex,
Superset, Conductor Cloud, T3 Code, Paseo, or the user's normal Git tooling. Unless the prompt explicitly requests
another source, prepare it from `development`. Vanilla users must run the repository's local setup
before starting the loop. A new run cleans tracked changes and untracked, non-ignored files before
adoption while preserving ignored `.env`, dependency, and runtime files. Existing runs are never
cleaned when resumed.

New runs use `development` as their base branch and `test` as their pull-request target. A different
base or target must be explicitly requested and is then persisted for the whole run; GitHub's
default branch is never used implicitly.

New pull requests are created ready for review, never as drafts, without a review label or
reviewer. A reused draft PR is marked ready by `ensure-pr`. The reviewer is requested only when the
user asks, through `request-review`.

When the review bot's check fails on the current HEAD, `wait-review` asks for another attempt, up to
three times per HEAD. The profile's `review.failedReviewRetry` sets the check, the command for each
failure and the limit; without it, nothing is requested.

## Included skills

- `$issue-delivery-orchestrator`
- `$issue-delivery-grill`
- `$issue-delivery-spec-publisher`
- `$issue-delivery-ticket-publisher`
- `$issue-delivery-implement`
- `$issue-delivery-blocker-triage`
- `$issue-delivery-browser-review`
- `$issue-delivery-playwright-review`
- `$linear-local`

The Browser skill, Figma connector, GitHub CLI, Playwright, and the target repository's
runtime commands remain environment capabilities. Linear publication uses only the bundled
`$linear-local` skill and `codex-linear` CLI. The orchestrator checks capabilities only when the
selected flow needs them. Playwright must already exist in the target repository for UI review
outside Codex mode, and for Codex Browser capability gaps; the plugin does not install or add it to
product code.

## Install

### Prerequisites

- Codex CLI or Claude Code with plugin support. Only one of them is needed; runs behave the same in
  both, except `codex` mode, which needs the Codex app. When launching a run in a new Conductor
  session, use whichever agent has credentials and fall back to the other if Conductor rejects one.
- Git and GitHub CLI (`gh`) authenticated with access to this private repository.
- Python 3.9 or newer.
- Node.js with Corepack/pnpm for the bundled test command and the default TurboShop runtime profile.
- For Superset or Vanilla full delivery, Google Chrome on the machine and Playwright already present
  in the target repository.
- For Conductor Cloud full delivery, Google Chrome in the workspace and Playwright already present
  in the target repository. The plugin does not install either into product code.
- For T3 Code runner full delivery, the same Chrome and Playwright requirements, plus a runner image
  that exports `T3_RUNNER=1` and provides the `preview-link` command for the preview gate. A Paseo
  runner needs the same, exporting `PASEO_RUNNER=1`, `PASEO_PREVIEW_REGISTRY` and
  `PASEO_PREVIEW_PORTS`.
- macOS `sips`, ImageMagick, or ffmpeg when a reviewer returns JPEG bytes under a `.png` filename.
- A personal Linear API key exposed as `LINEAR_API_KEY`. Linear publication fails closed if the
  variable is unavailable or the key's user or workspace does not match the expected ones.

If HTTPS Git credentials are not already configured:

```bash
gh auth login
gh auth setup-git
```

### Install with Codex CLI

Add this repository as a marketplace and install the plugin from it:

```bash
codex plugin marketplace add benjaminlillo/issue-delivery-orchestrator --ref main
codex plugin add issue-delivery-orchestrator@issue-delivery-orchestrator
```

Confirm that Codex can see the installed entry:

```bash
codex plugin list
```

Then start a **new** Codex CLI session so its bundled skills are loaded:

```bash
codex
```

Inside Codex, run `/plugins` to inspect the installation and make sure
`issue-delivery-orchestrator` is enabled. The plugin is then available as
`$issue-delivery-orchestrator`.

### Install in the Codex desktop app

Run the marketplace command above once, restart the desktop app, select **Codex**, and open
**Plugins**. Choose the **Issue Delivery Orchestrator** marketplace, install the plugin with the
plus button, and start a new chat. Local and repository marketplaces are supported in Codex and
the ChatGPT desktop app, but not in the IDE extension.

### Install with Claude Code

The same repository is also a Claude Code marketplace:

```bash
claude plugin marketplace add benjaminlillo/issue-delivery-orchestrator
claude plugin install issue-delivery-orchestrator@issue-delivery-orchestrator --scope user
claude plugin list
```

Start a new Claude Code session. Skills are namespaced, for example
`/issue-delivery-orchestrator:issue-delivery-orchestrator`. Local Review and per-stage models use
Claude's `Agent` tool (`sonnet`, `opus`, `haiku`, or `fable`); token usage is read from
Claude Code's session logs, including subagents. To update, run `claude plugin marketplace update
issue-delivery-orchestrator` and `claude plugin update
issue-delivery-orchestrator@issue-delivery-orchestrator`.

### Update

Refresh the Git marketplace snapshot and reinstall the current plugin version:

```bash
codex plugin marketplace upgrade issue-delivery-orchestrator
codex plugin add issue-delivery-orchestrator@issue-delivery-orchestrator
```

Start a new CLI session or desktop chat after updating. Published plugin changes should increment
the version in `.codex-plugin/plugin.json` and `.claude-plugin/plugin.json` so neither client
reuses an older cached bundle.

These steps follow the official
[Codex plugin packaging](https://developers.openai.com/plugins/build/plugins) and
[plugin usage](https://learn.chatgpt.com/docs/plugins) guidance.

## Change diagrams in the spec

Every spec has a `Change Diagrams` section: components when code changes, architecture when pieces
are added or infrastructure changes, and entity relationship when database models change. Each
shows the current state with the changes colored and then the new state. Grill writes them in
Mermaid, renders them with `skills/issue-delivery-grill/scripts/render-diagram.mjs` (fixed theme,
title and color legend), uploads the PNGs with `codex-linear file upload` and keeps the Mermaid
source folded under the images. See
[change diagrams](skills/issue-delivery-grill/references/change-diagrams.md).

## Mobile apps on Conductor Cloud

Conductor sandboxes are Linux without KVM: they cannot run an Android emulator or compile iOS. Runs
build and test Android locally. For iOS they may launch a capped number of EAS simulator builds just
to check that it compiles (5 per run unless the spec sets another cap), after running everything the
sandbox can. The final UI review and demo run once per platform in the app's EAS workflows: a
temporary `cloudflared` tunnel exposes the run's backend, Maestro runs on an EAS emulator or
simulator with `record_screen`, and the run resets the local database between platforms. Needs
`EXPO_TOKEN`. At most three final-review runs per platform. See
[mobile EAS review](skills/issue-delivery-orchestrator/references/mobile-eas-review.md).

## UI prototype in Grill

When a change has UI stories, Grill builds a cheap HTML mock in the run directory that copies the
real components and compiles the app's own Tailwind styles. On Conductor Cloud, `prototype-open`
serves it at the workspace's preview URL, which the user opens in their own browser, and they
iterate on it without a runtime or app start. `--desktop` shows it on the workspace desktop
instead. On a T3 Code or Paseo runner, `prototype-open` registers it with the runner's preview gate and
returns a one-time link that opens it directly, phone included. Once approved, `prototype-approve` publishes its screenshots to the Linear issue under
"Prototipo aprobado"; they become the `Prototype` source of the design criteria, a visual reference
for Implement and the baseline for the final UI review. Say "sin prototipo" to skip it; autonomous
runs skip it. See [prototype](skills/issue-delivery-orchestrator/references/prototype.md).

## Fewer questions after Grill

Grill walks through the implementation of every story before finalizing and settles the questions
an implementer would ask, recording them in the spec's `Pre-resolved questions` table. After Grill,
every stage follows a shared [decision policy](skills/issue-delivery-orchestrator/references/decision-policy.md):
deduce the answer from the spec, repository rules and similar flows in the app, and pause only for
contradictions that would cause real defects, undetermined user-visible choices or high-risk
irreversible changes. Each decision taken without the user goes to the run's `decisions.md`, and
the final message lists them under "Decisiones tomadas sin tu aprobación".

## Autonomous mode

For small, direct issues, ask for "modo autónomo" to create the run with `--autonomy autonomous`.
The run never waits for the user: Grill answers its own questions with the most conservative option,
spec and tickets are approved and published once they pass validation, and every finding or blocker
is decided by the agent that evaluates it. The engine rejects `block --decision` and grants up to
two extra repair blocks on its own. Each decision is recorded in the run's `decisions.md`. See
[autonomous mode](skills/issue-delivery-orchestrator/references/autonomous-mode.md).

## Questions to the PM

A run dispatched by a PM agent in `conductor-cloud` carries a `Canal del PM` line that names its
supervisor, a session in the run's own workspace that decides for the PM. The run then never waits for
the user: every question, approval or `--decision` goes to the supervisor with
`conductor message create`, never to another workspace, and the run keeps
working on what does not depend on the answer. Replies starting with `Respuesta del PM` count as user
decisions. Merging, marking the PR ready, irreversible production actions and scope changes still
need a `Decisión del usuario` that the PM relays. The run also tells the supervisor when it opens its PR and when it ends. See
[PM channel](skills/issue-delivery-orchestrator/references/pm-channel.md).

## Spec and prototype approved before the run

The user can approve the spec, the tickets and the UI prototype before starting a run, for example
with a PM agent. The approval is a comment on the issue carrying the hash that
`codex-linear issue spec-approval` computes over both canonical blocks, plus a `Prototipo:` line.
If the hash still matches, any run validates the spec, adopts the approved prototype screenshots from
the issue with `prototype-adopt`, and starts Implement without asking. A PM works on the prototype
outside a run with `prototype-open --draft` and `prototype-approve --draft`. See
[pre-approved spec](skills/issue-delivery-orchestrator/references/pre-approved-spec.md).

## Blast radius

At the end of a full run, after `lessons-learned`, `blast-radius` scores it as `alto`, `medio` or `bajo` and posts
the result as the PR's last comment, replacing the previous one from the same run. The engine
detects migrations, changed shared-library code used by several products (following the touched
declarations to the exported names apps import), size, touched apps, tests and SKIPs; the
agent judges the profile's `judgedTriggers` (money, permissions and published mobile contracts in
TurboShop) with `file:line` evidence. Any trigger means `alto`. It reports risk only and never suggests asking for a
review or merging, which the user decides. Rules live in the profile's `blastRadius`. See
[blast radius](skills/issue-delivery-orchestrator/references/blast-radius.md).

## Repository rules

Every stage applies the target repository's rule layers as its root `AGENTS.md` defines them. In
TurboShop that is `AGENTS.md`, `CODING_STANDARDS.md`, the matching `docs/rules/` files and the
`AGENTS.md` of each touched app. Cards in `docs/lessons/` are never treated as rules. Local Review
runs the repository's `review-pr` skill against `REVIEW.md`, and repairs are re-reviewed before
each push. Commits follow `docs/rules/git.md`. During a run the agent only records lesson signals
and runs `lessons-learned` right after the final handoff, without waiting for the user. The bots
review that push, so the run waits one more review round and passes `review-gate` on it;
`blast-radius` refuses to run until it has. When the
user asks for a review, it resolves conflicts with the target through the repair flow, and
`request-review` adds the profile's `review.readyLabel` (`ASSIGN_REVIEWER` in TurboShop), then waits
up to five minutes for the workflow triggered by that label to request a reviewer.
Commits that only add `docs/lessons/` cards do not invalidate the handoff. See
[repository rules](skills/issue-delivery-orchestrator/references/repo-rules.md).

## Configure

Create the per-user configuration file:

```text
~/.config/issue-delivery-orchestrator/.env
```

At minimum, configure:

```dotenv
LINEAR_API_KEY=lin_api_...
LINEAR_EXPECTED_EMAIL=you@example.com
# Optional: the workspace slug from linear.app/<workspace>/...
LINEAR_EXPECTED_WORKSPACE=your-workspace
GITHUB_EXPECTED_LOGIN=your-github-login
ISSUE_DELIVERY_REPOSITORY=/absolute/path/to/repository
```

New runs first detect Conductor Cloud from its official `CONDUCTOR_IS_LOCAL=0`,
`CONDUCTOR_API_URL`, and matching `CONDUCTOR_WORKSPACE_PATH`/`CONDUCTOR_ROOT_PATH` variables, then
a T3 Code or Paseo runner from `T3_RUNNER=1` or `PASEO_RUNNER=1`. They otherwise detect mode from `SUPERSET_WORKSPACE_PATH`, configured worktree roots, or unambiguous
path components such as `.codex` and `superset-worktrees`. Configure custom roots when
your tools use paths without those markers. Separate multiple roots with the operating system path
separator (`:` on macOS/Linux and `;` on Windows):

```dotenv
ISSUE_DELIVERY_CODEX_WORKTREE_ROOTS=/absolute/path/to/codex/worktrees
ISSUE_DELIVERY_SUPERSET_WORKTREE_ROOTS=/absolute/path/to/superset/worktrees
```

An explicit mode always overrides detection. If no Codex, Superset, Conductor Cloud, T3 Code runner, or Paseo runner signal matches, the loop
selects Vanilla with `modeSource: vanilla-fallback`. A fallback Vanilla run requires a clean
checkout and blocks before discarding local changes; selecting `modo vanilla` explicitly retains
the normal new-run cleanup contract. An inferred `t3-runner` or `paseo-runner` run follows the same
clean-checkout rule; selecting the mode explicitly authorizes the cleanup. Contradictory workspace signals still require an explicit
choice.

The `.env` is user-owned and must not be committed. Restrict it to the current user:

```bash
chmod 600 ~/.config/issue-delivery-orchestrator/.env
```

Both the deterministic engine and bundled `codex-linear` command consume `LINEAR_API_KEY` only
from their process environment. Locally, they load the personal file above into that environment;
they do not search the product repository or worktree for credentials. In a sandbox, CI runner, or
hosted environment such as Vercel or Conductor Cloud, inject `LINEAR_API_KEY`,
`LINEAR_EXPECTED_EMAIL` and optionally `LINEAR_EXPECTED_WORKSPACE` with that
platform's secret/environment configuration instead of creating a file. Existing `gh`
authentication is used for GitHub, and its login must match `GITHUB_EXPECTED_LOGIN`.

Before every Linear operation, the engine and `codex-linear` check that the key's user has
`LINEAR_EXPECTED_EMAIL` and, when `LINEAR_EXPECTED_WORKSPACE` is set, that it belongs to that
workspace. Nothing is pinned on disk: switching keys or workspaces only requires updating these
variables. Verify the configuration with:

```bash
PATH="<installed-plugin-root>/bin:$PATH" codex-linear doctor
```

The plugin bundles both `$linear-local` and the CLI fallback under `bin/codex-linear`; no manual
edit inside the Codex plugin cache is required. The agent never reads, prints, or passes the token
as a command argument. During a run, publication stops explicitly if the skill, command,
credential, or expected identity is unavailable or does not match. It never falls back to Linear MCP, a connector,
direct agent-side API calls, or browser automation.

From a clone of this repository, inspect the effective non-secret configuration:

```bash
python3 scripts/issue-delivery config
```

The default profile is [`profiles/turboshop.json`](profiles/turboshop.json). Point
`ISSUE_DELIVERY_PROFILE` at another JSON profile to adapt Local Runtime commands, review bots,
evidence branch, and Linear markers without changing the engine. New-run base and PR target are
selected from the prompt through `--base` and `--target`, with `development` and `test` as defaults.

Remote review observations do not consume a fixed round limit. The profile's
`review.repairBatchSize` controls how many distinct pushed FIX revisions are authorized at once
(five for TurboShop). When that budget is exhausted and valid automated blockers remain, the run
pauses for explicit user approval. Approval adds another equal-sized block and resumes the same
worktree, branch, PR, and run; repeated waits or checks on the same SHA do not consume repairs.

Profiles can declare multiple general-comment blocker authors with `review.blockerBots`; matching
is case-insensitive and accepts GitHub App logins such as `x100-production[bot]`. The legacy
singular `review.blockerBot` remains supported for existing profiles.

## Start a run

Open a new Codex session in the intended product worktree and invoke
`$issue-delivery-orchestrator` with a Linear issue. For a host-independent CLI run, start Codex CLI
in the prepared checkout; Vanilla will be selected automatically when no Codex, Superset, or
Conductor Cloud signal exists. The skill immediately states the chosen mode, decision source,
reviewer, and worktree in the chat, then preserves that mode for the complete run.

The deterministic engine can also be inspected directly:

```bash
python3 scripts/issue-delivery --help
```

To request the manual review handoff when starting a new run:

```bash
python3 scripts/issue-delivery TS-123 --worktree /absolute/product/worktree \
  --handoff manual-runtime
```

The equivalent full-delivery routing is explicit and defaults to:

```bash
python3 scripts/issue-delivery TS-123 --worktree /absolute/product/worktree \
  --base development --target test
```

The conversational skill first stops all registered runtime processes, cleans the previous runtime
resources, and creates a new Local Runtime. It starts only the required apps on that fresh runtime,
then records their healthy URLs, ports, exact commit, optional logs, and cleanup command in
`validation/final-runtime-handoff.json`. The run finishes as `awaiting_manual_review`; Computer
Use, screenshots, PR creation, pushes, and review convergence are deliberately not performed, and
only the fresh runtime processes remain active.

The default `full` flow performs the same reset and health-checked handoff after Computer Use, PR
creation, and remote review convergence. It reaches `completed_preserved` only after the fresh
runtime is ready. The reset does not repeat Computer Use because it preserves the already reviewed
commit; it only removes runtime/cache state before the user's own test.

After a correction, `resume` preserves this target and requires another fresh runtime receipt. To
continue the same run through automatic UI review and PR convergence instead, use:

```bash
python3 scripts/issue-delivery TS-123 resume --full-delivery
```

All run memory, receipts, logs, screenshots, and browser profiles are written under the ignored
runtime directory inside the adopted worktree. Product commits contain only product changes.

Final UI evidence uses deterministic numbered callouts to highlight the changed or relevant
regions. The annotated PNG is shown in Linear and GitHub while the untouched original remains
available through an audit link. Global changes can explicitly omit a localized callout.

In Codex mode, Browser remains the primary reviewer. If Browser demonstrably cannot operate a real
file input or activate a required CSS hover state, only the affected story may use the target
repository's existing Playwright installation in headless mode. Upload assistance drives the real
file input; hover assistance uses the real pointer path, verifies `:hover`, captures the accepted
state, moves away, and checks adjacent persistent state.

Scripts, fixtures, screenshots, and receipts stay inside the ignored run directory and remain tied
to the same commit and Local Runtime. The evidence gate rejects unsupported kinds, missing primary
attempts, altered artifacts, or stale receipts. Version 0.3 `uploadAssistance` and version 0.4
Codex Browser receipts remain readable for preserved runs.

In every mode except Codex, Playwright with system Chrome is the primary reviewer for complete
stories, including uploads and hover. It interacts with the real UI, saves traces and final PNGs
under the ignored run directory, and requires visual inspection of those PNGs before PASS. Browser
Preview and Agentation remain optional human feedback surfaces: they are not counted as automatic
verification and require no overlay or dependency in the product. Feedback sent back to the agent
starts a normal `REPAIR-<n>` cycle and invalidates the affected evidence.

## Development

```bash
corepack pnpm test
```

The project requires Python 3.9+ and has no runtime Python package dependencies.

### Modelos opcionales por etapa

Elegir modelos al iniciar el run con flags repetibles, antes de cualquier subcomando:

```bash
python3 scripts/issue-delivery TS-123 --worktree /ruta/worktree \
  --stage-model grill=gpt-6-astra --stage-model implement=gpt-6-sol \
  --stage-model local-review=gpt-6-astra
```

Son IDs de ejemplo; deben estar disponibles en la herramienta nativa del entorno. En Claude Code
usar `sonnet`, `opus`, `haiku` o `fable`; el CLI rechaza otros valores. Las etapas
sin selección heredan el modelo de la sesión principal. Implement (un worker por ticket o
reparación), los carriles y el verificador de `review-pr` y la revisión UI (salvo Codex Browser) corren siempre en subagentes
nativos sin historial, con un paquete explícito de contexto; la revisión UI recibe sólo historias,
criterios y runtime, como una prueba de caja negra. Un override delega también las demás etapas.
El principal conserva las aprobaciones y los comandos del motor. El reporte final desglosa el
consumo de tokens por etapa, separando principal y subagentes.

Antes del handoff final, el agente precarga con sesión las páginas relevantes del runtime
(Playwright headless), para que no haya que esperar la compilación de cada página al probarla.
El recibo final lista las páginas precargadas y las que fallaron.

Los runtimes de revisión y entrega se levantan sólo con el comando de servicios del perfil, que usa
el entorno de desarrollo del repositorio; el handoff bloquea servicios que no corran registrados por
el Local Runtime y exige un login exitoso por la URL que usará el usuario. Si Conductor duerme el
workspace y detiene los procesos, `runtime-restore` vuelve a levantar el mismo runtime y servicios.

El Grill acuerda también el resultado práctico para el usuario y su diseño, y los registra en la
sección `User Experience Acceptance` del spec (`UX-NNN` y `UXD-NNN`). Sin Figma ni otro diseño
entregado, el diseño debe ser consistente con la estética de la app y con los componentes hermanos
de la página. Estos criterios son requisitos de aprobación: los tickets los cubren, la revisión
local los contrasta con el código y el checkpoint de revisión UI se bloquea hasta verificarlos
todos como `PASS`.

Al final de cada run, después de precargar el runtime definitivo, el agente graba una demo si
hay tickets revisables por UI (incluidos cambios de comportamiento sin cambios de diseño). Sin
impacto visible ni comportamiento revisable por UI, la omite con motivo. Aplica también a
`manual-runtime`: la demo no sustituye la revisión ni aprueba historias.

El agente elige herramienta, formato y alojamiento, y entrega el video sólo en la sesión. No se
publica automáticamente en Linear ni en la PR. `runtime-handoff` exige `demoVideo`, ligado al SHA
y runtime finales, con archivos locales y enlaces elegidos por el agente; informa cualquier fallo
de grabación. Ver [el contrato de demo](skills/issue-delivery-orchestrator/references/demo-video.md).
La publicación de videos de manifiestos antiguos se conserva por compatibilidad.

En Conductor Cloud, el handoff prepara y ensaya en headless un recorrido que inicia sesión y llega
al punto donde se ve el cambio o empieza el flujo nuevo. El run no depende del escritorio y termina
de forma autónoma. Después, abre el escritorio del workspace desde la app de Conductor y pide que
se prepare la app allí: el agente abre Chrome y reproduce el recorrido en segundos sobre el runtime
ya precargado, para probar sin reenviar puertos. Ver [la app en el escritorio](skills/issue-delivery-orchestrator/references/desktop-browser.md).

En los runners de T3 Code y Paseo no hay escritorio. El handoff termina con un link de `preview-link` que
abre la app del runtime a través del gate del runner (también desde el celular). Los prototipos del
Grill se comparten igual: `prototype-open` los registra en el gate y devuelve un link directo. Ver [el modo t3-runner](skills/issue-delivery-orchestrator/references/t3-runner.md) y [el modo paseo-runner](skills/issue-delivery-orchestrator/references/paseo-runner.md).

Para cambiar futuras invocaciones del mismo run:

```bash
python3 scripts/issue-delivery TS-123 --stage-model implement=inherit stage-models
python3 scripts/issue-delivery TS-123 stage-plan --phase implement
```

La configuración se persiste al reanudar y no modifica modelos de bots externos ni configura
razonamiento. Si el entorno no puede aplicar el modelo o las herramientas de una etapa, el loop
se bloquea sin sustituirlos silenciosamente. Ver el [contrato de ejecución](skills/issue-delivery-orchestrator/references/stage-models.md).
