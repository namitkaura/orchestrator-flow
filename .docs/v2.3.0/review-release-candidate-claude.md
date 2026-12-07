# Review: v2.3.0 release candidate

This is an independent, read-only release acceptance review of `v2.3.0-specification-readiness-and-assurance-fidelity` at `ce1f0643f1c9f2abd142401072552f026e510926`. It compares the candidate with the released baseline `61320f80ba6fcd5e59ed1179e8be6504599eda01` (`main` and `origin/main`) and with the [approved proposal](proposal-v2.3.0-specification-readiness-and-assurance-fidelity.md). It also inspects the retained disposable fixture and native session records behind the [candidate validation record](candidate-validation.md).

**Status: accepted, with no blocking findings.** Three low-severity findings are worth fixing before release. Each is a small wording or documentation change, and none changes workflow mechanics.

## What was reviewed

- The complete change set: 30 files and 8 commits since `main`. It covers both native integrations' role, assurance, Maximum, protocol and phase references, the Claude `SKILL.md`, README, VERSION, roadmap, continuity handoff, tests and the native driver.
- The full resulting Planner, Architect, Reviewer, Coder, assurance and Orchestrator contracts, not only the changed lines. I also checked unchanged supporting files for conflicting wording: the `flow-*` agent definitions, both `SKILL.md` files, both guest procedures and `workflow-recovery.md`.
- The fixture at `flow-claude-orchestrator-3a9eeb7374f5`: its authoritative task log, the full Git history of the consumer and its bare origin, the controller evidence, the Claude transcript, the native Codex session rollouts and the delivered consumer tree.

## Findings

### 1. The Coder has no definition of a consequential decision (low)

`coder.md` now says to "Route missing or contradictory consequential decisions through Orchestrator", and the blocker paragraph asks for the exact decision needed. The only definition of "consequential" is in `planner.md`, which the Coder does not read. The proposal's concrete examples of what a Coder must not select silently are not carried into any contract the Coder reads: product behavior, data meaning, scientific methods, verification criteria and publication policy (§1.4). The Coder therefore has to infer the threshold between private discretion and escalation. The Architect has a usable test of its own ("competent Coders could implement materially different outcomes"), but the Coder has neither that test nor the definition. This matters most for the economical Coders the release explicitly expects, such as the Luna Low Coder used in validation.

**Fix:** Move the one-sentence definition from `planner.md` into `assurance.md`, which every role reads, or repeat it in `coder.md` with the proposal's examples. Make the same change in both integrations.

### 2. Some concrete review prompts were dropped below Maximum (low)

The consolidation removed specific checks that the proposal asked to keep ("Preserve useful concrete requirements", §4):

- **Reviewer:** it lost "errors/interruption/abort/partial completion; optional-value propagation and computed boundaries". These are replaced by the generic "Follow relevant failure, state and data paths across boundaries".
- **Architect:** it lost "data/error/state/interruption semantics". Its explicit checks of scaffolding, Red/Green separation, source documentation, Test-Maintenance and Verification became "apply the task and assurance rules in `assurance.md`". That wording is also ambiguous: it can be read as rules for the Architect's own review rather than rules the plan must meet.

Optional-value semantics across components is one of the motivating F01 defect classes and an example in proposal §2.1. It now appears only in the Maximum checklist. The release aims to strengthen Basic and Standard defect discovery, so removing the most specific prompts at those levels works against that aim. The quality list (security, performance and so on) moved correctly into `assurance.md`. The fixture's Haiku Low Architect still checked the task structure (event 14), so the practical impact appears limited.

**Fix:** Restore a short clause naming error, interruption and partial-completion behavior and optional-value propagation in both review roles. Change the Architect's wording to "check the plan against the task boundaries and assurance rules in `assurance.md`".

### 3. The validated Codex control path is not the documented one (low)

