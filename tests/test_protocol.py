from copy import deepcopy
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / ".codex/skills/orchestrator-flow/scripts"))
from workflow_artifacts import ValidationError, check_compatibility, validate_shape, validate_wrapper, workflow_version
from workflow_protocol import replay, resume_action
from flow_fixtures import Flow, complete_flow, disposition, finding, reference


class ProtocolTests(unittest.TestCase):
    def test_optional_collections_default_without_changing_captured_returns(self):
        from workflow_artifacts import load_schemas
        flow = complete_flow()
        schemas, _ = load_schemas()
        for entry in flow.log["history"]:
            for key in ("spec_change_wrapper", "change_wrapper", "spec_review_wrapper", "review_wrapper"):
                if key not in entry:
                    continue
                wrapper = entry[key]
                required = schemas[key.replace("_", "-")]["required"]
                for name in list(wrapper):
                    if name not in required and wrapper[name] in (None, []):
                        del wrapper[name]
                if "issue_details" in wrapper:
                    wrapper["issue_details"] = {}
                if entry["event"] in {"spec-reviewed", "code-reviewed"}:
                    for name in ("evidence", "repair_class", "scope_reason", "meaningful_change", "changed_surfaces"):
                        wrapper.pop(name, None)
        captured = deepcopy(flow.log)
        self.assertEqual(replay(flow.log).status, "implementation_complete")
        self.assertEqual(flow.log, captured)

    def test_consolidated_tasks_need_approval_and_current_decision_context(self):
        from test_recovery_and_reviews import feedback
        flow = Flow()
        for name in ("requirements", "design"):
            flow.spec_output(name)
            flow.approve(name)
        flow.spec_output("tasks", consolidated=True)
        pending = deepcopy(flow.log)
        flow.start_review("spec")
        self.rejected(flow, "no completed handoff")
        flow.log = pending
        request = feedback(flow)
        flow.approve("tasks")
        self.assertEqual(replay(flow.log).status, "spec_ready")
        self.assertEqual(replay(flow.log).next_action(), "start_planner_reentry")
        flow.start_spec_revision("User")
        # A revised handoff must carry the actual decision, not reuse stale consolidation.
        flow.spec_output("requirements")
        flow.log["history"][-1]["spec_change_wrapper"]["causes"] = [reference(request)]
        self.assertEqual(replay(flow.log).next_action(), "obtain_requirements_approval")

    def test_resume_uses_relevant_autonomy_and_assurance_at_planner_boundary(self):
        for target, value in (("/assurance_level", "maximum"), ("/autonomy_level", "guided")):
            with self.subTest(target=target):
                flow = Flow("basic")
                flow.spec_output("requirements")
                flow.approve("requirements")
                original = deepcopy(flow.log["history"])
                flow.override(target, value)
                result = resume_action(flow.log, {"delivery": "delivered", "invocation": "paused"})
                self.assertEqual(result["action"], "continue_planner_design")
                flow.spec_output("design")
                state = replay(flow.log)
                self.assertEqual(state.config, flow.configuration())
                self.assertEqual(flow.log["history"][:len(original)], original)
                self.assertEqual(state.cycles["spec"], 0)
                # An override does not bypass an outstanding document approval.
                waiting = Flow("basic")
                waiting.spec_output("requirements")
                waiting.override(target, value)
                result = resume_action(waiting.log, {"delivery": "delivered", "invocation": "paused"})
                self.assertEqual(result["action"], "obtain_requirements_approval")

    def test_approved_planner_document_continues_under_new_effort(self):
        flow = Flow("basic")
        flow.log["capability"]["roles"]["planner"]["reasoning_effort"] = "medium"
        flow.log["history"][0]["details"]["initial_configuration"] = flow.configuration()
        flow.spec_output("requirements")
        flow.spec_output("requirements")
        flow.approve("requirements")
        original = deepcopy(flow.log["history"])
        flow.override("/capability/roles/planner", {"model": "example-model", "reasoning_effort": "high"})
        action = resume_action(flow.log, {"delivery": "delivered", "invocation": "paused"})
        self.assertEqual(action["action"], "continue_planner_design")
        flow.spec_output("design")
        state = replay(flow.log)
        self.assertEqual(state.artifacts["requirements"]["version"], 2)
        self.assertEqual(state.approvals["requirements"]["event_id"], flow.approvals["requirements"])
        self.assertEqual(state.config, flow.configuration())
        self.assertEqual(state.active_context("Planner")["trigger_event_id"], "1")
        self.assertEqual(state.cycles["spec"], 0)
        self.assertEqual(state.errors, {})
        self.assertEqual(flow.log["history"][:len(original)], original)



    def test_helper_override_preserves_lead_and_changes_subsequent_assignment(self):
        flow = Flow()
        owner = flow.context("Planner")
        flow.override("/capability/roles/helpers", {"model": "helper-next", "reasoning_effort": "medium"})
        wrapper = flow.spec_output("requirements")
        state = replay(flow.log)
        self.assertEqual(state.active_context("Planner"), owner)
        self.assertEqual(state.config["capability"]["roles"]["helpers"]["model"], "helper-next")
        self.assertEqual(state.errors, {})

    def test_exploration_helpers_assignment_is_optional_and_overridable(self):
        explorer = {"model": "explorer-model", "reasoning_effort": "medium"}
        # Absent keeps the 2.0.0 meaning: the single helpers assignment covers exploration.
        self.assertNotIn("exploration_helpers", replay(complete_flow().log).config["capability"]["roles"])
        flow = Flow(platform="claude-code", exploration_helpers=explorer)
        roles = deepcopy(flow.log["capability"]["roles"])
        self.assertEqual(replay(flow.log).config["capability"]["roles"]["exploration_helpers"], explorer)
        validate_shape("repository-config", {"assurance_level": "standard", "capability_defaults": {"claude-code": roles}})
        # A configured assignment is a complete-role target; the test-runner assignment is unaffected.
        flow.override("/capability/roles/exploration_helpers", {"model": "explorer-next", "reasoning_effort": "low"})
        flow.spec_output("requirements")
        state = replay(flow.log)
        self.assertEqual(state.config["capability"]["roles"]["exploration_helpers"]["model"], "explorer-next")
        self.assertEqual(state.config["capability"]["roles"]["helpers"], roles["helpers"])

    def test_log_written_by_the_current_version_replays(self):
        flow = complete_flow()
        flow.log["workflow_version"] = workflow_version()
        self.assertEqual(replay(flow.log).status, "implementation_complete")

    def test_exploration_helpers_are_added_or_removed_with_complete_capability(self):
        explorer = {"model": "explorer-model", "reasoning_effort": "medium"}
        flow = Flow()
        flow.add("user-override", "User", "User", flow.log["status"], details={
            "changes": [{"target": "/capability/roles/exploration_helpers", "previous": explorer, "new": explorer}],
            "rationale": "Split exploration from test execution.", "user_statement": "Use a separate exploration helper."})
        self.rejected(flow, "/capability/roles/exploration_helpers is not configured")
        flow = Flow()
        added = deepcopy(flow.log["capability"])
        added["roles"]["exploration_helpers"] = explorer
        flow.override("/capability", added)
        self.assertEqual(replay(flow.log).config["capability"]["roles"]["exploration_helpers"], explorer)
        removed = deepcopy(added)
        del removed["roles"]["exploration_helpers"]
        flow.override("/capability", removed)
        self.assertNotIn("exploration_helpers", replay(flow.log).config["capability"]["roles"])
        overlapping = Flow(exploration_helpers=explorer)
        overlapping.add("user-override", "User", "User", overlapping.log["status"], details={"changes": [
            {"target": "/capability", "previous": deepcopy(overlapping.log["capability"]), "new": deepcopy(overlapping.log["capability"])},
            {"target": "/capability/roles/exploration_helpers", "previous": explorer, "new": explorer}],
            "rationale": "Overlapping change.", "user_statement": "Apply both."})
        self.rejected(overlapping, "Overlapping override targets")

    def test_inflight_review_survives_capability_change(self):
        flow = Flow("basic").finish_spec()
        flow.start_review("spec")
        original = flow.context("Architect")
        flow.override("/capability/roles/architect", {"model": "next-model", "reasoning_effort": "high"})
        flow.review_output("spec")
        self.assertEqual(replay(flow.log).active_context("Architect"), original)
        self.assertEqual(replay(flow.log).status, "spec_approved")


    def rejected(self, flow, message=None):
        with self.assertRaises(ValidationError) as caught:
            replay(flow.log)
        if message:
            self.assertIn(message, str(caught.exception))

    def test_complete_flows_at_each_assurance_and_autonomy(self):
        for assurance in ("basic", "standard", "maximum"):
            for autonomy in ("guided", "delegated", "proactive"):
                with self.subTest(assurance=assurance, autonomy=autonomy):
                    flow = complete_flow(assurance, autonomy)
                    state = replay(flow.log)
                    self.assertEqual(state.status, "implementation_complete")
                    self.assertEqual(len(state.approvals), 3 if autonomy == "guided" else 0)
                    self.assertEqual(state.artifacts["tasks"]["version"], 1)
                    self.assertEqual(resume_action(flow.log, {"delivery": "delivered"})["action"], "finish_final_checkpoint_then_squash_message")

    def test_delivered_prefixes_resume_at_expected_workflow_boundaries(self):
        flow = complete_flow()
        expected = [
            ("initial Planner invocation", "invoke_recorded_role"),
            ("requirements draft", "obtain_requirements_approval"),
            ("requirements approval", "continue_planner_design"),
            ("design draft", "obtain_design_approval"),
            ("design approval", "continue_planner_tasks"),
            ("tasks draft", "obtain_tasks_approval"),
            ("tasks approval", "start_architect_review"),
            ("Architect invocation", "invoke_recorded_role"),
            ("Architect acceptance", "obtain_coding_authorization"),
            ("coding authorization", "start_coder"),
            ("Coder invocation", "invoke_recorded_role"),
            ("consolidated implementation", "start_reviewer_review"),
            ("Reviewer invocation", "invoke_recorded_role"),
            ("Reviewer acceptance", "obtain_final_user_acceptance"),
            ("final user acceptance", "finish_final_checkpoint_then_squash_message"),
        ]
        # Keep every prefix covered if the complete-flow fixture gains a boundary.
        self.assertEqual(len(flow.log["history"]), len(expected))
        for length, (boundary, action) in enumerate(expected, start=1):
            with self.subTest(boundary=boundary):
                log = deepcopy(flow.log)
                log["history"] = log["history"][:length]
                log["status"] = log["history"][-1]["status"]
                observations = {"delivery": "delivered", "invocation": "not_started"}
                self.assertEqual(resume_action(log, observations)["action"], action)

    def test_initialization_cannot_be_completion(self):
        flow = complete_flow()
        flow.log["history"] = [flow.log["history"][-1]]
        flow.log["history"][0]["id"] = "1"
        self.rejected(flow)

    def test_no_artifact_planner_question_then_first_real_draft(self):
        flow = Flow()
        flow.spec_output()
        flow.log["history"][-1]["spec_change_wrapper"]["questions"] = ["Which inaccessible project is the requested input for?"]
        before = deepcopy(flow.log)
        self.assertEqual(replay(before).next_action(), "obtain_planner_clarification")
        self.assertFalse(replay(before).approvals)
        self.assertIsNone(before["history"][-1]["spec_change_wrapper"]["checkpoint_commit"])
        flow.spec_output("requirements")
        self.assertEqual(replay(flow.log, previous=before).next_action(), "obtain_requirements_approval")
        flow.log["history"][-1]["spec_change_wrapper"]["checkpoint_commit"] = None
        self.rejected(flow, "published checkpoint")

    def test_recovered_returns_and_approvals_validate_before_recording_once(self):
        flow = Flow()
        original = deepcopy(flow.log)
        flow.spec_output("requirements")
        output = deepcopy(flow.log["history"][-1])
        observed = {"delivery": "delivered", "unrecorded_output": output}
        self.assertEqual(resume_action(original, observed)["action"], "record_recovered_output")
        self.assertEqual(len(original["history"]), 1)
        self.assertEqual(resume_action(flow.log, observed)["action"], "obtain_requirements_approval")
        with self.assertRaises(ValidationError):
            resume_action(flow.log, {**observed, "unrecorded_output": {**output, "requestor": "Coder"}})
        before_approval = deepcopy(flow.log)
        flow.approve("requirements")
        approval = deepcopy(flow.log["history"][-1])
        self.assertEqual(resume_action(before_approval, {"delivery": "delivered", "unrecorded_approval": approval})["action"], "record_recovered_approval")
        self.assertEqual(resume_action(before_approval, {**observed, "unrecorded_approval": approval})["action"],
                         "record_recovered_approval")
        with self.assertRaisesRegex(ValidationError, "actual role return"):
            resume_action(before_approval, {"delivery": "delivered", "unrecorded_output": approval})
        approval["details"]["version"] += 1
        with self.assertRaises(ValidationError):
            resume_action(before_approval, {"delivery": "delivered", "unrecorded_approval": approval})
        for bad in ({"path": "saved-wrapper.json"}, {**output, "spec_change_wrapper": {"status": "done"}}):
            with self.assertRaises(ValidationError):
                resume_action(original, {"delivery": "delivered", "unrecorded_output": bad})

    def test_repeated_progress_uses_current_liveness_and_a_distinct_return_can_recur(self):
        flow = Flow(autonomy="proactive").finish_spec()
        flow.review("spec")
        flow.start_coding()
        flow.code_output(consolidated=False)
        first = deepcopy(flow.log["history"][-1])
        redelivery = {**first, "id": flow.next_id}
        for liveness, expected in (("running", "recover_running_invocation"), ("paused", "continue_existing_role_context"),
                                   ("unknown", "establish_invocation_liveness")):
            with self.subTest(liveness=liveness):
                observations = {"delivery": "delivered", "invocation": liveness, "unrecorded_output": redelivery}
                self.assertEqual(resume_action(flow.log, observations)["action"], expected)

        flow.code_output(consolidated=False)
        flow.log["history"][-1]["details"]["summary"] = "A different check is now running."
        observations = {"delivery": "delivered", "invocation": "running"}
        self.assertEqual(resume_action(flow.log, {**observations, "unrecorded_output": first})["action"],
                         "recover_running_invocation")
        current_turn = {**first, "id": flow.next_id}
        self.assertEqual(resume_action(flow.log, {**observations, "unrecorded_output": current_turn})["action"],
                         "record_recovered_output")

    def test_already_recorded_review_uses_the_current_coding_gate(self):
        flow = Flow(autonomy="delegated").finish_spec()
        flow.review("spec")
        review = deepcopy(flow.log["history"][-1])
        redelivery = {**review, "id": flow.next_id, "timestamp": "2026-10-01T00:00:00Z"}
        observed = {"delivery": "delivered", "unrecorded_output": redelivery}
        self.assertEqual(resume_action(flow.log, observed)["action"], "obtain_coding_authorization")
        flow.authorize()
        redelivery["id"] = flow.next_id
        original = deepcopy(flow.log)
        self.assertEqual(resume_action(flow.log, observed)["action"], "start_coder")
        redelivery["timestamp"] = "invalid"
        with self.assertRaises(ValidationError):
            resume_action(flow.log, observed)
        self.assertEqual(flow.log, original)

    def test_progress_preserves_planner_provenance_and_does_not_mutate_input(self):
        flow = Flow().finish_spec()
        flow.review("spec")
        flow.authorize()
        flow.start_coding()
        before = replay(flow.log)
        for _ in range(2):
            flow.code_output(consolidated=False, progress=True)
        original = deepcopy(flow.log)
        state = replay(flow.log)
        self.assertEqual(flow.log, original)
        self.assertEqual(state.produced, before.produced)
        self.assertEqual(state.approvals, before.approvals)
        self.assertEqual(state.artifacts, before.artifacts)
        flow.code_output(progress=True)
        flow.log["history"][-1]["change_wrapper"]["artifact_changes"][0]["current_version"] += 1
        self.rejected(flow, "preserves its content version")

    def test_maximum_evidence_survives_lowering_and_restoring_both_stages(self):
        flow = complete_flow("maximum")
        flow.log["history"].pop()
        flow.log["status"] = "code_approved"
        for level in ("standard", "maximum"):
            flow.override("/assurance_level", level)
            self.assertEqual(replay(flow.log).assurance_gaps, set())
        self.assertEqual(replay(flow.log).next_action(), "obtain_final_user_acceptance")

    def test_return_cannot_claim_higher_assurance_than_its_review(self):
        flow = Flow("basic").finish_spec()
        flow.start_review("spec")
        flow.override("/assurance_level", "maximum")
        flow.review_output("spec")
        flow.log["history"][-1]["spec_review_wrapper"]["assurance_level"] = "maximum"
        self.rejected(flow, "assurance basis")

    def test_coordination_preserves_assignment_without_fabricating_completion(self):
        flow = Flow().finish_spec()
        flow.review("spec")
        flow.authorize()
        flow.start_coding()
        flow.add("coding-updated", "Coder", "Planner", "coding_in_progress", details={
            "invocation": flow.context("Coder"), "summary": "The approved offline work can continue.",
            "task_progress": [], "blockers": [], "references": []})
        result = resume_action(flow.log, {"delivery": "delivered", "invocation": "paused"})
        self.assertEqual(result["action"], "continue_existing_role_context")
        self.assertNotIn("code", replay(flow.log).outputs)
        flow.code_output()
        self.assertEqual(replay(flow.log).next_action(), "start_reviewer_review")

    def test_partial_artifacts_and_repeat_drafts(self):
        flow = Flow()
        first = flow.spec_output("requirements")
        self.assertIsNone(first["artifacts"]["design"])
        flow.spec_output("requirements", "editorial")
        self.assertEqual(replay(flow.log).artifacts["requirements"]["version"], 2)
        self.assertEqual(resume_action(flow.log, {"delivery": "delivered"})["action"], "obtain_requirements_approval")

    def test_dependent_draft_requires_upstream_approval(self):
        flow = Flow()
        flow.spec_output("requirements")
        flow.spec_output("design")
        self.rejected(flow, "Establish requirements")

    def test_stale_approval_and_unrecorded_change_rejected(self):
        flow = Flow()
        flow.spec_output("requirements")
        flow.spec_output("requirements")
        flow.approve("requirements")
        flow.log["history"][-1]["details"]["version"] = 1
        self.rejected(flow, "stale")
        flow = Flow().finish_spec()
        flow.log["history"][-2]["spec_change_wrapper"]["artifacts"]["requirements"]["version"] = 2
        self.rejected(flow, "Unrecorded")

    def test_editorial_and_progress_preserve_real_approval_basis(self):
        flow = Flow()
        flow.spec_output("requirements")
        flow.approve("requirements")
        original = deepcopy(replay(flow.log).approvals)
        flow.spec_output("requirements", "editorial")
        self.assertEqual(replay(flow.log).approvals, original)
        flow.log["history"][-1]["spec_change_wrapper"]["artifact_changes"][0]["approval_basis_ref"] = None
        self.rejected(flow, "approval basis")

    def test_overrides_preserve_phase_and_reject_false_previous(self):
        flow = Flow()
        flow.spec_output("requirements")
        capability = {**deepcopy(flow.log["capability"]), "platform": "claude-code"}
        flow.override("/capability", capability)
        state = replay(flow.log)
        self.assertEqual(state.config["capability"], capability)
        self.assertEqual(state.config["assurance_level"], "standard")
        flow.override("/assurance_level", "basic")
        flow.override("/autonomy_level", "guided")
        state = replay(flow.log)
        self.assertEqual(state.status, "spec_in_progress")
        self.assertEqual(state.next_action(), "obtain_requirements_approval")
        flow.log["history"][-2]["details"]["changes"][0]["previous"] = "maximum"
        self.rejected(flow, "previous")

    def test_invalid_configuration_override_and_effective_snapshot(self):
        flow = Flow()
        flow.override("/assurance_level", "basic")
        flow.log["assurance_level"] = "maximum"
        self.rejected(flow, "configuration disagrees")
        flow = Flow()
        flow.override("/capability/roles/helpers", {"model": "platform_default", "reasoning_effort": "not_supported"})
        self.rejected(flow, "acknowledged_limitations")

    def test_coding_has_a_distinct_user_authorization(self):
        flow = Flow().finish_spec()
        flow.review("spec")
        self.assertEqual(replay(flow.log).next_action(), "obtain_coding_authorization")
        flow.authorize(decision="deferred")
        self.assertEqual(replay(flow.log).status, "spec_approved")
        self.assertEqual(replay(flow.log).next_action(), "obtain_coding_authorization")
        flow.authorize()
        flow.start_coding()
        self.assertEqual(replay(flow.log).status, "coding_in_progress")

    def test_spec_repair_and_user_exception(self):
        flow = Flow().finish_spec()
        flow.start_review("spec")
        fid = "S-" + flow.contexts["Architect"]["trigger_event_id"] + "-1"
        flow.review_output("spec", issues={"must_fix": [finding(fid)], "should_fix": [], "nit": []}, accepted="false")
        self.assertEqual(replay(flow.log).next_action(), "start_planner_revision")
        flow.user_dispositions("spec", [disposition(fid, "accept_limitation")], accepted="true")
        state = replay(flow.log)
        self.assertEqual(state.status, "spec_approved")
        self.assertEqual(set(state.known_issues()), {fid})

    def test_conditional_with_undispositioned_must_fix_is_invalid(self):
        flow = Flow().finish_spec()
        flow.start_review("spec")
        fid = "S-" + flow.contexts["Architect"]["trigger_event_id"] + "-1"
        flow.review_output("spec", issues={"must_fix": [finding(fid)], "should_fix": [], "nit": []}, accepted="conditional")
        self.rejected(flow, "Acceptance must be false")

    def test_repair_cycle_count_and_basic_limit(self):
        flow = Flow("basic").finish_spec()
        flow.start_review("spec")
        fid = "S-" + flow.contexts["Architect"]["trigger_event_id"] + "-1"
        issues = {"must_fix": [finding(fid)], "should_fix": [], "nit": []}
        flow.review_output("spec", issues=issues, accepted="false")
        flow.user_dispositions("spec", [disposition(fid)])
        flow.start_spec_revision()
        flow.spec_output("requirements")
        flow.approve("requirements")
        flow.spec_output(consolidated=True)
        flow.review("spec", issues=issues, accepted="false", scope="focused")
        flow.user_dispositions("spec", [disposition(fid)])
        state = replay(flow.log)
        self.assertEqual(state.cycles, {"spec": 1, "code": 0})
        self.assertEqual(state.next_action(), "obtain_repair_cycle_authorization")
        flow.authorize("repair_cycle", phase="spec")
        self.assertEqual(replay(flow.log).next_action(), "start_planner_revision")

    def test_success_after_repair_does_not_prompt_for_another_cycle(self):
        flow = Flow("basic").finish_spec()
        flow.start_review("spec")
        fid = "S-" + flow.contexts["Architect"]["trigger_event_id"] + "-1"
        flow.review_output("spec", issues={"must_fix": [finding(fid)], "should_fix": [], "nit": []}, accepted="false")
        flow.user_dispositions("spec", [disposition(fid)])
        flow.start_spec_revision()
        flow.spec_output("requirements")
        flow.approve("requirements")
        flow.spec_output(consolidated=True)
        flow.review("spec", resolved=[fid], scope="focused")
        self.assertEqual(replay(flow.log).next_action(), "obtain_coding_authorization")

    def test_initial_reviews_full_and_maximum_cannot_reuse_research(self):
        flow = Flow().finish_spec()
        flow.review("spec", scope="focused")
        self.rejected(flow, "complete coverage")
        flow = Flow("maximum").finish_spec()
        flow.review("spec", freshness="reused")
        self.rejected(flow, "cannot merely reuse")
        for level in ("basic", "standard"):
            flow = Flow(level).finish_spec()
            flow.review("spec", freshness="reused")
            self.assertEqual(replay(flow.log).status, "spec_approved")

    def test_assurance_increase_does_not_silently_reuse_acceptance(self):
        flow = Flow("basic").finish_spec()
        flow.review("spec")
        flow.override("/assurance_level", "maximum")
        self.assertEqual(replay(flow.log).next_action(), "review_assurance_gap_spec")
        flow.authorize()
        self.rejected(flow, "current assurance")

    def test_wrong_actor_requestor_and_duplicate_event_id(self):
        flow = complete_flow()
        flow.log["history"][8]["requestor"] = "User"
        self.rejected(flow, "actor/requestor")
        flow = complete_flow()
        flow.log["history"][3]["id"] = "2"
        self.rejected(flow, "contiguous")

    def test_only_structured_references_are_validated(self):
        flow = Flow().finish_spec()
        wrapper = flow.log["history"][-2]["spec_change_wrapper"]
        wrapper["summary"] = "Use spec_review_wrapper from history entries 2, 4; history entry 900 is prose."
        replay(flow.log)
        wrapper["causes"] = [reference("2", "spec_review_wrapper")]
        self.rejected(flow, "does not contain")
        wrapper["causes"] = [reference("900")]
        self.rejected(flow, "Unknown/forward")

    def test_history_append_only_and_final_acceptance(self):
        flow = complete_flow()
        previous = deepcopy(flow.log)
        previous["history"][0]["details"]["request"] = "Different original request"
        with self.assertRaises(ValidationError):
            replay(flow.log, previous=previous)
        flow.log["history"][-1]["details"]["user_statement"] = ""
        self.rejected(flow)

    def test_failed_and_uncertain_delivery_override_normal_resumption(self):
        flow = complete_flow()
        self.assertEqual(resume_action(flow.log, {"delivery": "failed"})["action"], "obtain_checkpoint_recovery_direction")
        self.assertEqual(resume_action(flow.log, {"delivery": "uncertain"})["action"], "obtain_checkpoint_outcome_direction")

    def test_running_and_completed_invocations_are_recovered(self):
        flow = Flow()
        self.assertEqual(resume_action(flow.log, {"delivery": "delivered", "invocation": "running"})["action"], "recover_running_invocation")
        self.assertEqual(resume_action(flow.log, {"delivery": "delivered", "invocation": "completed"})["action"], "record_recovered_output")
        self.assertEqual(resume_action(flow.log, {"delivery": "delivered", "invocation": "paused"})["action"], "continue_existing_role_context")
        flow.finish_spec()
        flow.review("spec")
        flow.authorize()
        flow.start_coding()
        self.assertEqual(resume_action(flow.log, {"delivery": "delivered", "invocation": "completed"})["action"], "recover_cumulative_coder_output")

    def test_check_failure_cannot_be_hidden_by_completion(self):
        flow = Flow().finish_spec()
        flow.review("spec")
        flow.authorize()
        flow.start_coding()
        flow.code_output()
        flow.log["history"][-1]["change_wrapper"]["checks"][0]["status"] = "fail"
        self.rejected(flow, "has not passed")

    def test_version_support_is_not_exact_version_only(self):
        for writer, reader in (("2.0.0", "2.0.1"), ("2.0.0", "2.1.0"), ("2.1.0", "2.1.1")):
            check_compatibility(writer, reader)
        for writer, reader in ((None, "2.0.0"), ("1.0.0", "2.0.0"), ("2.1.0", "2.0.0"), ("3.0.0", "3.0.0")):
            with self.assertRaises(ValidationError):
                check_compatibility(writer, reader)
        legacy = complete_flow().log
        legacy["workflow_version"] = "2.0.0"
        self.assertEqual(replay(legacy, reader_version="2.1.0").status, "implementation_complete")

    def test_repository_config_accepts_optional_autonomy_and_rejects_invalid_values(self):
        flow = Flow()
        config = {"assurance_level": "basic", "capability_defaults": {"codex": flow.log["capability"]["roles"]}}
        validate_shape("repository-config", config)
        config["autonomy_level"] = "delegated"
        validate_shape("repository-config", config)
        config["autonomy_level"] = "automatic"
        with self.assertRaises(ValidationError):
            validate_shape("repository-config", config)

    def test_schema_rejects_malformed_events_and_settings(self):
        for defect in ("timestamp", "two_payloads", "assurance", "unsupported_model_marker", "pending_action", "missing_version"):
            flow = Flow()
            entry = flow.log["history"][0]
            if defect == "timestamp":
                entry["timestamp"] = "2026-09-30T12:00:00-04:00"
            elif defect == "two_payloads":
                entry["change_wrapper"] = {}
            elif defect == "assurance":
                flow.log["assurance_level"] = "automatic"
            elif defect == "unsupported_model_marker":
                flow.log["capability"]["roles"]["planner"]["model"] = "not_supported"
            elif defect == "pending_action":
                flow.log["pending_action"] = "start coding"
            else:
                del flow.log["workflow_version"]
            with self.subTest(defect=defect), self.assertRaises(ValidationError):
                replay(flow.log, new=True)


if __name__ == "__main__":
    unittest.main()
