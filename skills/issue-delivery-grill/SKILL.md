---
name: issue-delivery-grill
description: Relentlessly interview the user and inspect the repository to refine a plan, issue, PRD, or feature proposal into an implementation-ready Issue Delivery Orchestrator spec with the canonical YAGNI, architecture, user-story, and risk-coverage format.
---

# Grill To Spec

In an autonomous run (`autonomy: autonomous` in `status`), follow [autonomous-mode.md](../issue-delivery-orchestrator/references/autonomous-mode.md) instead of asking or waiting for approval.

Write every message to the user, question, publication note and Linear comment in Spanish, even
though this skill is written in English. Code identifiers, commands and canonical headings stay as
they are.

## Own the spec, not its destination

Own the interview, repository research, decision quality, and final spec body. Do not create
implementation tickets; ticket slicing belongs to the ticket-planning workflow after the spec is
approved. Make clear that a published spec alone is not enough to start Issue Delivery
Orchestrator: the Linear issue also needs a non-empty canonical tickets block.

Return the canonical spec in the conversation unless the user explicitly requests a file or a Linear update. When the user requests publication to Linear, obtain the issue identifier or URL, finish and confirm the spec first, then invoke `issue-delivery-spec-publisher` to preserve the destination markers and unrelated issue content. Do not update an external issue silently.

## Build repository awareness

Apply the repository rule layers described in [repo-rules.md](../issue-delivery-orchestrator/references/repo-rules.md) before evaluating the proposal. Never treat `docs/lessons/` cards as rules. Resolve the repository root, then inspect the relevant context map, domain documentation, accepted ADRs, source task, owning code, schemas, routes, and existing tests. Record the exact repository-relative path of each architectural source that materially constrains the change.

Repository rules win over the spec, the tickets and the prototype. This covers every applicable layer, not only UI: architecture, transactions, migrations, permissions, audit, testing and the `REVIEW.md` checklist. When a request or a decision conflicts with a rule, tell the user which rule and recommend following it. Only the user can accept an exception. Record it as a row in `Pre-resolved questions` that names the rule and its file, what will be done instead, and `user decision` as its source.

Use repository exploration to answer factual questions instead of asking the user. Verify claims about current behavior and use canonical terminology from the code and documentation. Distinguish verified facts, user decisions, and inferences; never turn an inference into an agreed requirement.

Do not create missing documentation or instruction files. Do not implement product code while producing the spec.

## Run the interview

Interview the user until every decision that materially changes the `Now` implementation is resolved. Ask exactly one question at a time and wait for the answer. Include a recommended answer with every question.

For each question:

1. Explain the decision in concrete repository and user-flow terms.
2. State the evidence already found.
3. Recommend an answer and explain why it fits the current constraints.
4. Explain only the meaningful alternatives and how they change the solution.
5. Ask for one decision.

Do not revisit settled decisions unless new evidence contradicts them. Do not debate rules already governed by the repository rule layers; state the rule briefly and apply it.

Walk the decision tree in dependency order:

1. Problem, affected actors, current behavior, and observable impact.
2. Desired user journeys, success outcomes, failure outcomes, and edge cases.
3. The final user experience: practical behavior and design, as defined in "Define the user
   experience". Give it the same depth as architecture; do not skip it for UI work.
4. `Now`, `Deferred`, `Rejected`, and neighboring out-of-scope behavior.
5. Domain invariants, permissions, tenant boundaries, audit requirements, transactional behavior, concurrency, and error handling when relevant.
6. Ownership boundaries, dependency direction, API and data flow, persistence, migrations, rollout, and compatibility or deletion strategy.
7. Material risks, existing test evidence, the lowest sufficient test seam, and final computer-use flows for UI work.

Skip branches that are demonstrably irrelevant. Keep low-level file and function choices for the implementation agent unless they expose a public surface, encode domain ownership, or change the test strategy.

Do not finalize a spec with a material `Por confirmar`. Continue questioning until the choice is resolved, or move it to `Deferred` or `Out of Scope` only when the `Now` behavior does not depend on it.

## Define the user experience

Resolve how the solution behaves and looks in practice for the user, one question at a time, with
the same rigor as the architecture. Keep the other branches of the interview at their current
depth.