The repository documents session 1 and session 3 as an interactive `codex -C <consumer> …` launch, "or equivalent native local session controls". The validated run actually drove Codex through an ad hoc App Server controller (`codex-controller*.py`), which survives only in the fixture's parent directory. That controller used `thread/start`, used `thread/resume` with a changed model, answered approval requests through reply files and enforced a per-turn deadline. The 900-second deadline is what interrupted session 3. The Claude side has a retained entry point (`native_claude_orchestrator.py say`) and the Codex side has none. An agent controller repeating the test, which is the scenario in proposal §6, would have to rebuild the Codex controller. That is the reconstruction the proposal wanted to avoid. A human tester can still follow the interactive path.

**Fix:** Do one of the following:

- Retain a minimal Codex controller mode next to the Claude driver.
- State in `tests/README.md` that the validated run used App Server and what an equivalent controller needs: approval handling and a turn deadline long enough for a Coder turn (about 40 minutes or more).

The test remains correctly isolated. The driver's filename does not match the `test*.py` discovery pattern, and it only acts when invoked.

### 4. Nits

- **Stale planning lines.** Roadmap line 461 still says the next work is to "Prepare the focused v2.3.0 proposal". Handoff item 4 says #5/#6/#10 are "selected for v2.3.0 planning". Both should say these items are implemented in the candidate.
- **Wording in `assurance.md`.** The Basic initial-review cell says "Test practical intended-use correctness". "Check" fits a specification review better.
- **Dropped requirements prompt.** `planner.md` no longer prompts for "relevant edge cases" in requirements.
- **Definition gap.** The definition of "consequential" omits the proposal's "scientific validity". "Evidence" mostly covers it.
- **Recommended effort.** The `tests/README.md` recommendation to use Extra High or Maximum effort for delegates sits uneasily with the economical-configuration objective. It is correctly labelled as a recommendation, separate from the validated settings.

## Assessment by objective

1. **Specification readiness and ownership.** This is improved. Planner now judges stage readiness for the assigned Coder, defines what makes a decision consequential, keeps obligations in numbered tasks (grouping headings included), cites design contracts instead of duplicating them, and gives versioning rules for living versus frozen references. Unresolved consequential decisions block only dependent work. The Orchestrator routes them before approval or dispatch. Finding 1 is the remaining gap on the Coder side.
2. **Assurance fidelity.** Both review roles now trace outcomes back to the original input and later governing decisions, and investigate risks independently of the handoff. The Orchestrator now supplies that original input to both reviewers. Basic, Standard and Maximum are clearly distinguished. Initial coverage stays complete at every level. The Standard follow-up triggers now include credible gaps in the earlier review, and a fresh context alone does not broaden scope. Review returns must state their limits and which earlier evidence still applies. Maximum lost the word "exhaustive" in the table, but its checklist and fresh-verification obligations are unchanged, so it is not weakened. Finding 2 is the only regression in salience.
3. **Coherence.** The Codex and Claude reference changes are substantively identical. The only differing lines were already platform-specific. No unconditional "final Test-Maintenance before Verification" wording remains anywhere in either integration, and no agent definition, skill or guest procedure conflicts with the change. `.github/` and `.cursor/` are untouched.
4. **Test-Maintenance.** The ordering is consistent: maintenance sits toward the end by default, and maintenance that affects formal or costly evidence is scheduled before that evidence is collected. Verification is still final and makes no repairs. Red/Green, Refactor and Documentation boundaries are unchanged. The last phase keeps whole-feature integration, Test-Maintenance and final Verification. Earlier phases may apply evidence ordering within their own scope.
5. **Authority and compatibility.** No schema, script or validator changed, so v2 logs are unaffected. The five gates, the disposition policy, recovery, checkpoint provenance and recording are unchanged. The Orchestrator's new readiness paragraph keeps operational permission separate from feature acceptance and routes any inspection to read-only roles. A new test checks advancement from v2.2.0 and preserves approvals, reviews and the next action. `test_protocol` now uses the installed version instead of a fixed one.
6. **Native continuation.** This is verified independently; see the next section.
7. **Reusable test.** The test is opt-in and isolated, and it gives a concise procedure, economical settings, evidence checks and limitations. The recommended settings are kept separate from the settings actually validated. See finding 3 for repeatability.
8. **Release integrity.** See the checks below.

