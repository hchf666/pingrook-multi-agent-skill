# Changes

Keep day-to-day changes under Unreleased. Choose one version for the combined changes when preparing a public release.

## Unreleased

## 0.5.0

### Visual project dashboard

- A reviewer now holds a replay after a changed brief. Optional `expect` checks compare both submissions. An explicit `reuse` reference can explain an unchanged result within scope. The trace, brief and board expose the decision without adding a new approval.
- Added `review-demo` in English and Chinese for changed briefs, advance clues and a reversible whole-output check. The sample command adapter verifies the actual readings. Moved host requirements into the skill body for frontmatter compatibility.

- Clarified which decisions belong to contributors, specialists and integrators. Dependent workers and reviewers now receive scoped input evidence. A changed check result holds affected work across resume, even under the same verdict.

- Applied a revised goal consistently to worker prompts, the board and report headings. Kept prior assignments in history and checked the active brief against delivered revisions.
- Added optional `brief RUN --cost TASK` for dependency costs and rework, plus a fixed-width export exercise and guidance on changed conditions, handoffs and staffing.

- Separated internal acceptance, reading, direction and explicit approval on the board. Added optional one-attempt checks with a question, cost, stop and evidence before downstream use.

- Added a check for missed actions and incomplete instructions before changing a collaboration rule.

- Added an optional local stage board for project records and existing offline runs. Review steps and evidence, revisit earlier ideas and preview prompts for manual handoff. Added a branded Windows shortcut option.

## 0.4.0

### Build your team in chat

- Describe the outcome in the lead conversation. Review the proposed team, active limit, responsibilities, optional features and stopping point. Revise the plan in your own words. The lead waits for explicit approval of the latest version. The table stays in chat.
- Give each new or temporary member a focused first assignment with the required skills, optional references, independent result, reviewer and stop point. Protect blind reviews from prior answers.
- Keep returned drafts in history. The local report shows a pending revision until its author submits it. A delivery receipt, a read signal and an approval each need their own evidence.
- Set optional reporting-group limits, require specific accepted input revisions and defer secondary work when capacity is tight. Verification checks the actual actor for each calculation.
- Added guidance on independent proposals, changed assignments, trials, quality checks and succession. Optional helpers cover launch review, quality checks and a single-host handover register.

**Extension authors:** On a new attempt, `draft` starts empty. Read the previous submission and decision from `history`. See the [extension guide](docs/extensions.md).

## 0.3.0

- See who is waiting with the read-only `brief` command and linked HTML report. Optional `peers` lists restrict contacts per task.
- Check reply and draft identity during verification and resume. Reject duplicate replies, stale decisions and altered handoffs.
- Use optional plans and decision snapshots to separate samples from production. Independent tasks can continue while affected work waits. A global stop still takes priority.
- Follow feedback to the author, distinguish examples from requirements and check the actual result. Compare two versions from one starting point within the approved round.
- Assign complementary responsibilities, return conflicting work in either direction and recheck the assembled result. Use `solo` for small read-only self-checks.
- Added fictional catalog, notice and visitor-card exercises, bilingual guidance and regression tests. Restored the missing `.gitignore` needed to build from a fresh checkout.

## 0.2.0

- Added explicitly requested supervisor check-ins through a compatible host's in-chat scheduler. Scheduling is off by default. Team pause also checks linked schedules. An ordinary resume leaves them paused.
- Added bilingual starter prompts for a lead conversation, scoped delegation, review, scheduling and stopping.
- Added a side-effect-free scheduling policy with regression tests. No background service is installed.
- Added an independent review procedure for ambiguous feedback and a bilingual example using a public workshop notice. Straightforward corrections still take the short path.
- Distinguished coordinating and receiving conversations. Added local project identity checks for hosts where a project title can differ from the working directory.
- Portable multi-agent skill with conversation-first launch, capability checks, direct peer challenges and scoped decisions.
- Standard-library process runner with dependency scheduling, approval holds, revision limits, call reservations, stop acknowledgements and resumable checkpoints.
- Per-participant conversation views and a full trace in a standalone HTML report.
- Three configurable offline examples and a separate JSON command bridge for trusted specialist tools.
- English and Chinese onboarding, manual and assisted installation, and a host acceptance drill.