Behavior: walk each affected screen or entry point in user order. Resolve what the user sees on
arrival, what they can do, what happens after each action, the loading, empty, error, success and
disabled states, permission and validation feedback, and the exact user-facing copy of buttons,
labels and messages when it matters to the outcome.

Design: resolve where the change lives, its placement and hierarchy on the page, which existing
components it reuses (inspect `shared-components` and the current screens first, and propose
them), and small-screen behavior when relevant. Offer a short text wireframe or an existing screen
as a model when it helps the user confirm.

Design source: ask whether a Figma file or another design (image, sketch, reference screen) exists.
When one is provided, record it as the source of each design decision it governs. When none is
provided, the design must match the app's general aesthetic and the sibling components at the same
level of the page so the result is consistent with its surroundings: inspect those siblings, name
them with their repository-relative paths, and record consistency with them as the source and the
requirement. Never invent a new visual language without an explicit user decision.

For changes without a user interface, reduce this branch to the observable behavior of the
affected actors and record `None` for design.

Record every agreement as an acceptance criterion in `## User Experience Acceptance`. These
criteria are approval requirements: implementation, local review and the final UI review must
satisfy each one, and the orchestrator blocks UI review completion until every criterion is
verified as PASS with evidence.

## Prototype the user interface

When the change has UI stories, words alone rarely settle how it should look and behave. After the
user experience branch and before presenting the spec, build a cheap mock that looks as close
to the real app as possible and reuses its styles, show it to the user, and iterate on their comments until they approve
it, following [prototype.md](../issue-delivery-orchestrator/references/prototype.md). Skip it only when the user says "sin prototipo", there is no UI
change, or the run is autonomous, and record the skip. Once approved, record `Prototype: <screenshot
title>` as the source of every design decision it defines.

## Enforce YAGNI and Deep Modules

Require observable evidence for every item in `Now`: a current actor, current workflow, current defect, or current operational need.

Record future behavior in `Deferred` with the observable trigger that would justify revisiting it. Record explicitly rejected solution alternatives in `Rejected`; do not encode either category as placeholder code, flags, fallbacks, exports, adapters, or compatibility layers.

For every changed seam, resolve and record:

- Owner.
- Knowledge hidden behind the seam.
- Real current consumers.
- Public-surface delta.
- Deletion test: the condition under which compatibility or old behavior can be removed.
- Adapter decision: introduce an adapter abstraction only when two real adapters exist.

Prefer the smallest public interface that keeps domain knowledge inside its owner. Challenge pass-through wrappers, duplicate ownership, speculative configurability, and surfaces larger than the knowledge they hide.

## Design coverage before finalizing

Inventory existing evidence before proposing new tests. Map every material risk to exactly one row in `Testing Decisions` using:

- `extend` when existing evidence can gain the unique assertion.
- `replace` when stronger or lower-level evidence should supersede redundant coverage.
- `create` only when no existing test owns the risk.
- `none` when the change adds no distinct failure signal; explain why.

Choose the lowest sufficient seam. Use E2E only for a unique browser or assembled-system risk. Name the marginal failure signal for every new test and identify any superseded test.

For UI changes, identify the affected user flows and expected visible result so Issue Delivery
Orchestrator can perform final computer-use validation and publish current screenshots. Do not turn
this fixed closure phase into a separate implementation ticket.

## Resolve the architecture

Define a high-level implementation architecture sufficient for an autonomous implementer. Cover the relevant owner, boundary, data flow, persistence, authorization, failure behavior, rollout, and testing decisions without prescribing a file-by-file patch.

Extract the applicable architectural constraints from the repository rule layers, accepted ADRs, context maps and
domain documentation. Treat an existing code pattern as evidence, not automatically as a rule.
For every material constraint, record its source, the concrete rule, the part of the change it
governs and how Refactor can verify it from the final diff. Do not copy unrelated repository
guidance into the spec.

Call out conflicts between the proposal, user choices and repository sources immediately. Apply
the most specific applicable repository rule; never silently override it from the spec. Resolve
conflicting or obsolete documentation with the user before approval, or move dependent behavior
out of `Now`. Prefer existing module boundaries and naming. Do not produce a premature architecture
summary while blocking decisions remain unresolved.