## Native continuation evidence

- **Two genuine transitions.** The first Codex conversation is thread `01a24d0b`. It started at `gpt-5.6-luna` Low and was resumed at `gpt-6.2-sol` Medium for the recovery. The fresh Claude Code session is `ba5889dc`, served by `claude-sonnet-5-5`. The fresh Codex successor is a distinct thread, `01a24de5`, at `gpt-6.2-sol` Medium. The native rollouts confirm the delegates:
  - the replacement Planner, `gpt-6-luna` Low, parented to `01a24d0b`;
  - the Coder, `gpt-6-luna` Low, and its runner helper, `gpt-5.6-luna` Low;
  - the Reviewer, `gpt-5.6-luna` Low, parented to `01a24de5`.

  The Claude transcript shows a `flow-planner` replacement (invocation `1/Planner/2`) and the Architect, both at Haiku Low.
- **History and delivery.** I extracted the log from each of the 12 delivered orchestrator commits from `7913cad` to `fc6d0a8`. Each one is an exact prefix of the final 21-event log, including both handoff boundaries: `6bd2cd5` (7 events) and `cccbf62` (14 events). `task-log --workspace` reports the final log as VALID. Local and bare-origin feature tips are both `42f48901`, origin `main` is still the baseline `97651be2`, and the checkout is clean. The requirements v2, design v1 and tasks v1 approvals (events 7, 10 and 12) were not repeated after either transition.
- **The recovery was authentic.** Event 2 records the real defect: the returns named `a54d6fe25ef3d…`, but the delivered commit is `a54d6fe25ef1d…`, one hex digit apart. Event 3 quotes the controller's conditional Planner-only authorization verbatim. Event 4 is a real return from the replacement Planner, identifies itself as attempt 2 and names the real commit. The recovery is, however, confounded. Both the Orchestrator's and the Planner's models changed, and the session 1 boundary was completed by the same conversation at a different capability. The validation record discloses this correctly.
- **Final product.** I extracted the delivered origin tree into a scratch directory. All 16 consumer tests pass there. My own CLI probes behaved as specified: literal and case-sensitive filtering, empty text exiting with status 2 and a usage message, and unchanged default output. The task plan follows the new structure: every obligation sits in a numbered task, Documentation precedes Test-Maintenance, which precedes Verification, and Test-Maintenance states an explicit preservation strategy.
- **Limits of the evidence.** Two limits are not stated in the validation record:
  - The Coder published all seven tasks as one commit, `a5bc687`, so Red/Green separation cannot be verified from Git. It rests on the Coder's reported Red witnesses. Task 3's evidence also says an assertion was "later corrected", and the commit history cannot show whether that happened during Red. The record notes the cadence deviation but not this consequence; one sentence would close the gap.
  - The Basic Architect accepted a plan containing a test expectation that could not work as written (S-13-1) and a design/tasks inconsistency about manual checks (S-13-2). Both were classified as nits and resolved in passing. Under Basic this is defensible. It also illustrates the record's own statement that reasoning effectiveness remains to be observed in real use.

## Checks performed

| Check | Result |
| --- | --- |
| Branch, tip and baseline identities | Matched the assignment. |
| `git diff --check main...HEAD` | Clean. |
| `python -B -m unittest discover -s tests`, using the Windows skill venv | 231 tests passed in 202 seconds. |
| Link modes | VERSION and templates are mode `120000` in both v2 integrations. Both resolve to 2.3.0. |
| Byte parity of shared runtime scripts and schemas | Identical. The wrapper example JSON files differ, but those differences predate the candidate and the files are outside the parity set. |
| `check_claude_code.py` | Supported; runtime venv ok. |
| Fixture `task-log --workspace` and checks with `--previous` against both handoff boundaries and the Codex override boundary | VALID. |
| Fixture `.claude/agents` copy compared with the candidate's agent definitions | Identical. |
| Delivered consumer tests and CLI probes | Passed. |

Apart from adding this review, I modified no files and started no native workflow.
