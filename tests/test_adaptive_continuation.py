"""Authority, durable redirect routing and strict writes in the adaptive lifecycle."""
from copy import deepcopy
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest

ROOT = Path(__file__).resolve().parents[1]
CODEX = ROOT / ".codex/skills/orchestrator-flow"
CLAUDE = ROOT / ".claude/skills/orchestrator-flow"
sys.path[:0] = [str(CODEX / "scripts"), str(CODEX / "codex-hosted"), str(CLAUDE / "scripts")]
import codex_guest
import guest
from flow_fixtures import Flow, finding, reference
from read_spec_body import numbered_tasks
from validate_orchestrator_artifacts import HandoffError, append_entry, prepare_handoff, record_handoff
from workflow_artifacts import ValidationError
from workflow_protocol import replay, resume_action


class AdaptiveContinuationTests(unittest.TestCase):
    def coding(self, autonomy="delegated"):
        flow = Flow(autonomy=autonomy).finish_spec()
        flow.review("spec")
        if autonomy != "proactive":
            flow.authorize()
        flow.start_coding()
        return flow

    def test_both_guest_guards_use_actual_coding_authority(self):
        proactive = self.coding("proactive")
        context = proactive.context("Coder")
        for launcher in (guest, codex_guest):
            with self.subTest(launcher=launcher.__name__):
                active = replay(proactive.log)
                self.assertEqual(active.coding_basis(), reference("1"))
                launcher.authorize(active, context)
                with self.assertRaises(ValidationError):
                    launcher.authorize(active, dict(context, trigger_event_id="1"))
                active.status = "coding_complete"
                with self.assertRaises(ValidationError):
                    launcher.authorize(active, context)

                for decision in (None, "denied"):
                    flow = Flow(autonomy="proactive" if decision else "delegated").finish_spec()
                    flow.review("spec")
                    if decision:
                        flow.authorize(decision=decision)
                    state = replay(flow.log)
                    # Isolate the authority guard with otherwise eligible dispatch metadata.
                    state.starts["Coder"] = context
                    state.status = "coding_in_progress"
                    self.assertIsNone(state.coding_basis())
                    with self.assertRaises(ValidationError):
                        launcher.authorize(state, context)

    def test_coder_redirect_waits_for_yield_and_renewed_delegated_authority(self):
        flow = self.coding()
        original = flow.context("Coder")
        flow.code_output(consolidated=False)
        redirect = flow.redirect("The approved serialization contract lacks a result format.", target="Planner",
                                 earliest="design", requestor="Coder", references=[reference(int(flow.next_id) - 1)])
        pending_prefix = deepcopy(flow.log)
        observed = resume_action(flow.log, {"delivery": "uncommitted", "invocation": "running"})
        self.assertEqual(observed["action"], "yield_coder_for_stage_reentry")
        self.assertEqual(observed["active_assignment"], original)
        premature = deepcopy(flow)
        premature.start_spec_revision("Coder", "design")
        with self.assertRaisesRegex(ValidationError, "coherent yield"):
            replay(premature.log)
        details = flow.code_output(consolidated=False)
        details["yielded"] = True
        flow.log = prepare_handoff(pending_prefix, details)
        self.assertEqual(replay(flow.log, previous=pending_prefix).next_action(), "start_planner_reentry")

        flow.start_spec_revision("Coder", "design")
        flow.spec_output(("design", "tasks"), consolidated=True)
        flow.review("spec")
        new_basis = resume_action(flow.log, {"delivery": "delivered"})
        self.assertEqual(new_basis["action"], "obtain_coding_authorization")
        self.assertEqual(new_basis["coder_continuation"], original)
        self.assertEqual(new_basis["approval_bases"], {})
        self.assertEqual(flow.log["history"][int(redirect) - 1]["requestor"], "Coder")
        no_grant = deepcopy(flow)
        no_grant.start_coding(continuation=original["trigger_event_id"])
        with self.assertRaisesRegex(ValidationError, "actual authorization"):
            replay(no_grant.log)
        capability = deepcopy(flow.log["capability"])
        capability["platform"] = "claude-code"
        flow.override("/capability", capability)
        flow.authorize()
        self.assertEqual(replay(flow.log).next_action(), "resume_coder_against_current_plan")
        flow.start_coding(continuation=original["trigger_event_id"])
        state = replay(flow.log)
        activation = flow.log["history"][-1]["details"]
        first_start = flow.log["history"][int(original["trigger_event_id"]) - 1]["details"]
        self.assertNotEqual(activation["source_ref"], first_start["source_ref"])
        self.assertNotEqual(activation["authorization_ref"], first_start["authorization_ref"])
        for prompt in (guest.prompt(state, original, {}, "task_log.json", CLAUDE, sys.executable, "", None),
                       codex_guest.prompt(state, original, {}, "task_log.json", CODEX, "")):
            start = next(line for line in prompt.splitlines() if line.startswith("Active start: "))
            self.assertEqual(json.loads(start.removeprefix("Active start: ").removesuffix(".")), activation)
            self.assertIn(json.dumps(original), prompt)
            self.assertIn(flow.log["branch_context"]["baseline_commit"], prompt)
        flow.code_output(progress=True)
        flow.review("code")
        flow.complete()
        state = replay(flow.log, previous=pending_prefix)
        self.assertEqual(state.active_context("Coder"), original)
        self.assertEqual(state.cycles, {"spec": 0, "code": 0})
        self.assertEqual(state.status, "implementation_complete")

    def test_guided_direction_preserves_causal_requestor(self):
        flow = self.coding("guided")
        details = flow.code_output(consolidated=False)
        flow.log["history"][-1]["details"] = dict(details, yielded=True)
        request = flow.redirect("Plan the missing verification decision.", earliest="tasks", requestor="Coder",
                                references=[reference(int(flow.next_id) - 1)])
        self.assertEqual(replay(flow.log).next_action(), "obtain_stage_reentry_direction")
        flow.authorize("external_operation", operation="resolve-stage-reentry")
        flow.log["history"][-1]["details"].update(scope=request, references=[reference(request)])
        flow.start_spec_revision("Coder", "tasks")
        flow.spec_output("tasks", consolidated=True)
        self.assertEqual(replay(flow.log).next_action(), "obtain_tasks_approval")
        self.assertEqual(flow.log["history"][int(request) - 1]["requestor"], "Coder")

    def test_guided_refusal_closes_only_the_redirect(self):
        for decision, independent in (("denied", []), ("denied", ["2"]), ("deferred", []), ("deferred", ["2"])):
            with self.subTest(decision=decision, independent=independent):
                flow = self.coding("guided")
                context = flow.context("Coder")
                blocker = {"id": "format", "operation": "Serialize output", "task_ids": ["1"],
                           "reason": "The output format is unresolved.", "attempts": [],
                           "evidence": ["The plan names two formats for the same result."],
                           "depends_on": ["format decision"], "independent_task_ids": independent,
                           "required_authorization": "Select a format or defer this operation."}
                report = {"invocation": context, "summary": "Task 1 is waiting for a format decision.",
                          "yielded": True, "blockers": [blocker],
                          "task_progress": [{"task_id": "1", "status": "pending"},
                                            {"task_id": "2", "status": "pending" if independent else "completed"}]}
                flow.log = prepare_handoff(flow.log, report)
                request = flow.redirect("Reopen the format decision.", earliest="design", requestor="Coder",
                                        references=[reference(flow.log["history"][-1]["id"])])
                flow.authorize("external_operation", decision=decision, operation="resolve-stage-reentry")
                direction = flow.log["history"][-1]["details"]
                direction.update(scope=request, references=[reference(request)],
                                 user_statement="Keep planning closed. Continue independent checks.")
                state = replay(flow.log)
                self.assertIsNone(state.pending_reentry)
                self.assertEqual(state.active_context("Coder"), context)
                self.assertEqual(state.next_action(), "continue_coder" if independent else "resolve_scoped_blocker")
                self.assertEqual(state.authorizations[flow.log["history"][-1]["id"]]["decision"], decision)
                # When the independent work is done, the underlying issue still blocks task 1.
                if independent:
                    blocker["independent_task_ids"] = []
                    report["task_progress"][1]["status"] = "completed"
                    report["summary"] = "Independent checks complete. Task 1 still needs a format."
                    flow.log = prepare_handoff(flow.log, report)
                self.assertEqual(replay(flow.log).next_action(), "resolve_scoped_blocker")
                # A real clarification lets the same assignment finish and reach both ordinary gates.
                flow.authorize("external_operation", operation="clarify-assignment")
                flow.log["history"][-1]["details"].update(scope=context["trigger_event_id"],
                    user_statement="Use the existing canonical format as originally specified.")
                flow.code_output()
                self.assertEqual(replay(flow.log).next_action(), "start_reviewer_review")
                flow.review("code")
                self.assertEqual(replay(flow.log).next_action(), "obtain_final_user_acceptance")
                flow.complete()
                self.assertEqual(replay(flow.log).status, "implementation_complete")

    def test_pre_revision_yield_cannot_release_the_resumed_writer(self):
        flow = self.coding("proactive")
        context = flow.context("Coder")
        yielded = {"invocation": context, "summary": "Yielded at the published checkpoint.", "yielded": True}
        flow.log = prepare_handoff(flow.log, yielded)
        previous_yield = flow.log["history"][-1]["id"]
        flow.redirect("Correct the remaining task plan.", earliest="tasks", requestor="Coder",
                      references=[reference(previous_yield)])
        flow.start_spec_revision("Coder", "tasks")
        flow.spec_output("tasks", consolidated=True)
        flow.review("spec")
        flow.start_coding(continuation=context["trigger_event_id"])
        with TemporaryDirectory() as directory:
            path = Path(directory, "task_log.json")
            path.write_text(json.dumps(flow.log), encoding="utf-8")
            for intervening_report in (False, True):
                if intervening_report:
                    record_handoff(path, {"invocation": context, "summary": "Working on the revised plan."})
                before = path.read_bytes()
                with self.assertRaisesRegex(HandoffError, f"recording_error: .*event {previous_yield}"):
                    record_handoff(path, yielded)
                self.assertEqual(path.read_bytes(), before)
                log = json.loads(before)
                self.assertEqual(replay(log).inflight, "Coder")
                observed = prepare_handoff(log, yielded)["history"][-1]
                result = resume_action(log, {"delivery": "delivered", "unrecorded_output": observed})
                self.assertEqual(result["action"], "establish_invocation_liveness")
            # Native reconciliation can establish a distinct current turn with the exact same payload.
            current = append_entry(path, {"actor": "Coder", "requestor": "Planner",
                                          "event": "coding-updated", "details": yielded})
            self.assertIsNone(replay(current).inflight)
            self.assertEqual(current["history"][-1]["details"], yielded)

    def test_tightening_during_consolidated_drafting_preserves_the_return(self):
        flow = Flow(autonomy="delegated")
        flow.override("/autonomy_level", "guided")
        flow.spec_output(("requirements", "design", "tasks"), consolidated=True)
        state = replay(flow.log)
        self.assertEqual(state.next_action(), "obtain_tasks_approval")
        self.assertEqual(state.approvals, {})
        flow.approve("tasks")
        flow.log["status"] = flow.log["history"][-1]["status"] = "spec_ready"
        self.assertEqual(replay(flow.log).next_action(), "start_architect_review")

    def test_user_correction_after_review_gets_fresh_whole_feature_review(self):
        flow = self.coding("proactive")
        flow.code_output(progress=True)
        flow.review("code")
        flow.override("/autonomy_level", "guided")
        request = flow.redirect("Correct the formatting of the implemented result.", target="Coder")
        self.assertEqual(replay(flow.log).next_action(), "start_coder_reentry")
        flow.start_coding(reentry=request, delegation="1")
        flow.code_output()
        self.assertEqual(replay(flow.log).next_action(), "start_reviewer_review")
        flow.review("code")
        self.assertEqual(replay(flow.log).next_action(), "obtain_final_user_acceptance")
        self.assertFalse(any(e["event"] == "user-authorization-recorded" for e in flow.log["history"]))
        flow.complete()
        flow.redirect("Reopen finished work.", target="Coder")
        with self.assertRaisesRegex(ValidationError, "Completed work"):
            replay(flow.log)

    def test_proactive_coding_cites_the_actual_delegation_after_unrelated_override(self):
        flow = Flow(autonomy="proactive").finish_spec()
        flow.review("spec")
        flow.override("/capability/roles/helpers", {"model": "example-model", "reasoning_effort": "low"})
        state = replay(flow.log)
        self.assertNotEqual(state.config_ref, "1")
        self.assertEqual(state.coding_basis(), reference("1"))
        flow.start_coding(delegation="1")
        self.assertEqual(replay(flow.log).status, "coding_in_progress")

    def test_renewed_review_derives_its_result_even_with_an_assurance_gap(self):
        flow = self.coding()
        flow.code_output()
        flow.start_review("code")
        fid = "C-" + flow.context("Reviewer")["trigger_event_id"] + "-1"
        issues = {"must_fix": [finding(fid)], "should_fix": [], "nit": []}
        flow.review_output("code", issues=issues, accepted="false")
        self.assertEqual(replay(flow.log).assurance_gaps, {"code"})
        redirect = flow.redirect("Reassess the actual implementation after reviewing the witness.", target="Reviewer")
        flow.start_review("code")
        flow.log["history"][-1]["details"]["reentry_ref"] = reference(redirect)
        flow.review_output("code", resolved=[fid])
        self.assertEqual(replay(flow.log).next_action(), "obtain_final_user_acceptance")

    def test_architect_finding_corrects_material_change_label_before_coding(self):
        flow = self.coding()
        old = flow.context("Coder")["trigger_event_id"]
        details = flow.code_output(consolidated=False)
        flow.log["history"][-1]["details"] = dict(details, yielded=True)
        flow.redirect("Change how the user reads the output.", earliest="tasks")
        flow.start_spec_revision("User", "tasks")
        flow.spec_output("tasks", change_kind="editorial", consolidated=True)
        flow.start_review("spec")
        fid = "S-" + flow.context("Architect")["trigger_event_id"] + "-1"
        flow.review_output("spec", issues={"must_fix": [finding(fid)], "should_fix": [], "nit": []}, accepted="false")
        self.assertEqual(replay(flow.log).next_action(), "start_planner_revision")
        flow.start_spec_revision("Architect", "tasks")
        flow.spec_output("tasks", consolidated=True)
        flow.review("spec", resolved=[fid])
        self.assertEqual(replay(flow.log).next_action(), "obtain_coding_authorization")
        flow.start_coding(continuation=old)
        with self.assertRaisesRegex(ValidationError, "actual authorization"):
            replay(flow.log)

    def test_delegated_and_proactive_can_repair_after_two_standard_cycles(self):
        for autonomy in ("guided", "delegated", "proactive"):
            with self.subTest(autonomy=autonomy):
                flow = Flow(autonomy=autonomy).finish_spec()
                flow.start_review("spec")
                current = "S-" + flow.context("Architect")["trigger_event_id"] + "-1"
                def issues(fid):
                    return {"must_fix": [finding(fid)], "should_fix": [], "nit": []}
                flow.review_output("spec", issues=issues(current), accepted="false")
                for _ in range(2):
                    flow.start_spec_revision()
                    flow.spec_output(consolidated=True)
                    flow.start_review("spec")
                    new = "S-" + flow.context("Architect")["trigger_event_id"] + "-1"
                    flow.review_output("spec", issues=issues(new), resolved=[current], accepted="false")
                    current = new
                state = replay(flow.log)
                self.assertEqual(state.cycles["spec"], 2)
                self.assertEqual(state.next_action(), "obtain_repair_cycle_authorization" if autonomy == "guided"
                                 else "start_planner_revision")

    def test_unknown_historical_data_is_inert_and_new_entries_are_strict(self):
        flow = Flow()
        del flow.log["autonomy_level"]
        details = flow.log["history"][0]["details"]
        del details["initial_configuration"]["autonomy_level"]
        details["old_extension"] = {"event_id": "999", "kind": "authorization"}
        details["initial_configuration"]["capability"]["roles"]["planner"]["obsolete"] = "ignored"
        self.assertEqual(replay(flow.log).autonomy, "delegated")
        override = {"actor": "User", "requestor": "User", "event": "user-override",
                    "details": {"user_statement": "Use Guided for this feature.", "rationale": "", "changes": [
                        {"target": "/autonomy_level", "previous": "delegated", "new": "guided"}]}}
        with TemporaryDirectory() as temporary:
            path = Path(temporary) / "task_log.json"
            path.write_text(json.dumps(flow.log), encoding="utf-8")
            invalid = deepcopy(override)
            invalid["details"]["extension"] = True
            with self.assertRaises(ValidationError):
                append_entry(path, invalid)
            self.assertEqual(json.loads(path.read_text(encoding="utf-8")), flow.log)
            updated = append_entry(path, override)
            self.assertEqual(updated["history"][:-1], flow.log["history"])
            self.assertEqual(replay(updated).autonomy, "guided")

    def test_checkbox_free_supersession_excludes_old_number(self):
        self.assertEqual(numbered_tasks("""- [x] 5. Process input.
- ~~6. Serialize output.~~
  Superseded by Tasks 9–10.
- [x] 7. Report results.
- [x] 8. Check reporting.
- [ ] 9. Prepare data model.
- [ ] 10. Serialize new output.
"""), {"5": True, "7": True, "8": True, "9": False, "10": False})


if __name__ == "__main__":
    unittest.main()