At the end of the interview, summarize the agreed architecture and compare it with the original source task. Surface obsolete requirements, changed invariants, new constraints, resolved ambiguities, API or data-model changes, permission or audit implications, and newly excluded scope.

## Pre-resolve implementation questions

Questions that surface during implementation pause the run, so settle them here. Before
finalizing, walk through the implementation of every user story and changed seam as the
implementer will, and list each decision they would otherwise have to ask about. Cover at least:

- Data shapes, validation rules, defaults, limits, ordering and formats such as dates, time zones,
  currency and rounding.
- Loading, empty, partial, error and permission-denied states, and the exact copy for each.
- What happens to existing records, other entry points to the same data, and every consumer of a
  changed seam.
- Concurrent edits, retries, duplicate submissions and behavior when an external system fails.
- Web and mobile parity, notifications, audit entries, rollout and compatibility with the version
  in production.

Go beyond what the issue lists as pending. Read the owning code and neighboring flows to find
the cases the issue does not mention but the implementation will hit, especially at the edges of
`Now` and in features that share data with it.

Resolve each question yourself when the repository rule layers, existing patterns, the most
consistent behavior for the end user in similar flows, or decisions already settled in this
interview determine the answer. Ask the user only when the answer is a genuine product or scope
choice that none of those sources determines and the options lead to materially different
outcomes. Ask those questions in the interview like any other, with a recommendation.

Record every pre-resolved question in `### Pre-resolved questions` under
`## Implementation Decisions`, with the source that settled it. Implementers apply that table
without asking again, and later stages follow the orchestrator's decision policy for anything new.

## Generate the canonical spec

Reuse an existing `Spec ID` when updating a spec. Otherwise use `SPEC-<LINEAR-IDENTIFIER>` when a Linear identifier is available. If neither exists, ask for the intended Spec ID before generating the final artifact.

Produce the following headings in exactly this order. Fill every section with concrete decisions; write `None` only when a section genuinely has no content. Do not emit placeholders.

```md
Spec ID: SPEC-...

# <Spec title>

## Problem Statement
<Verified current behavior, affected actors, impact, and why the problem matters now.>

## Solution
<Observable behavior and high-level architecture that solve the problem.>

## Change Diagrams
<Images rendered per references/change-diagrams.md: Componentes, Arquitectura and Entidad
relación as they apply, each as the current state with the changes marked and the new state, with
their Mermaid source folded below, or None.>

## Scope — YAGNI

### Now
<Only evidenced behavior required by the current need.>

### Deferred
<Deferred capability plus the observable trigger for revisiting it, or None.>

### Rejected
<Explicitly rejected alternatives and why, or None.>

## User Stories
- US-001: As <actor>, I want <capability>, so that <outcome>.

## User Experience Acceptance

### Behavior
| ID | Story | Context | Action | Expected result |
| --- | --- | --- | --- | --- |
| UX-001 | US-001 | <precondition the user is in> | <what the user does> | <what the user observes, including copy and state> |

### Design
| ID | Screen | Decision | Design source |
| --- | --- | --- | --- |
| UXD-001 | <screen or entry point> | <placement, hierarchy, reused components, responsive behavior> | <`Figma: <url>`, `Provided: <reference>`, `Prototype: <approved screenshot title>`, or `Consistency: <sibling components and screen paths>`> |

## Implementation Decisions
<Relevant ownership, dependency, API/data-flow, persistence, permission, audit,
transaction, error-handling, rollout, migration, and compatibility decisions.>

### Changed seams
| Seam | Owner | Knowledge hidden | Real consumers | Public-surface delta | Deletion test |
| --- | --- | --- | --- | --- | --- |
| ... | ... | ... | ... | ... | ... |

### Pre-resolved questions
| Question | Decision | Source |
| --- | --- | --- |
| <what an implementer would ask> | <the answer to apply> | <rule path, sibling flow, user decision or issue text> |

## Architecture Constraints

| Source | Constraint | Applies to | Refactor verification |
| --- | --- | --- | --- |
| `<repository-relative path or approved spec decision>` | ... | ... | ... |

## Testing Decisions

| Risk owner | Existing evidence | Decision | Lowest sufficient seam | Unique signal | Superseded test |
| --- | --- | --- | --- | --- | --- |
| ... | ... | extend/replace/create/none | ... | ... | ... |

## Out of Scope
<Neighboring behavior or systems intentionally unaffected by this spec.>

## Further Notes
<Source links, UI validation flows, screenshot expectations, rollout notes, or None.>
```

