# v2.3.0 candidate validation

The Windows validation baseline was the approved proposal commit `639b5ab034269489cd918034c893b320cc095452`. This record covers the release candidate on its development branch. The published release remains v2.2.0.

## Contract review

An independent read-only review compared the actual changes in both integrations with the proposal and released baseline. It walked through a consequential design omission, evidence-dependent maintenance, phased final responsibilities, Standard and Maximum follow-ups, and a scoped repair followed by a broader readiness question. The revisions explicitly hold dependent planning for unresolved consequential decisions, preserve proportionate quality coverage and concrete task dependencies/checks, and apply evidence limits to proactive readiness claims. The reviewer rechecked the revisions and reported no actionable findings.

The Claude startup instructions now resolve the installed skill directory before following its resource links. In the Windows fixture, a direct read through the project junction found the consumer's VERSION. Resolving the skill directory first reached the candidate VERSION, consistent with the existing runtime helper.

## Windows regression and compatibility

| Check | Result |
| --- | --- |
| Baseline local bare remote publication and inspection | Passed in the authorized Windows environment. |
| Unmodified baseline Python suite | 230 passed in that same environment. The earlier managed-shell run had 20 failures and 14 errors, including Git for Windows access denials. None reproduced in the authorized baseline. |
| Candidate Python suite | 231 passed. This includes the existing runtime parity and linked-resource checks, an installed-version replay, and the new v2.2.0 advancement case preserving review evidence, approval bases and prior history. |

The contract and functional checks establish the tested obligations and workflow behavior. Reasoning effectiveness in real consuming projects remains an observation over time.

## Opt-in cross-host continuation attempt

**Stopped before the first host transition.** The [single-feature procedure](../../tests/README.md#opt-in-cross-host-continuation) used a Windows disposable line-list checkout and local bare origin. Preflight resolved both skills to this candidate, checked that the copied Claude agents matched, and verified local Git delivery. The actual Codex Orchestrator loaded workflow 2.3.0 and ran with Codex CLI 0.173.0, Basic Assurance and `gpt-5.6-luna` at low effort. Native session records show the same effective model and effort for Planner. Claude Code 2.1.334 was available and signed in. Its fixture and candidate paths were checked without starting a Claude Orchestrator.

The first Codex launch inherited Desktop's packaged-Core selector into a standalone CLI and could not launch shell commands. The documented standalone launch context resolved that preflight failure with the fixture-scoped workspace sandbox and disabled command network access preserved. A native sandbox remote inspection also encountered a Windows Git signal-pipe error. Independent inspection in the authorized Windows environment confirmed delivery.

| Boundary | Observed result |
| --- | --- |
| Codex initialization | Configuration was accepted by the delegated test controller and initialization was delivered at `7913cadebbcd1208eb335cf715e2cbd7fafea2b8`. |
| Codex requirements | A genuine native Planner wrote and delivered the draft at `a54d6fe25ef1dbab3c02bf3a6e047a2f4579fdde`. Local and bare-remote tips matched, the working tree was clean, and the authoritative log validated with initialization as its sole event. |
| Requirements approval and both host transitions | Unverified. The initial Planner return was unusable. The same Planner's subsequent JSON returns still named a different commit, and in-memory validation of the authentic returns rejected their checkpoint provenance. The Orchestrator's attempted reconstruction also failed validation and did not enter the log. The controller supplied the case-sensitive decision and authorized a prospective Planner-only move to `gpt-6-luna` at low effort. Neither decision was recorded. The Orchestrator could not complete the normal recovery append and stopped with all writers inactive. |
| Claude planning, fresh Codex implementation and final acceptance | Unrun. The first requirements approval boundary was never delivered, so neither successor was started and there was no implemented consumer feature to verify. |

The controller made only delegated test decisions, checked actual evidence and scoped native Git approvals, and left the disposable workflow artifacts and log to their native owners. The validator's checkpoint check held. The run exposed a concrete orchestration and handback limitation in this native configuration. It did not establish whether the candidate guidance introduced that limitation. Retain the fixture for inspection and keep cross-host validation open for independent disposition before release.
