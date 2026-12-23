# Changes

## 0.2.0

- Added explicitly requested supervisor check-ins through a compatible host's in-chat scheduler. Scheduling is off by default. Team pause also checks linked schedules. An ordinary resume leaves them paused.
- Added bilingual starter prompts for a lead conversation, scoped delegation, review, scheduling and stopping.
- Added a side-effect-free scheduling policy with regression tests. No background service is installed.

## 0.1.1

- Added an independent review procedure for ambiguous feedback and a bilingual example using a public workshop notice. Straightforward corrections still take the short path.
- Distinguished coordinating and receiving conversations. Added local project identity checks for hosts where a project title can differ from the working directory.

## 0.1.0

- Portable multi-agent skill with conversation-first launch, capability checks, direct peer challenges and scoped decisions.
- Standard-library process runner with dependency scheduling, approval holds, revision limits, call reservations, stop acknowledgements and resumable checkpoints.
- Per-participant conversation views and a full trace in a standalone HTML report.
- Three configurable offline examples and a separate JSON command bridge for trusted specialist tools.
- English and Chinese onboarding, manual and assisted installation, and a host acceptance drill.

This is a local release candidate. External model execution, public indexing and live host compatibility require separate verification.