Keep the exact `Architecture Constraints` and `Testing Decisions` table headers because the
orchestrator relies on them as the implementation and Refactor contract. Keep the exact `User
Experience Acceptance` headings and table headers, and start every row with its unique `UX-NNN` or
`UXD-NNN` ID: the orchestrator reads those IDs as approval requirements. Without a user interface,
write `None` under `### Design`; without user-facing behavior, write `None` under the whole
section. Keep
`Deferred`, `Rejected`, and `Out of Scope` semantically distinct:

- `Deferred`: potentially valuable later, with a trigger.
- `Rejected`: considered solution choices deliberately not selected.
- `Out of Scope`: neighboring behavior this spec does not change.

When no public seam changes, keep `### Changed seams` and state `None`; do not invent one. Keep
`### Pre-resolved questions` with its exact header; write `None` only when the walkthrough found
no decision an implementer would need to ask about.

Output the spec body without orchestrator HTML markers. `issue-delivery-spec-publisher` owns
insertion between the canonical markers and initialization of the tickets block.

Draw the `Change Diagrams` section following [change-diagrams.md](references/change-diagrams.md):
a component diagram when code changes, an architecture diagram when pieces are added or
infrastructure changes at any level, and an entity-relationship diagram when database models
change. Each one shows the current state with the changes marked and then the new state. Render
every diagram with `scripts/render-diagram.mjs`, which applies the shared style and the color
legend, review the PNG, upload it with `codex-linear file upload` and embed it with its Mermaid
source, as that reference explains.

Before presenting the spec, verify:

- A non-empty `Spec ID` and title exist.
- `Change Diagrams` has every diagram type the change calls for, each with its current and new
  state, rendered with the shared style and legend, without errors or overlaps, and uploaded.
- Every required heading appears once and in order.
- `Now` contains no speculative capability.
- Every changed seam has the required ownership record.
- Every material architectural constraint has a precise source, applicability and verification.
- No approved constraint silently contradicts an applicable repository rule, accepted ADR or current
  architecture document.
- Every material risk has a coverage decision and unique signal.
- Every agreed behavior and design decision appears once in `User Experience Acceptance` with a
  unique ID, and every design row names its source. Without a provided design, each row requires
  consistency with named sibling components and the app's aesthetic.
- No unresolved material decision remains.
- The implementation walkthrough ran for every user story and changed seam, and each question it
  produced is either answered in `Pre-resolved questions` or was decided by the user.
- You re-read every applicable repository rule file and `REVIEW.md` against the finished spec, section
  by section. Anything a rule requires and the spec omits was added, and every deviation has its
  exception row in `Pre-resolved questions`.
- The spec is internally consistent with the source task.

## Reconcile and publish

Present the final spec and briefly identify any material change from the source task. Present the
`User Experience Acceptance` section explicitly and obtain approval of those criteria as approval
requirements, in addition to approval of the whole spec. Ask for approval before replacing an
external source of truth.

If the user approves a Linear publication, invoke `issue-delivery-spec-publisher` with the destination. Preserve unrelated description content and the tickets block, and let that skill manage the mandatory HTML markers and comment.

After publishing the spec, report that `issue-delivery-ticket-publisher` must produce the approved
ticket block before `issue-delivery-orchestrator` can enter Implement.

Do not modify repository rule files. If the resulting decision looks like a general rule, record it as a lesson signal as described in `repo-rules.md`.

## Offer ADRs sparingly

Offer an ADR only when the decision is hard to reverse, surprising without context, and the result of a real trade-off. When the user accepts, read [references/adr-format.md](references/adr-format.md) completely and follow the repository's more specific ADR convention when one exists.
