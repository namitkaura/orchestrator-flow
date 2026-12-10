"""Pure v2 history validation/replay; never dispatches agents or changes files/Git."""
from __future__ import annotations

from copy import deepcopy

from workflow_artifacts import (ValidationError, all_findings, capability_assignments, check_compatibility, execution_provider,
                                json_values_equal, readable_log, require, validate_capability, validate_shape, validate_wrapper,
                                validate_progress, work_scope, validate_review_scope, workflow_version, version_tuple)

ARTIFACTS = ("requirements", "design", "tasks")
LEVELS = {"basic": 0, "standard": 1, "maximum": 2}
DEFAULT_AUTONOMY = "delegated"
ADAPTIVE_VERSION = (2, 4, 0)
SETTLED = {"defer", "accept_limitation", "reject"}
WRAPPERS = {"spec-updated": "spec_change_wrapper",
            "spec-reviewed": "spec_review_wrapper",
            "coding-complete": "change_wrapper", "coding-phase-complete": "change_wrapper", "code-reviewed": "review_wrapper"}
REFERENCE_EVENTS = {
    "spec_review": {"spec-reviewed"}, "code_review": {"code-reviewed"},
    "approval": {"spec-artifact-approved"}, "authorization": {"user-authorization-recorded"},
    "override": {"user-override"},
}


def relative_path(value):
    require(isinstance(value, str) and value and not value.startswith("/") and
            "\\" not in value and ":" not in value and not any(ord(c) < 32 for c in value) and
            all(part not in {"", ".", ".."} for part in value.split("/")),
            "Paths must be contained workspace-relative POSIX paths without traversal")
    return value


def validate_feature_directory(directory, feature):
    relative_path(directory)
    suffix = ".docs/specs/" + feature
    require(directory == suffix or directory.endswith("/" + suffix), "Feature directory must match feature identity")
    return directory


def feature_directory(log, event_id=None):
    """Effective directory at a recorded event boundary, without rewriting history."""
    relocations = [e for e in log["history"] if e["event"] == "feature-relocated"]
    directory = relocations[0]["details"]["from_dir"] if relocations else log["feature_dir"]
    for entry in relocations:
        if event_id is not None and int(entry["id"]) > int(event_id):
            break
        directory = entry["details"]["to_dir"]
    return directory


def log_locations(log):
    return list(dict.fromkeys([feature_directory(log, 0)] +
                [e["details"]["to_dir"] for e in log["history"] if e["event"] == "feature-relocated"]))


def activation_entry(history, trigger):
    """Resolve a logical start or its latest continuation in this history prefix."""
    return next((entry for entry in reversed(history) if entry["id"] == trigger
                 or entry["event"] == "coding-started" and
                 entry["details"].get("continuation_ref", {}).get("event_id") == trigger), None)


def matching_return(history, value):
    """Check the latest lead return, and any matching yield from before Coder resumed."""
    context = value.get("context") or value.get("invocation")
    if not isinstance(context, dict):
        return None
    role = context.get("role")
    returns = (entry for entry in reversed(history) if entry["actor"] == role and
               (entry["event"] in WRAPPERS or entry["event"] == "coding-updated"))
    latest = next(returns, None)
    if latest and json_values_equal(latest[WRAPPERS.get(latest["event"], "details")], value):
        return latest["id"]
    if role == "Coder" and value.get("yielded") is True:
        start = activation_entry(history, context.get("trigger_event_id"))
        if start and "continuation_ref" in start.get("details", {}):
            return next((entry["id"] for entry in returns if entry["event"] == "coding-updated"
                         and int(entry["id"]) < int(start["id"]) and json_values_equal(entry["details"], value)), None)
    return None


def version_at(log, event_count):
    transitions = [e for e in log["history"] if e["event"] == "workflow-version-advanced"]
    for entry in reversed(transitions):
        if int(entry["id"]) <= event_count:
            return entry["details"]["to_version"]
    return transitions[0]["details"]["from_version"] if transitions else log["workflow_version"]


def check_reference(reference, entries):
    target = entries.get(reference["event_id"])
    require(target is not None, f"Unknown/forward history reference {reference['event_id']}")
    kind = reference["kind"]
    if kind in REFERENCE_EVENTS:
        require(target["event"] in REFERENCE_EVENTS[kind], f"History {target['id']} is not {kind}")
    elif kind.endswith("_wrapper"):
        require(kind in target, f"History {target['id']} does not contain {kind}")
    return target


def check_references(value, entries):
    if isinstance(value, dict):
        if set(value) == {"event_id", "kind"}:
            check_reference(value, entries)
        else:
            for child in value.values():
                check_references(child, entries)
    elif isinstance(value, list):
        for child in value:
            check_references(child, entries)


class Replay:
    def __init__(self, log):
        self.log = log
        self.version = version_at(log, 0)
        self.directory = feature_directory(log, 0)
        self.directories = [self.directory]
        self.entries = {}
        self.status = None
        self.config = None
        self.config_ref = None
        self.autonomy_ref = None
        self.configurations = {}
        self.artifacts = dict.fromkeys(ARTIFACTS)
        self.produced = {}
        self.approvals = {}
        self.delegated_artifacts = set()
        self.starts = {}
        self.errors = {}
        self.contexts = {}
        self.review_configurations = {}
        self.review_artifacts = {}
        self.inflight = None
        self.outputs = {}
        self.reviews = {}
        self.findings = {}
        self.dispositions = {}
        self.authorizations = {}
        self.cycles = {"spec": 0, "code": 0}
        self.cycle_bases = {}
        self.run_bases = {}
        self.repair_loop_starts = {}
        self.extra_cycles = {"spec": 0, "code": 0}
        self.repair_pending = {"spec": False, "code": False}
        self.review_runs = {"spec": [], "code": []}
        self.assurance_gaps = set()
        self.scope_epoch = 0
        self.coding_authorization = None
        self.activated_authority = None
        self.paused = False
        self.last_error = None
        self.pending_reentry = None
        self.coder_resume = None
        self.review_returns = {}
        self.review_return_scopes = {}
        self.phases = []
        self.plan_ref = None
        self.current_scope = {"kind": "feature"}
        self.phase_coders = {}
        self.coder_assignments = {}
        self.completed_phases = set()
        self.historical_completed_phases = set()
        self.assessments = []
        self.accepted_reviews = set()
        self.review_epochs = {}

    @property
    def autonomy(self):
        return self.config.get("autonomy_level", DEFAULT_AUTONOMY)

    def begin_reentry(self, role, reference):
        pending = self.pending_reentry
        require(pending and reference == {"event_id": pending["id"], "kind": "event"}
                and pending["details"]["target"] == role, "Start must cite the pending redirect for this role")
        require(self.inflight is None, "Recover or obtain a coherent yield from the active assignment first")
        require(self.reentry_direction(pending), "Redirect requires the user's direction")
        self.remember_unfinished_coder(self.status)
        self.pending_reentry = None
        return pending

    def remember_unfinished_coder(self, status):
        if (status in {"coding_in_progress", "blocked"} and "Coder" in self.starts
                and self.current_scope.get("phase_id") not in self.completed_phases):
            self.coder_resume = self.starts["Coder"]["trigger_event_id"]

    def reentry_target(self):
        return self.pending_reentry["details"]["target"] if self.pending_reentry else None

    def reentry_direction(self, pending):
        decisions = [a for a in self.authorizations.values()
                     if a["kind"] == "external_operation" and a["operation"] == "resolve-stage-reentry"
                     and a["scope"] == pending["id"]]
        if decisions:
            return decisions[-1]["decision"] == "granted"
        return pending["requestor"] == "User" or self.autonomy != "guided"

    def reset_guided_allowance(self, stage):
        self.initialize_stage(stage)
        self.cycle_bases[stage] = self.cycles[stage]
        self.run_bases[stage] = len(self.review_runs[stage])
        self.extra_cycles[stage] = 0
        self.repair_pending[stage] = False
        self.repair_loop_starts[stage] = len(self.entries) + 1

    def coding_basis(self):
        decision = self.authorizations.get(self.coding_authorization, {})
        if decision.get("decision") in {"denied", "deferred"}:
            return None
        if decision.get("decision") == "granted" and decision["scope_epoch"] == self.scope_epoch:
            return {"event_id": self.coding_authorization, "kind": "authorization"}
        if self.activated_authority and self.activated_authority[0] == self.scope_epoch:
            return self.activated_authority[1]
        if self.autonomy == "proactive" and version_tuple(self.version) >= ADAPTIVE_VERSION:
            return {"event_id": self.autonomy_ref, "kind": "event"}
        return None

    def same_artifacts(self, left, right):
        def effective(snapshot):
            result = deepcopy(snapshot)
            for name, artifact in result.items():
                if artifact and artifact["ref"] in {d + "/" + name + ".md" for d in self.directories}:
                    artifact["ref"] = self.directory + "/" + name + ".md"
            return result
        return effective(left) == effective(right)

    def stage(self, scope):
        if scope["kind"] == "feature":
            return "code"
        current = next((p for p in self.phases if p["id"] == scope["phase_id"]), None)
        require(current is not None, "Unknown phase identity")
        if self.plan_ref != scope["plan_ref"]:
            source = check_reference(scope["plan_ref"], self.entries).get("spec_change_wrapper", {})
            recorded = next((p for p in source.get("implementation_phases", []) if p["id"] == scope["phase_id"]), None)
            require(scope["plan_ref"]["kind"] == "spec_change_wrapper" and source.get("output_kind") == "consolidated"
                    and recorded and recorded["task_ids"] == current["task_ids"],
                    "Historical phase scope no longer matches the approved task ownership")
        return "phase:" + scope["phase_id"]

    @staticmethod
    def family(stage):
        return "spec" if stage == "spec" else "code"

    def review_stage(self, reference):
        review = check_reference(reference, self.entries)
        require(review["event"] in {"spec-reviewed", "code-reviewed"}, "Reference must identify a review")
        scope = work_scope(review.get("review_wrapper", {}))
        return "spec" if review["event"] == "spec-reviewed" else "code" if scope["kind"] == "feature" else "phase:" + scope["phase_id"]

    def level(self, stage, config=None):
        level = (config or self.config)["assurance_level"]
        return {"basic": None, "standard": "basic", "maximum": "standard"}[level] if stage.startswith("phase:") else level

    def initialize_stage(self, stage):
        self.cycles.setdefault(stage, 0)
        self.extra_cycles.setdefault(stage, 0)
        self.repair_pending.setdefault(stage, False)
        self.review_runs.setdefault(stage, [])

    def source_wrapper(self, stage):
        return self.entries[self.outputs[stage]]["spec_change_wrapper" if stage == "spec" else "change_wrapper"]

    def refresh_gaps(self):
        """Derive sufficiency from all accepted applicable evidence, not overrides."""
        gaps = set()
        stages = set(self.reviews) | {"phase:" + p["id"] for p in self.phases[:-1] if p["id"] in self.completed_phases}
        for stage in stages:
            required = self.level(stage)
            if required is None:
                continue
            source = self.source_wrapper(stage)
            sufficient = False
            for event_id in self.accepted_reviews:
                entry = self.entries[event_id]
                wrapper = entry.get("spec_review_wrapper", entry.get("review_wrapper"))
                candidate_stage = self.review_stage({"event_id": event_id, "kind": "event"})
                if candidate_stage != stage or LEVELS[wrapper["assurance_level"]] < LEVELS[required]:
                    continue
                reviewed = self.reviewed_source(wrapper)
                applicable = (reviewed["checkpoint_commit"] == source["checkpoint_commit"]
                              and self.same_artifacts(self.review_artifacts[wrapper["context"]["trigger_event_id"]], self.artifacts))
                for assessment in self.assessments:
                    if assessment["review_ref"]["event_id"] == event_id and assessment["source_ref"]["event_id"] == self.outputs[stage]:
                        applicable = assessment["conclusion"] == "applicable" and self.same_artifacts(assessment["reviewed_artifacts"], self.artifacts) and assessment["current_commit"] == source["checkpoint_commit"]
                sufficient |= applicable
            if not sufficient:
                gaps.add(stage)
        self.assurance_gaps = gaps

    def phase_ready(self, phase_id):
        stage = "phase:" + phase_id
        return phase_id in self.completed_phases and (self.level(stage) is None or
            stage in self.reviews and stage not in self.assurance_gaps and self.result(stage) == "true")

    def pair(self, entry, actor, requestor):
        require(entry["actor"] == actor and entry["requestor"] == requestor,
                f"{entry['event']}: expected actor/requestor {actor}/{requestor}")

    def configuration_at(self, event_id):
        reference = max((ref for ref in self.configurations if int(ref) <= int(event_id)), key=int)
        return self.configurations[reference]

    def role_recovery_gate(self, context):
        failures = self.errors.get(context["trigger_event_id"], [])
        if not failures:
            return None
        attempt = len(failures) + 1
        decisions = [a for a in self.authorizations.values() if a["kind"] == "external_operation"
                     and a["operation"] == "continue-role" and a["scope"] == context["trigger_event_id"]]
        latest = decisions[-1] if decisions else None
        if latest and latest["decision"] != "granted":
            return "obtain_role_failure_direction"
        directed = latest and attempt <= latest["attempt_ceiling"]
        if latest and not directed:
            return "obtain_role_failure_direction"
        last = failures[-1]
        category = (last.get("helper") or {}).get("category", last["category"])
        if category in {"model_unavailable", "usage_limit"}:
            assigned_role = last["helper"].get("assignment", "helpers") if last.get("helper") else context["role"].lower()
            failed_context = last["invocation"]
            failed_id = next(e["id"] for e in reversed(list(self.entries.values()))
                             if e["event"] == "subagent-error" and e["details"]["invocation"]["trigger_event_id"] == context["trigger_event_id"])
            old = self.assignment(self.configuration_at(failed_id), assigned_role, failed_context)
            if last.get("helper"):
                old["platform"] = last["helper"].get("provider", old["platform"])
                old["assignment"] = {k: last["helper"][k] for k in ("model", "reasoning_effort")}
            changed = old != self.assignment(self.config, assigned_role, failed_context)
            if not changed and not directed:
                return "obtain_model_direction"
        if attempt > 3 and not directed:
            return "obtain_role_failure_direction"
        return None

    def assignment(self, config, role, context=None):
        capability = config["capability"]
        roles = capability["roles"]
        # An absent exploration assignment keeps the 2.0.0 meaning: helpers covers exploration.
        assignment = roles.get("exploration_helpers", roles["helpers"]) if role.lower() == "exploration_helpers" else roles[role.lower()]
        if role.lower() == "reviewer" and context:
            start = self.entries.get(context["trigger_event_id"], {}).get("details", {})
            if work_scope(start)["kind"] == "phase":
                assignment = capability.get("stage_assignments", {}).get("intermediate_reviewer")
        settings = {k: v for k, v in assignment.items() if k != "provider"} if assignment is not None else None
        return {"platform": execution_provider(capability, assignment), "assignment": settings}

    def validate_configuration(self):
        validate_capability(self.config)
        require(version_tuple(self.version) >= (2, 2, 0) or
                all("provider" not in a for a in capability_assignments(self.config["capability"])),
                "Execution provider selection requires workflow version 2.2.0 or newer")

    def active_context(self, role):
        return self.contexts[self.starts[role]["trigger_event_id"]]

    def context(self, context, role, starting=False, entry=None):
        require(context is not None and context["role"] == role, "Invocation role mismatch")
        trigger = context["trigger_event_id"]
        if starting:
            require(trigger == entry["id"] and context["attempt"] == 1,
                    "A new logical invocation uses its start event and attempt 1")
            self.starts[role] = deepcopy(context)
            if role in {"Architect", "Reviewer"}:
                self.review_configurations[trigger] = {"assurance_level": self.config["assurance_level"]}
                self.review_artifacts[trigger] = deepcopy(self.artifacts)
            self.inflight = role
        else:
            require(role in self.starts and trigger == self.starts[role]["trigger_event_id"],
                    "Output belongs to a different invocation")
            failures = self.errors.get(trigger, [])
            require(context["attempt"] == len(failures) + 1, "Invocation attempt is duplicated or skips recovery")
            if failures:
                require(self.role_recovery_gate(context) is None, f"Role retry gate: {self.role_recovery_gate(context)}")
        self.contexts[trigger] = deepcopy(context)
        return context

    def spec_ready(self, source=None):
        if source is None:
            source = self.source_wrapper("spec") if "spec" in self.outputs else {}
        return (self.planning_gates_met() and source.get("output_kind") == "consolidated"
                and self.same_artifacts(source["artifacts"], self.artifacts) and not source.get("questions"))

    def reviewed_source(self, wrapper):
        reference = wrapper["reviewed_output_ref"]
        return self.entries[reference["event_id"]][reference["kind"]]

    def planning_gates_met(self):
        return all(self.artifacts[name] and not self.needs_approval(name) for name in ARTIFACTS)

    def needs_approval(self, name):
        if version_tuple(self.version) < ADAPTIVE_VERSION:
            return name not in self.approvals
        return (self.autonomy == "guided" and name not in self.approvals
                and name not in self.delegated_artifacts)

    def apply_artifacts(self, wrapper, entry, coder=False):
        changes = {c["artifact"]: c for c in wrapper.get("artifact_changes", [])}
        delegated_drafting = (not coder and self.inflight == "Planner"
                             and version_tuple(self.version) >= ADAPTIVE_VERSION
                             and self.configuration_at(self.starts["Planner"]["trigger_event_id"])
                             .get("autonomy_level", DEFAULT_AUTONOMY) != "guided")
        if not coder and self.artifacts["tasks"]:
            previous_plan = self.entries[self.produced["tasks"]]["spec_change_wrapper"].get("implementation_phases", [])
            plan = wrapper.get("implementation_phases", [])
            if plan != previous_plan:
                change = changes.get("tasks")
                require(change and change["change_kind"] in {"material", "editorial"},
                        "Changing the tasks phase plan requires a tasks content revision")
                # Phase order, identities and task ownership govern review gates.
                # A title-only editorial correction may preserve approval.
                previous_partition = [(p["id"], p["task_ids"]) for p in previous_plan]
                partition = [(p["id"], p["task_ids"]) for p in plan]
                require(partition == previous_partition or change["change_kind"] == "material",
                        "Changing the phase plan's task partition requires a material tasks revision")
        for name in ARTIFACTS:
            old, new = self.artifacts[name], wrapper["artifacts"][name]
            change = changes.get(name)
            expected_ref = self.directory + "/" + name + ".md"
            require(new is None or new["ref"] == expected_ref, f"Wrong {name} path")
            if change is None:
                require(new == old, f"Unrecorded change to {name}")
                continue
            require(change["previous_version"] == (old["version"] if old else None), "Stale previous content version")
            if coder:
                require(name == "tasks" and change["change_kind"] == "progress", "Coder may only change task progress")
                require(not self.needs_approval(name), "Task progress requires an authorized plan")
            else:
                for upstream in ARTIFACTS[:ARTIFACTS.index(name)]:
                    require(self.artifacts[upstream] and (delegated_drafting or not self.needs_approval(upstream)),
                            f"Establish {upstream} before changing dependent {name}")
                    if upstream not in self.approvals and version_tuple(self.version) >= ADAPTIVE_VERSION:
                        self.delegated_artifacts.add(upstream)
            if change["change_kind"] == "material":
                self.approvals.pop(name, None)
                self.delegated_artifacts.discard(name)
                self.scope_epoch += 1
            elif name in self.approvals:
                require(change.get("approval_basis_ref") == {"event_id": self.approvals[name]["event_id"], "kind": "approval"},
                        "Nonmaterial update must cite its preserved approval basis")
            self.artifacts[name] = deepcopy(new)
            if change["change_kind"] != "progress":
                self.produced[name] = entry["id"]

    def disposition_allowed(self, finding_id, disposition, stage=None, config=None):
        if disposition["decision"] not in SETTLED:
            return False
        finding = self.findings[finding_id]
        if disposition.get("authority") == "user":
            return bool(disposition.get("recorded_user_event"))
        return (disposition.get("authority") == "policy" and finding["severity"] != "must_fix" and self.level(stage or finding["phase"], config) != "maximum"
                and disposition["decision"] in {"defer", "accept_limitation"})

    def apply_dispositions(self, values, entry, user=False):
        require(len({d["finding_id"] for d in values}) == len(values), "Duplicate disposition")
        for raw in values:
            disposition = deepcopy(raw)
            finding_id = disposition["finding_id"]
            require(finding_id in self.findings, f"Unknown finding {finding_id}")
            if not user and not disposition.get("authority"):
                continue  # Proposals remain in the return and grant no authority.
            old = self.dispositions.get(finding_id)
            if old and self.disposition_allowed(finding_id, old) and disposition["decision"] != old["decision"]:
                require(disposition["decision"] == "reconsider", "Settled disposition requires explicit reconsideration")
            if user:
                require(disposition["authority"] == "user" and disposition.get("authority_ref") is None,
                        "A user decision records its own authority, not another person's decision")
                disposition["recorded_user_event"] = entry["id"]
            elif disposition.get("authority") == "user":
                reference = disposition.get("authority_ref")
                require(reference is not None, "User authority requires its historical decision")
                authority = check_reference(reference, self.entries)
                require(authority["actor"] == "User", "Disposition authority is not a user decision")
                decisions = authority.get("details", {}).get("decisions", [])
                require(any(d["finding_id"] == finding_id and d["decision"] == disposition["decision"] for d in decisions),
                        "Cited user decision does not grant this disposition")
                disposition["recorded_user_event"] = authority["id"]
            else:
                if entry["actor"] in {"Architect", "Reviewer"}:
                    require(old and old["decision"] == disposition["decision"] and old["authority"] == "policy",
                            "Review may confirm a producer disposition, not invent one")
                if old and old["authority"] == "user":
                    require(disposition["decision"] == old["decision"], "Policy cannot replace the user's selected finding response")
                    # A matching producer response describes its work; it must
                    # not replace the actual user decision or its authority.
                    disposition = deepcopy(old)
            self.dispositions[finding_id] = disposition

    def open_findings(self, phase, config=None):
        findings = {}
        for fid, finding in self.findings.items():
            if not (finding["phase"] == phase or phase == "code" and finding["phase"].startswith("phase:")) or finding.get("resolved"):
                continue
            disposition = self.dispositions.get(fid, {"decision": "fix"})
            user_followup = (disposition.get("authority") == "user" and disposition.get("recorded_user_event")
                             and disposition["decision"] in {"fix", "clarify", "reconsider"})
            if finding["severity"] == "nit" and not user_followup:
                continue
            if not self.disposition_allowed(fid, disposition, phase, config):
                findings[fid] = finding
        return findings

    def result(self, phase, config=None):
        findings = self.open_findings(phase, config)
        if any(f["severity"] == "must_fix" for f in findings.values()):
            return "false"
        return "conditional" if findings else "true"

    def result_status(self, phase, accepted):
        if phase.startswith("phase:") and accepted == "true":
            return "coding_in_progress"
        return self.family(phase) + {"false": "_changes_requested", "conditional": "_changes_requested", "true": "_approved"}[accepted]

    def stuck(self, phase):
        runs = self.review_runs[phase][self.run_bases.get(phase, 0):]
        if len(runs) >= 2 and runs[-1]["must_fix"] and runs[-1]["must_fix"] == runs[-2]["must_fix"] and not runs[-1]["meaningful_change"]:
            return True
        return len(runs) >= 5 and len({r["accepted"] for r in runs[-5:]}) == 1

    def repair_gate(self, phase):
        review_id = self.reviews.get(phase)
        current_decisions = [a for event_id, a in self.authorizations.items() if a["kind"] == "repair_cycle"
                             and a["limits"]["phase"] == phase
                             and int(event_id) >= self.repair_loop_starts.get(phase, 0)]
        if current_decisions:
            decision = current_decisions[-1]
            if decision["decision"] != "granted" or decision.get("cycle_ceiling", float("inf")) <= self.cycles[phase]:
                return "obtain_repair_cycle_authorization"
        if self.autonomy != "guided":
            return None
        limits = {"basic": 1, "standard": 2, "maximum": None}
        level = self.level(phase)
        if level is None:
            level = self.entries[self.reviews[phase]]["review_wrapper"]["assurance_level"]
        limit = limits[level]
        if limit is not None and self.cycles[phase] - self.cycle_bases.get(phase, 0) >= limit + self.extra_cycles[phase]:
            return "obtain_repair_cycle_authorization"
        if self.stuck(phase) and not any(a["kind"] == "repair_cycle" and a["decision"] == "granted"
                                       and any(r["event_id"] == review_id for r in a["references"])
                                       for a in self.authorizations.values()):
            return "obtain_stalled_loop_direction"
        return None

    def check_checks(self, checks):
        for check in checks:
            if check["required"] and check["status"] != "pass":
                reference = check.get("disposition_ref")
                require(reference is not None, f"Required check {check['name']} has not passed")
                auth = self.authorizations.get(reference["event_id"], {})
                require(auth.get("decision") == "granted" and auth.get("kind") == "external_operation"
                        and auth.get("operation") == "accept-check-result" and auth.get("scope") == check["name"]
                        and auth.get("scope_epoch") == self.scope_epoch,
                        "Check exception needs explicit authorization for this exact check")

    def append(self, entry, *, derive_status=False):
        event, entry_id, previous = entry["event"], entry["id"], self.status
        require(entry_id == str(len(self.entries) + 1), "History IDs must be contiguous strings starting at 1")
        details = entry.get("details", {})
        check_references(details if details else entry[WRAPPERS[event]], self.entries)
        if not self.entries:
            require(event in {"spec-creation-started", "spec-revision-started"}, "First event must initialize a Planner cycle")
            require("initial_configuration" in details, "Initial event requires accepted configuration")
            self.config = deepcopy(details["initial_configuration"])
            self.validate_configuration()
            self.config_ref = entry_id
            self.autonomy_ref = entry_id
            self.configurations[entry_id] = deepcopy(self.config)
            require(details["branch_context"] == self.log["branch_context"], "Branch context disagrees with initialization")
            require(self.log["branch_context"]["feature_branch"] != self.log["branch_context"]["integration_branch"], "Feature branch must differ from integration target")
        elif "initial_configuration" in details:
            raise ValidationError("Configuration initialization is only valid in the first event")
        if previous == "implementation_complete":
            require(event in {"feature-relocated", "workflow-version-advanced"}
                    or event == "user-authorization-recorded" and details["kind"] == "checkpoint_recovery",
                    "Completed work permits only checkpoint recovery authorization")
        if self.paused:
            require(not event.endswith("-started") and event != "implementation-complete",
                    "The user paused dependent workflow work")
        target = previous

        if event in {"spec-creation-started", "spec-revision-started"}:
            if self.entries:
                require(event == "spec-revision-started", "Only one creation-start event is permitted")
                if self.reentry_target() == "Planner":
                    pending = self.begin_reentry("Planner", {"event_id": self.pending_reentry["id"], "kind": "event"})
                    require({"event_id": pending["id"], "kind": "event"} in details["references"],
                            "Planner revision must cite the actual redirect")
                    require(entry["requestor"] == pending["requestor"] and
                            details["earliest_artifact"] == pending["details"]["earliest_artifact"],
                            "Planner revision must retain the actual requestor and affected artifact")
                    if self.autonomy == "guided":
                        self.reset_guided_allowance("spec")
                else:
                    require(previous == "spec_changes_requested" and entry["requestor"] == "Architect",
                            "Planner revision requires a redirect or current Architect findings")
                    require({"event_id": self.reviews["spec"], "kind": "spec_review"} in details["references"],
                            "Planner repair must cite the triggering Architect review")
                    require(self.repair_gate("spec") is None, f"Spec repair gate: {self.repair_gate('spec')}")
                    self.repair_pending["spec"] = True
            self.pair(entry, "Planner", entry["requestor"])
            require(entry["requestor"] in {"User", "Architect", "Coder"} and
                    (self.entries or entry["requestor"] == "User"), "Invalid Planner requestor")
            self.context(details["invocation"], "Planner", True, entry)
            target = "spec_in_progress"

        elif event == "workflow-version-advanced":
            self.pair(entry, "Orchestrator", "Orchestrator")
            require(details["from_version"] == self.version, "Version transition must start at the effective workflow version")
            end = version_tuple(details["to_version"])
            require((2, 0, 0) <= version_tuple(self.version) < end and end >= (2, 2, 0) and end[0] == 2,
                    "Workflow version transition must move forward within major 2 to at least 2.2.0")
            self.version = details["to_version"]
        elif event == "feature-relocated":
            self.pair(entry, "Orchestrator", "User")
            require(details["from_dir"] == self.directory, "Relocation source disagrees with recorded location")
            destination = validate_feature_directory(details["to_dir"], self.log["feature"])
            require(destination not in self.directories, "Relocation must use a new distinct location")
            require(not any(destination.startswith(d + "/") or d.startswith(destination + "/") for d in self.directories),
                    "Relocation directories must not overlap")
            sources, targets = set(), set()
            for move in details["input_moves"]:
                source, destination_ref = relative_path(move["from"]), relative_path(move["to"])
                require(source != destination_ref and source not in sources and destination_ref not in targets, "Relocation input moves must be distinct")
                require(not any(source == d or source.startswith(d + "/") for d in (*self.directories, destination)),
                        "Existing feature files move through feature_dir, not input_moves")
                require(not any(destination_ref == d or destination_ref.startswith(d + "/") for d in self.directories),
                        "Relocation inputs cannot move into a historical feature location")
                sources.add(source)
                targets.add(destination_ref)
            require(not sources.intersection(targets), "Relocation input moves cannot overlap")
            self.directory = destination
            self.directories.append(destination)
            for name, artifact in self.artifacts.items():
                if artifact:
                    artifact["ref"] = destination + "/" + name + ".md"

        elif event == "stage-reentry-requested":
            requestor = entry["requestor"]
            self.pair(entry, "Orchestrator", requestor)
            require(requestor in {"User", "Coder"}, "A redirect must come from User or Coder")
            require((details["target"] == "Planner") == ("earliest_artifact" in details),
                    "Only Planner redirects name the earliest affected artifact")
            if details["target"] == "Coder":
                require(previous in {"coding_in_progress", "blocked", "coding_complete", "code_in_review",
                                     "code_approved", "code_changes_requested"}, "A coding redirect needs existing implementation")
            if details["target"] == "Architect":
                require("spec" in self.reviews or self.spec_ready(), "A renewed assessment needs a specification to review")
            if details["target"] == "Reviewer":
                require("code" in self.outputs or "Coder" == self.inflight,
                        "A renewed assessment needs implementation to review")
            if requestor == "Coder":
                last = next((e for e in reversed(self.entries.values())
                             if e["event"] == "coding-updated"), {})
                require(details["target"] == "Planner" and previous in {"coding_in_progress", "blocked"}
                        and last.get("details", {}).get("invocation", {}).get("trigger_event_id") ==
                        self.starts.get("Coder", {}).get("trigger_event_id")
                        and "id" in last and {"event_id": last["id"], "kind": "event"} in details["references"],
                        "A Coder redirect needs its actual coordination report from the current assignment")
            if self.pending_reentry:
                require(requestor == "User" and {"event_id": self.pending_reentry["id"], "kind": "event"}
                        in details["references"], "A superseding user redirect must cite the pending request")
            self.pending_reentry = deepcopy(entry)

        elif event == "spec-updated":
            require(previous == "spec_in_progress", "Planner output requires a drafting cycle")
            start = self.entries[self.starts["Planner"]["trigger_event_id"]]
            self.pair(entry, "Planner", start["requestor"])
            wrapper = entry["spec_change_wrapper"]
            validate_wrapper("spec-change-wrapper", wrapper)
            self.context(wrapper["context"], "Planner")
            self.apply_artifacts(wrapper, entry)
            pending = self.pending_reentry
            if (pending and pending["requestor"] == "User" and pending["details"]["target"] == "Planner"
                    and {"event_id": pending["id"], "kind": "event"} in wrapper.get("causes", [])):
                # The active Planner handled the request in its genuine handoff.
                self.pending_reentry = None
            self.apply_dispositions(wrapper.get("dispositions", []), entry)
            self.outputs["spec"] = entry_id
            self.inflight = None
            self.last_error = None
            if wrapper["output_kind"] == "consolidated":
                phases = wrapper.get("implementation_phases", [])
                for phase in self.phases:
                    if phase["id"] in self.historical_completed_phases:
                        revised = next((p for p in phases if p["id"] == phase["id"]), None)
                        require(revised and revised["task_ids"] == phase["task_ids"] and phases.index(revised) == self.phases.index(phase),
                                "Completed phase identities and task ownership cannot be renumbered or reused")
                if self.phases and phases and self.phases[-1]["id"] != phases[-1]["id"]:
                    former_final = self.phases[-1]["id"]
                    if former_final in self.completed_phases:
                        # Its real cumulative handoff also contains the finished
                        # phase, should the revised plan need an intermediate review.
                        self.outputs["phase:" + former_final] = self.outputs["code"]
                self.phases = deepcopy(phases)
                self.plan_ref = {"event_id": entry_id, "kind": "spec_change_wrapper"}
                for phase in phases:
                    self.initialize_stage("phase:" + phase["id"])
                target = "spec_ready" if self.spec_ready(wrapper) else "spec_in_progress"

        elif event == "spec-artifact-approved":
            self.pair(entry, "User", "Planner")
            require(previous in {"spec_in_progress", "spec_ready"}, "Artifact approval outside drafting")
            name = details["artifact"]
            require(self.artifacts[name] and details["version"] == self.artifacts[name]["version"], "Approval is for a stale/absent version")
            require(details["output_ref"] == {"event_id": self.produced[name], "kind": "spec_change_wrapper"}, "Approval must cite the actual producing Planner output")
            require(name not in self.approvals, "Do not invent renewed approval for an unchanged approval basis")
            require(all(self.artifacts[n] and not self.needs_approval(n)
                        for n in ARTIFACTS[:ARTIFACTS.index(name)]), "Establish upstream artifacts first")
            self.approvals[name] = {"event_id": entry_id, "version": details["version"], "output_ref": details["output_ref"]}
            target = "spec_ready" if self.spec_ready() else "spec_in_progress"

        elif event in {"spec-review-started", "code-review-started"}:
            family = event.split("-")[0]
            phase = "spec" if family == "spec" else self.stage(work_scope(details))
            role, requestor = ("Architect", "Planner") if family == "spec" else ("Reviewer", "Coder")
            self.pair(entry, role, requestor)
            allowed = {"spec_ready"} if phase == "spec" else {"coding_complete"} if phase == "code" else {"coding_in_progress"}
            if phase.startswith("phase:"):
                require(self.level(phase) is not None, "Basic has no intermediate phase review")
                require(work_scope(details)["phase_id"] != self.phases[-1]["id"], "Last phase goes directly to final review")
                require(self.config["capability"].get("stage_assignments", {}).get("intermediate_reviewer"),
                        "Resolve the intermediate Reviewer assignment before dispatch")
            if phase != "spec":
                require("spec" not in self.assurance_gaps, "Resolve specification assurance before dependent code review")
            if phase == "code":
                require(all(self.phase_ready(p["id"]) for p in self.phases[:-1]), "Resolve earlier phase readiness before final review")
            reconsidering = self.reviews.get(phase) and any(d["decision"] in {"reconsider", "clarify"} for fid, d in self.dispositions.items() if self.findings[fid]["phase"] == phase)
            redirect = details.get("reentry_ref")
            ready = previous in allowed or phase == "spec" and previous == "spec_in_progress" and self.spec_ready()
            catchup = not redirect and phase in self.assurance_gaps and not ready
            if redirect:
                self.begin_reentry(role, redirect)
                require(phase in self.outputs and (phase == "spec" or previous in {
                    "coding_complete", "code_approved", "code_changes_requested"}),
                    "Renewed review needs the applicable completed handoff")
                if self.autonomy == "guided":
                    self.reset_guided_allowance(phase)
            else:
                prerequisite = (phase == "spec" and self.reentry_target() in {"Coder", "Reviewer"}
                                or phase.startswith("phase:") and self.reentry_target() == "Reviewer")
                require(not self.pending_reentry or prerequisite, "Resolve the pending redirect before starting another review")
            require(ready or catchup or reconsidering or redirect, "Review has no completed handoff or reconsideration")
            require(self.inflight is None, "Recover/suspend existing role work before another review invocation")
            if catchup or redirect and phase == "spec" and previous in {
                    "coding_in_progress", "blocked", "coding_complete", "code_approved", "code_changes_requested"}:
                self.review_returns[phase] = previous
                self.review_return_scopes[phase] = deepcopy(self.current_scope)
            source_kind = "spec_change_wrapper" if phase == "spec" else "change_wrapper"
            require(details["source_ref"] == {"event_id": self.outputs[phase], "kind": source_kind}, "Review must use latest consolidated output")
            source = self.entries[self.outputs[phase]][source_kind]
            require(phase != "spec" or self.spec_ready(), "Review requires consolidated context and valid approvals")
            if phase == "spec" and self.autonomy != "guided" and version_tuple(self.version) >= ADAPTIVE_VERSION:
                self.delegated_artifacts.update(ARTIFACTS)
            require(work_scope(details) == work_scope(source) or
                    phase.startswith("phase:") and work_scope(source)["kind"] == "feature",
                    "Review scope must match its completed source handoff")
            prior = self.reviews.get(phase)
            require(details["prior_review_ref"] == ({"event_id": prior, "kind": family + "_review"} if prior else None), "Review must carry latest prior review")
            require(details["review_kind"] == ("follow_up" if prior else "initial"), "Incorrect review kind")
            self.context(details["invocation"], role, True, entry)
            if phase.startswith("phase:"):
                self.current_scope = deepcopy(work_scope(details))
            target = family + "_in_review"

        elif event in {"spec-reviewed", "code-reviewed"}:
            family = event.split("-")[0]
            phase = "spec" if family == "spec" else self.stage(work_scope(entry["review_wrapper"]))
            role, requestor = ("Architect", "Planner") if family == "spec" else ("Reviewer", "Coder")
            self.pair(entry, role, requestor)
            require(previous == family + "_in_review", "Review output without review start")
            wrapper = entry[WRAPPERS[event]]
            validate_wrapper(WRAPPERS[event].replace("_", "-"), wrapper)
            context = self.context(wrapper["context"], role)
            basis = self.review_configurations[context["trigger_event_id"]]
            require(wrapper["assurance_level"] == self.level(phase, basis), "Review assurance basis mismatch")
            start = self.entries[context["trigger_event_id"]]["details"]
            require(wrapper["reviewed_output_ref"] == start["source_ref"], "Review output disagrees with invocation scope")
            validate_review_scope(wrapper, initial=start["review_kind"] == "initial", repaired=self.repair_pending[phase])
            require(work_scope(wrapper) == work_scope(start), "Review work scope disagrees with invocation")
            require(self.same_artifacts(self.review_artifacts[context["trigger_event_id"]], self.artifacts), "Review uses stale document versions")
            new_findings = all_findings(wrapper)
            for fid, finding in new_findings.items():
                old = self.findings.get(fid)
                if old is None:
                    require(fid.startswith(("S" if phase == "spec" else "C") + "-" + context["trigger_event_id"] + "-"), "New finding identity must use its first review-start event")
                else:
                    require(old["phase"] == phase or phase == "code" and old["phase"].startswith("phase:"), "Finding belongs to the other review loop")
                    if old["severity"] != finding["severity"] or old.get("resolved"):
                        require(finding.get("reconsideration_reason"), "Changed classification/reopened finding requires grounds")
                    if finding.get("reconsideration_reason"):
                        self.dispositions.pop(fid, None)
                self.findings[fid] = {**finding, "phase": old["phase"] if old else phase, "resolved": False}
            for fid in wrapper.get("resolved_findings", []):
                require(fid in self.findings and (self.findings[fid]["phase"] == phase or phase == "code" and self.findings[fid]["phase"].startswith("phase:")) and fid not in new_findings, "Invalid resolved finding")
                self.findings[fid]["resolved"] = True
            retained = {fid for fid, f in self.findings.items() if not f.get("resolved") and
                        (f["phase"] == phase or phase == "code" and f["phase"].startswith("phase:"))}
            require(retained.issubset(new_findings), "Review silently dropped an unresolved finding (including accepted limitations)")
            self.apply_dispositions(wrapper.get("dispositions", []), entry)
            expected = self.result(phase, basis)
            require(wrapper["accepted"] == expected, f"Acceptance must be {expected} under the recorded dispositions")
            if expected == "true":
                self.check_checks(wrapper.get("checks", []))
            if self.repair_pending[phase]:
                self.cycles[phase] += 1
                self.repair_pending[phase] = False
            self.reviews[phase] = entry_id
            self.review_runs[phase].append({"accepted": expected, "must_fix": sorted(fid for fid, f in self.open_findings(phase).items() if f["severity"] == "must_fix"), "meaningful_change": wrapper.get("meaningful_change", False)})
            if expected == "true":
                self.accepted_reviews.add(entry_id)
            if phase == "spec":
                self.review_epochs[entry_id] = self.scope_epoch
            self.inflight = None
            self.last_error = None
            return_phase = self.review_returns.pop(phase, None)
            return_scope = self.review_return_scopes.pop(phase, None)
            current_result = self.result(phase)
            target = return_phase if return_phase and current_result == "true" else self.result_status(phase, current_result)
            if return_scope and current_result == "true":
                self.current_scope = return_scope
            if phase == "spec" and return_phase and current_result == "true":
                self.coder_resume = None
            elif phase == "spec" and return_phase:
                self.remember_unfinished_coder(return_phase)

        elif event == "review-findings-dispositioned":
            reference = details["review_ref"]
            phase = self.review_stage(reference)
            family = self.family(phase)
            require(reference["kind"] in {"spec_review", "code_review"} and self.reviews.get(phase) == reference["event_id"], "Disposition must identify the latest review")
            requestors = {"Planner", "Architect"} if phase == "spec" else {"Coder", "Reviewer"}
            require(entry["actor"] == "User" and entry["requestor"] in requestors, "Invalid user disposition actor/requestor")
            require(previous in {family + "_changes_requested", family + "_approved", "coding_in_progress"} and phase in self.reviews, "Disposition outside findings state")
            require(all(self.findings.get(d["finding_id"], {}).get("phase") == phase or phase == "code" and self.findings.get(d["finding_id"], {}).get("phase", "").startswith("phase:") for d in details["decisions"]), "Cross-phase finding disposition")
            self.apply_dispositions(details["decisions"], entry, user=True)
            if self.result(phase) == "true":
                review = self.entries[self.reviews[phase]]
                self.check_checks(review[WRAPPERS[review["event"]]].get("checks", []))
            if self.result(phase) == "true":
                self.accepted_reviews.add(self.reviews[phase])
            target = self.result_status(phase, self.result(phase))

        elif event == "user-authorization-recorded":
            self.pair(entry, "User", "User")
            kind = details["kind"]
            auth = deepcopy(details)
            auth.setdefault("uncertain_attempts", [])
            auth["scope_epoch"] = self.scope_epoch
            if kind == "coding":
                require(previous == "spec_approved", "Coding decision must concern an accepted specification")
                self.coding_authorization = entry_id
            if kind == "coding" and details["decision"] == "granted":
                require(previous == "spec_approved" and not self.assurance_gaps.intersection({"spec"}), "Coding authorization requires accepted spec at current assurance")
                require(any(r == {"event_id": self.reviews["spec"], "kind": "spec_review"} for r in details["references"]), "Coding authorization must cite current spec review")
                self.coding_authorization = entry_id
            elif kind == "repair_cycle":
                phase = details["limits"]["phase"]
                require(phase in self.cycles and self.reviews.get(phase), "Repair authorization needs phase/review")
                require({"event_id": self.reviews[phase], "kind": self.family(phase) + "_review"} in details["references"], "Repair authorization must cite current review")
                require(details["limits"]["additional_cycles"] is not None, "Specify extra repair allowance (one for generic continue)")
                if details["decision"] == "granted":
                    self.extra_cycles[phase] += details["limits"]["additional_cycles"]
                    if details["limits"]["max_attempts"] is not None:
                        auth["cycle_ceiling"] = self.cycles[phase] + details["limits"]["max_attempts"]
            elif kind == "checkpoint_recovery":
                attempts = auth["failed_attempts"] + auth["uncertain_attempts"]
                require(attempts, "Recovery authorization needs failed or uncertain push-attempt context")
                require(details["limits"]["max_attempts"] == 1, "Checkpoint retry authorizes exactly one push")
                require(len({a["attempt_id"] for a in attempts}) == len(attempts), "Recovery context repeats an attempt identity")
                for attempt in attempts:
                    # Earlier log-only attempts have this read-time meaning.
                    attempt.setdefault("checkpoint_kind", "log")
                    attempt.setdefault("publishing_role", "Orchestrator")
                    attempt.setdefault("invocation", None)
                    attempt.setdefault("phase_id", None)
                    require(attempt["event_ids"] or attempt["checkpoint_kind"] == "artifacts", "Only artifact checkpoints omit event ranges")
                    if attempt["publishing_role"] in {"Planner", "Coder"}:
                        invocation = attempt["invocation"]
                        require(invocation and invocation["role"] == attempt["publishing_role"], "Artifact recovery must retain producer invocation")
                        start = self.entries.get(invocation["trigger_event_id"], {})
                        require(start.get("actor") == invocation["role"] and start.get("event") in
                                {"spec-creation-started", "spec-revision-started", "coding-started", "coding-revision-started"},
                                "Unknown publishing invocation")
                        require(invocation["attempt"] <= len(self.errors.get(invocation["trigger_event_id"], [])) + 1,
                                "Recovery refers to an unrecorded producer attempt")
                    require(all(i in self.entries for i in attempt["event_ids"]), "Push attempt refers to unrecorded events")
                    require(attempt["remote"] == self.log["branch_context"]["remote"] and attempt["feature_branch"] == self.log["branch_context"]["feature_branch"], "Push attempt target disagrees with feature branch")
            elif kind == "external_operation" and details["operation"] == "continue-role":
                require(details["scope"] in self.errors,
                        "Further role attempts must identify the original invocation start")
                require(details["limits"]["max_attempts"] is not None, "Further role attempts need an explicit bounded allowance")
                auth["attempt_ceiling"] = len(self.errors[details["scope"]]) + details["limits"]["max_attempts"]
            elif kind == "external_operation" and details["operation"] == "resolve-stage-reentry":
                require(self.pending_reentry and details["scope"] == self.pending_reentry["id"]
                        and {"event_id": details["scope"], "kind": "event"} in details["references"],
                        "Direction must cite the pending redirect")
                if details["decision"] != "granted":
                    self.pending_reentry = None
            elif kind == "external_operation" and details["operation"] == "continue-workflow":
                require(details["scope"] == self.log["feature"], "Pause or continuation must name this feature")
                self.paused = details["decision"] != "granted"
            if kind != "checkpoint_recovery":
                require(not details["failed_attempts"] and not auth["uncertain_attempts"], "Push-attempt context belongs to checkpoint recovery")
            self.authorizations[entry_id] = auth

        elif event in {"coding-started", "coding-revision-started"}:
            revision = event == "coding-revision-started"
            scope = work_scope(details)
            stage = self.stage(scope)
            redirect = details.get("reentry_ref")
            if redirect:
                pending = self.begin_reentry("Coder", redirect)
                self.pair(entry, "Coder", pending["requestor"])
                if self.autonomy == "guided":
                    self.reset_guided_allowance(stage)
            else:
                prerequisite = self.reentry_target() == "Reviewer" and (not revision or stage.startswith("phase:"))
                require(not self.pending_reentry or prerequisite, "Resolve the pending redirect before another coding start")
                self.pair(entry, "Coder", "Reviewer" if revision else "Planner")
            require(self.planning_gates_met() and "spec" not in self.assurance_gaps,
                    "Coding requires the applicable artifact gates and sufficient spec assurance")
            if revision:
                require(self.inflight is None, "Recover the active writer before a repair")
                require(previous in {"code_changes_requested"}, "No code repair is ready")
                require(stage == self.stage(self.current_scope), "Code repair must target the active review scope")
                require(self.result(stage) != "true", "Code repair requires unresolved findings in the active review scope")
                require(self.repair_gate(stage) is None, f"Code repair gate: {self.repair_gate(stage)}")
                require(details["source_ref"] == {"event_id": self.reviews[stage], "kind": "code_review"}, "Code repair requires latest review in this scope")
                self.repair_pending[stage] = True
            else:
                require("spec" in self.reviews and self.result("spec") == "true" and
                        (previous == "spec_approved" or scope["kind"] == "phase" and previous == "coding_in_progress"
                         or redirect and previous in {"coding_in_progress", "blocked", "coding_complete",
                                                      "code_in_review", "code_approved", "code_changes_requested"}),
                        "Coding follows actual specification acceptance and an eligible handoff")
                require(details["source_ref"] == {"event_id": self.outputs["spec"], "kind": "spec_change_wrapper"}, "Coding requires latest spec handoff")
                require(self.inflight is None, "Recover the active writer before a new assignment")
                if self.phases and not (redirect and scope["kind"] == "feature" and previous in {
                        "coding_complete", "code_in_review", "code_approved", "code_changes_requested"}):
                    require(scope["kind"] == "phase", "A phased plan needs explicit phase assignments")
                    require(scope["plan_ref"] == self.plan_ref, "Coding assignments use the current approved plan")
                    index = next(i for i, p in enumerate(self.phases) if p["id"] == scope["phase_id"])
                    require(all(self.phase_ready(p["id"]) for p in self.phases[:index]), "Earlier phases must be ready before advancement")
                    if stage in self.coder_assignments:
                        prior = self.entries[self.coder_assignments[stage]["trigger_event_id"]]["details"]
                        require(redirect or details.get("continuation_ref") or
                                previous == "spec_approved" and scope["phase_id"] not in self.completed_phases
                                and work_scope(prior)["plan_ref"] != self.plan_ref,
                                "Existing phase assignment must be recovered, not restarted")
                    else:
                        require(not details["invocation"].get("context_id") or details["invocation"].get("context_id") not in self.phase_coders.values(), "Next phase starts in a fresh Coder context")
                    self.phase_coders[scope["phase_id"]] = details["invocation"].get("context_id")
                else:
                    require(scope["kind"] == "feature", "No phased task plan is approved")
            basis = self.coding_basis()
            require(basis and (details.get("authorization_ref"), details.get("delegation_ref")) ==
                    ((basis, None) if basis["kind"] == "authorization" else (None, basis)),
                    "Coding needs the actual authorization or standing delegation for the reviewed scope")
            require(not redirect or self.activated_authority or basis["kind"] == "authorization",
                    "An implementation correction needs previously authorized scope")
            self.activated_authority = (self.scope_epoch, deepcopy(basis))
            continuation = details.get("continuation_ref")
            if continuation or self.coder_resume and not revision:
                require(continuation == {"event_id": self.coder_resume, "kind": "event"},
                        "Resume the original logical Coder assignment against the current plan")
                self.context(details["invocation"], "Coder")
                self.inflight = "Coder"
                self.coder_resume = None
            else:
                self.context(details["invocation"], "Coder", True, entry)
            self.coder_assignments[stage] = deepcopy(details["invocation"])
            self.current_scope = deepcopy(scope)
            target = "coding_in_progress"

        elif event in {"coding-updated", "coding-complete", "coding-phase-complete"}:
            require(previous in {"coding_in_progress", "blocked"}, "Coding output outside implementation")
            start = self.entries[self.starts["Coder"]["trigger_event_id"]]
            self.pair(entry, "Coder", start["requestor"])
            if event == "coding-updated":
                self.context(details["invocation"], "Coder")
                require(work_scope(details) == self.current_scope, "Coordination scope must retain its assignment")
                validate_progress(details)
                independent = any(b["independent_task_ids"] for b in details.get("blockers", []))
                target = "blocked" if details.get("blockers") and not independent else "coding_in_progress"
                self.inflight = None if details.get("yielded", False) else "Coder"
                if derive_status:
                    entry["status"] = target
                require(entry["status"] == target, f"Coordination status must be {target}")
                self.status = target
                self.entries[entry_id] = deepcopy(entry)
                return
            wrapper = entry["change_wrapper"]
            validate_wrapper("change-wrapper", wrapper)
            self.context(wrapper["context"], "Coder")
            scope = work_scope(wrapper)
            stage = self.stage(scope)
            final_phase = self.phases and self.current_scope.get("phase_id") == self.phases[-1]["id"]
            require(scope == self.current_scope or event == "coding-complete" and final_phase and scope["kind"] == "feature",
                    "Coder output must cover its assignment; only the last Coder consolidates the feature")
            self.apply_artifacts(wrapper, entry, coder=True)
            self.apply_dispositions(wrapper.get("dispositions", []), entry)
            self.outputs[stage] = entry_id
            self.inflight = None
            self.last_error = None
            if event in {"coding-complete", "coding-phase-complete"}:
                require(not wrapper.get("blockers"), "Coding completion requires unblocked output")
                require(wrapper["task_progress"] and all(t["status"] in {"completed", "dispositioned"} for t in wrapper["task_progress"]), "Required tasks remain incomplete")
                for task in wrapper["task_progress"]:
                    if task["status"] == "dispositioned":
                        auth = self.authorizations.get((task.get("disposition_ref") or {}).get("event_id"), {})
                        require(auth.get("decision") == "granted" and auth.get("kind") == "external_operation"
                                and auth.get("operation") == "accept-task-result" and auth.get("scope") == task["task_id"]
                                and auth.get("scope_epoch") == self.scope_epoch,
                                "Incomplete task needs explicit accept-task-result authority for that task")
                require(wrapper.get("checks", []), "Coding completion requires verification evidence")
                self.check_checks(wrapper.get("checks", []))
                if event == "coding-phase-complete":
                    require(scope["kind"] == "phase" and not final_phase, "Only a nonfinal phase uses coding-phase-complete")
                    phase = next(p for p in self.phases if p["id"] == scope["phase_id"])
                    require(set(phase["task_ids"]) == {t["task_id"] for t in wrapper["task_progress"]}, "Phase completion must account for exactly its assigned tasks")
                    self.completed_phases.add(phase["id"])
                    self.historical_completed_phases.add(phase["id"])
                    if "code" in self.outputs:
                        # Changed earlier work after final handoff needs the last
                        # Coder's renewed cumulative result and mandatory review.
                        self.completed_phases.discard(self.phases[-1]["id"])
                    target = "coding_in_progress"
                else:
                    require(scope["kind"] == "feature", "coding-complete is exclusively whole-feature completion")
                    if self.phases:
                        require(all(self.phase_ready(p["id"]) for p in self.phases[:-1]), "Final completion requires all earlier phases ready")
                        require({t for p in self.phases for t in p["task_ids"]} == {t["task_id"] for t in wrapper["task_progress"]}, "Final consolidation accounts for every phase task")
                        self.completed_phases.add(self.phases[-1]["id"])
                        self.historical_completed_phases.add(self.phases[-1]["id"])
                    self.current_scope = {"kind": "feature"}
                    target = "coding_complete"

        elif event == "review-evidence-assessed":
            phase = self.review_stage(details["review_ref"])
            role = "Architect" if phase == "spec" else "Reviewer"
            self.pair(entry, role, "Planner" if phase == "spec" else "Coder")
            context = details["invocation"]
            original = self.entries[context["trigger_event_id"]]
            require(original["actor"] == role and context["role"] == role and original["event"].endswith("review-started"), "Applicability needs an actual review-role context")
            require(self.inflight in {None, role}, "Obtain a coherent producer yield before assessment")
            require(details["source_ref"] == {"event_id": self.outputs[phase], "kind": "spec_change_wrapper" if phase == "spec" else "change_wrapper"}, "Assessment must identify the current source handoff")
            source = self.source_wrapper(phase)
            require(details["current_commit"] == source["checkpoint_commit"] and self.same_artifacts(details["reviewed_artifacts"], self.artifacts) and work_scope(details) == work_scope(source), "Assessment basis disagrees with current work")
            require(all(e.get("freshness", "new") != "incomplete" and not e.get("coverage_gaps") and not e.get("uncertainty") for e in details["evidence"]) or details["conclusion"] != "applicable", "Incomplete/uncertain assessment cannot establish applicability")
            self.assessments.append(deepcopy(details))
            if (phase == "spec" and previous == "spec_ready" and self.spec_ready()
                    and details["review_ref"] == {"event_id": self.reviews.get("spec"), "kind": "spec_review"}
                    and self.review_epochs.get(details["review_ref"]["event_id"]) == self.scope_epoch
                    and self.result("spec") == "true"):
                self.refresh_gaps()
                if "spec" not in self.assurance_gaps:
                    target = "spec_approved"

        elif event == "user-override":
            self.pair(entry, "User", "User")
            targets = [c["target"] for c in details["changes"]]
            require(len(set(targets)) == len(targets) and not any(a != b and b.startswith(a + "/") for a in targets for b in targets), "Overlapping override targets")
            require(not self.phases or "/capability/roles/reviewer" not in targets, "Phased Reviewer changes require a complete capability replacement")
            for change in details["changes"]:
                keys = change["target"].strip("/").split("/")
                parent = self.config
                for key in keys[:-1]:
                    parent = parent[key]
                if keys == ["autonomy_level"]:
                    previous_value = self.autonomy
                    self.autonomy_ref = entry_id
                else:
                    require(keys[-1] in parent, f"{change['target']} is not configured; add or remove it with a complete /capability override")
                    previous_value = parent[keys[-1]]
                require(previous_value == change["previous"], "Override previous value does not match effective configuration")
                parent[keys[-1]] = deepcopy(change["new"])
            self.validate_configuration()
            self.config_ref = entry_id
            self.configurations[entry_id] = deepcopy(self.config)

        elif event == "subagent-error":
            context = details["invocation"]
            role = context["role"]
            self.context(context, role)
            start = self.entries[context["trigger_event_id"]]
            self.pair(entry, role, start["requestor"])
            require(previous in {"spec_in_progress", "spec_in_review", "coding_in_progress", "blocked", "code_in_review"}, "Role failure outside active work")
            expected_role = {"spec_in_progress": "Planner", "spec_in_review": "Architect", "coding_in_progress": "Coder",
                             "blocked": "Coder", "code_in_review": "Reviewer"}[previous]
            require(role == expected_role, "Failure must belong to the active workflow role")
            require((details["category"] == "helper_failure") == (details["helper"] is not None),
                    "Helper failure must identify the actual failed helper and owning role")
            require(not details["helper"] or details["helper"].get("assignment", "helpers") in self.config["capability"]["roles"],
                    "Helper failure cites an exploration_helpers assignment that is not configured")
            # With two helper assignments, an unattributed failure would be compared with the wrong model.
            require(not details["helper"] or "exploration_helpers" not in self.config["capability"]["roles"] or "assignment" in details["helper"],
                    "With exploration_helpers configured, a helper failure must name the helper assignment that applied")
            require(not details["helper"] or "provider" not in details["helper"] or version_tuple(self.version) >= (2, 2, 0),
                    "Helper failure provider requires workflow version 2.2.0 or newer")
            self.errors.setdefault(context["trigger_event_id"], []).append(details)
            self.last_error = {**details, "event_id": entry_id}
            self.inflight = role

        elif event == "implementation-complete":
            self.pair(entry, "Orchestrator", "User")
            require(previous == "code_approved" and not self.assurance_gaps,
                    "Completion requires code approval at current assurance")
            require(not self.pending_reentry, "Resolve the pending redirect before final acceptance")
            require(details["review_ref"] == {"event_id": self.reviews["code"], "kind": "code_review"}, "Completion cites stale review")
            require(set(details["known_issues"]) == set(self.known_issues()), "Final acceptance must disclose current known issues")
            target = "implementation_complete"
        else:
            raise ValidationError(f"Unsupported event {event}")

        if derive_status:
            entry["status"] = target
        require(entry["status"] == target, f"{event}: resulting status must be {target}, got {entry['status']}")
        self.status = target
        self.entries[entry_id] = deepcopy(entry)
        self.refresh_gaps()
        # A catch-up/repair of an earlier phase does not erase an already-started
        # later assignment. Once ready, recover that same writer and baseline.
        current_id = self.current_scope.get("phase_id")
        if self.status == "coding_in_progress" and current_id in self.completed_phases and self.phase_ready(current_id):
            index = next(i for i, p in enumerate(self.phases) if p["id"] == current_id)
            for phase in self.phases[index + 1:]:
                next_stage = "phase:" + phase["id"]
                if phase["id"] in self.completed_phases:
                    if not self.phase_ready(phase["id"]):
                        self.current_scope = {"kind": "phase", "phase_id": phase["id"], "plan_ref": deepcopy(self.plan_ref)}
                        break
                    continue
                if next_stage in self.coder_assignments:
                    self.starts["Coder"] = deepcopy(self.coder_assignments[next_stage])
                    start = self.entries[self.starts["Coder"]["trigger_event_id"]]
                    self.current_scope = deepcopy(work_scope(start["details"]))
                    self.inflight = "Coder"
                break

    def known_issues(self):
        issues = {}
        for fid, finding in self.findings.items():
            if finding.get("resolved"):
                continue
            disposition = self.dispositions.get(fid)
            if finding["severity"] == "nit" and disposition is None:
                disposition = {"decision": "defer", "authority": "policy",
                               "rationale": "Nonblocking nit; revisit with relevant work or user direction."}
            if disposition and disposition["decision"] in {"defer", "accept_limitation"} and (
                    finding["severity"] == "nit" or self.disposition_allowed(fid, disposition)):
                issues[fid] = {"finding": finding, "disposition": disposition}
        return issues

    def next_action(self):
        if self.status == "implementation_complete":
            return "finish_final_checkpoint_then_squash_message"
        if self.paused:
            return "await_user_continuation"
        role = self.reentry_target()
        awaiting_spec = role in {"Coder", "Reviewer"} and self.status in {
            "spec_in_progress", "spec_ready", "spec_in_review", "spec_changes_requested"}
        awaiting_implementation = role == "Reviewer" and (
            self.current_scope["kind"] == "phase" or self.status not in {
                "coding_complete", "code_approved", "code_changes_requested", "code_in_review"})
        if role and not awaiting_spec and not awaiting_implementation:
            if not self.reentry_direction(self.pending_reentry):
                return "obtain_stage_reentry_direction"
            if self.inflight == "Coder" and role != "Reviewer":
                return "yield_coder_for_stage_reentry"
            if self.inflight:
                return "recover_invocation_or_output"
            if role in {"Coder", "Reviewer"} and "spec" in self.assurance_gaps:
                return "review_assurance_gap_spec"
            if role == "Coder" and self.status == "spec_approved" and not self.coding_basis():
                return "obtain_coding_authorization"
            return "start_" + role.lower() + "_reentry"
        if self.last_error and self.inflight:
            gate = self.role_recovery_gate(self.last_error["invocation"])
            if gate:
                return gate
        if self.inflight == "Coder" and "spec" in self.assurance_gaps:
            return "yield_coder_for_assurance_review"
        if self.inflight == "Coder" and any(p["id"] in self.completed_phases and
                p["id"] != self.current_scope.get("phase_id") and not self.phase_ready(p["id"]) for p in self.phases[:-1]):
            return "yield_coder_for_phase_review"
        if self.status == "blocked":
            return "resolve_scoped_blocker"
        if self.inflight:
            return "recover_invocation_or_output"
        if "spec" in self.assurance_gaps and self.status not in {"spec_in_progress", "spec_changes_requested", "spec_ready"}:
            return "review_assurance_gap_spec"
        if self.status in {"spec_approved", "coding_in_progress", "coding_complete", "code_approved"}:
            for phase in self.phases[:-1]:
                stage = "phase:" + phase["id"]
                if phase["id"] in self.completed_phases and not self.phase_ready(phase["id"]):
                    if not self.config["capability"].get("stage_assignments", {}).get("intermediate_reviewer"):
                        return "resolve_intermediate_reviewer_assignment"
                    return "review_assurance_gap_" + stage if stage in self.reviews else "start_phase_review"
        if "code" in self.assurance_gaps and self.status == "code_approved":
            return "review_assurance_gap_code"
        if self.status == "spec_in_progress":
            if "spec" in self.outputs and self.source_wrapper("spec").get("questions"):
                return "obtain_planner_clarification"
            for name in ARTIFACTS:
                if self.artifacts[name] and self.needs_approval(name):
                    return "obtain_" + name + "_approval"
                if not self.artifacts[name]:
                    return "continue_planner_" + name
            return "start_architect_review" if self.spec_ready() else "obtain_consolidated_spec_output"
        if self.status in {"spec_ready"}:
            for name in ARTIFACTS:
                if self.needs_approval(name):
                    return "obtain_" + name + "_approval"
            return "start_architect_review"
        if self.status == "spec_approved":
            if "spec" in self.assurance_gaps:
                return "review_assurance_gap_spec"
            if not self.coding_basis():
                return "obtain_coding_authorization"
            return "resume_coder_against_current_plan" if self.coder_resume else "start_coder"
        if self.status == "code_approved":
            return "obtain_final_user_acceptance"
        for phase in (("spec",) if self.status.startswith("spec_") else (self.stage(self.current_scope),)):
            family = self.family(phase)
            if self.status in {family + "_changes_requested"}:
                if any(d["decision"] in {"reconsider", "clarify"} for fid, d in self.dispositions.items() if self.findings[fid]["phase"] == phase and not self.findings[fid].get("resolved")):
                    return "reconsider_" + phase + "_review"
                return self.repair_gate(phase) or ("start_planner_revision" if phase == "spec" else "start_coder_revision")
        if self.phases and self.status == "coding_in_progress":
            if self.current_scope.get("phase_id") in self.completed_phases:
                return "start_next_phase_coder"
        return {"coding_in_progress": "continue_coder", "blocked": "resolve_scoped_blocker",
                "coding_complete": "start_reviewer_review"}.get(self.status, "recover_invocation_or_output")


def replay(raw_log, reader_version=None, previous=None, *, new=False):
    require(isinstance(raw_log, dict), "Task log must be a JSON object")
    check_compatibility(raw_log.get("workflow_version"), reader_version)
    log = readable_log(raw_log)
    validate_shape("task-log", log)
    if new:
        validate_shape("task-log", raw_log)
        require("autonomy_level" in raw_log and "autonomy_level" in
                raw_log["history"][0]["details"]["initial_configuration"],
                "Record effective autonomy explicitly when initializing a task log")
    if previous is not None:
        count = len(previous["history"])
        require(json_values_equal(raw_log["history"][:count], previous["history"]), "History is append-only")
        replay(previous, reader_version)
        for entry in raw_log["history"][count:]:
            validate_shape("task-log-entry", entry)
        for key in raw_log.keys() - log.keys():
            require(key in previous and json_values_equal(raw_log[key], previous[key]),
                    f"Unknown top-level field in new data: {key}")
        require((previous.keys() - readable_log(previous).keys()) <= raw_log.keys(),
                "Historical top-level fields must be preserved")
        for key in log.keys() - {"history"}:
            if key not in previous or not json_values_equal(raw_log[key], previous[key]):
                require(json_values_equal(raw_log[key], log[key]), f"Unknown fields in new {key}")
        require(feature_directory(log, len(previous["history"])) == previous["feature_dir"], "Feature location changed without a new relocation event")
        for key in ("feature", "branch_context"):
            require(previous[key] == log[key], f"Immutable feature identity changed: {key}")
        require(version_at(log, len(previous["history"])) == previous["workflow_version"],
                "Workflow version changed without a transition from the preceding version")
    directory = validate_feature_directory(log["feature_dir"], log["feature"])
    for location in log_locations(log):
        validate_feature_directory(location, log["feature"])
    if any(e["event"] == "feature-relocated" for e in log["history"]):
        require(version_tuple(reader_version or workflow_version()) >= (2, 1, 1), "Relocated logs require a 2.1.1 or newer reader")
    for name in (*ARTIFACTS, "task_log"):
        suffix = ".json" if name == "task_log" else ".md"
        require(log[name + "_ref"] == directory + "/" + name + suffix, f"Invalid {name} reference")
    state = Replay(log)
    state.raw_log = raw_log
    for entry in log["history"]:
        try:
            state.append(entry)
        except (KeyError, TypeError) as exc:
            raise ValidationError(f"History {entry['id']} ({entry['event']}): missing prerequisite {exc}") from exc
        except ValidationError as exc:
            raise ValidationError(f"History {entry['id']} ({entry['event']}): {exc}") from exc
    require(state.directory == directory, "Effective feature directory disagrees with relocation history")
    require(state.version == log["workflow_version"], "Effective workflow version disagrees with transition history")
    require(log["status"] == state.status, "Top-level status disagrees with history")
    for key in ("capability", "assurance_level", "autonomy_level"):
        default = DEFAULT_AUTONOMY if key == "autonomy_level" else None
        require(log.get(key, default) == state.config.get(key, default),
                "Effective configuration disagrees with override history")
    return state


def recovered_output_action(state, output, workflow_action):
    """Return None when the observed return is accounted for and ordinary recovery can continue."""
    require(isinstance(output, dict) and output.get("event") in {*WRAPPERS, "coding-updated", "review-evidence-assessed"},
            "Recovered output must be an actual role return, not a user decision or pointer")
    history = state.raw_log["history"]
    event_id = output.get("id")
    if isinstance(event_id, str) and event_id in state.entries:
        require(json_values_equal(output, history[int(event_id) - 1]), f"Recovered output conflicts with recorded event {event_id}")
        return None

    value = output.get(WRAPPERS.get(output["event"], "details"))
    match = matching_return(history, value) if isinstance(value, dict) else None
    recorded = state.entries.get(match)
    if (recorded and not value.get("yielded") and event_id == str(len(history) + 1)
            and all(output.get(key) == recorded[key] for key in ("event", "actor", "requestor", "status"))):
        # A new ID and timestamp can wrap a return from a stage that has already finished.
        validate_shape("task-log-entry", output)
        return None

    candidate = deepcopy(state.raw_log)
    candidate["history"].append(output)
    candidate["status"] = output.get("status")
    replay(candidate, previous=state.raw_log)
    if not match:
        return "record_recovered_output"
    if output["event"] == "coding-updated" and value.get("yielded"):
        # An identical yield from a later native turn needs current liveness evidence.
        return "establish_invocation_liveness" if workflow_action == "recover_invocation_or_output" else workflow_action
    return None


def resume_action(log, observations=None, reader_version=None):
    state = replay(log, reader_version)
    observations = observations or {}
    workflow_action = action = state.next_action()
    delivery = observations.get("delivery", "unknown")
    unpublished_redirect = delivery == "uncommitted" and state.pending_reentry and state.inflight
    delivery_pending = delivery != "delivered" and not unpublished_redirect
    output = observations.get("unrecorded_output")
    output_action = None
    if not delivery_pending and output is not None:
        output_action = recovered_output_action(state, output, workflow_action)
    if delivery_pending:
        action = {"failed": "obtain_checkpoint_recovery_direction", "uncommitted": "validate_and_commit_checkpoint",
                  "committed": "deliver_authorized_checkpoint", "uncertain": "obtain_checkpoint_outcome_direction"}.get(delivery, "reconcile_checkpoint_delivery")
    elif output_action is not None:
        action = output_action
    elif observations.get("unrecorded_approval") is not None:
        approval = observations["unrecorded_approval"]
        require(isinstance(approval, dict) and approval.get("event") in {
            "spec-artifact-approved", "user-authorization-recorded", "implementation-complete"},
            "Recovered approval must be an actual user decision")
        candidate = deepcopy(log)
        candidate["history"].append(approval)
        candidate["status"] = approval.get("status")
        replay(candidate, previous=log)
        action = "record_recovered_approval"
    elif state.inflight and workflow_action == "recover_invocation_or_output":
        invocation = observations.get("invocation", "unknown")
        if (delivery == "delivered" and state.last_error and invocation in {"completed", "paused", "not_started"}
                and state.role_recovery_gate(state.last_error["invocation"]) is None):
            action = "retry_role"
        else:
            action = {"running": "recover_running_invocation", "completed": "record_recovered_output", "paused": "continue_existing_role_context",
                      "not_started": "invoke_recorded_role"}.get(invocation, "establish_invocation_liveness")
            if state.inflight == "Coder" and invocation == "completed":
                action = "recover_cumulative_coder_output"
    elif not state.inflight and observations.get("artifact_handoff_pending"):
        action = "recover_required_role_return"
    version = reader_version or workflow_version()
    advance = (delivery == "delivered" and version_tuple(version) >= (2, 2, 0)
            and version_tuple(version) > version_tuple(state.version)
            and output_action is None and not observations.get("unrecorded_approval") and not observations.get("artifact_handoff_pending")
            and (not state.inflight or observations.get("invocation") in {"paused", "not_started"}))
    role = state.inflight or ({"spec_in_progress": "Planner", "coding_in_progress": "Coder", "blocked": "Coder"}.get(state.status))
    active = state.active_context(role) if role in state.starts else None
    return {"status": state.status, "action": action, "workflow_action": workflow_action,
            **({"version_action": "advance_workflow_version", "installed_version": version} if advance else {}),
            "active_assignment": deepcopy(active),
            "capability": state.assignment(state.config, role, active) if active else None,
            "configuration": {**state.config, "autonomy_level": state.autonomy}, "configuration_ref": state.config_ref,
            "pending_reentry": state.pending_reentry,
            "coder_continuation": deepcopy(state.contexts.get(state.coder_resume)),
            "coding_basis": state.coding_basis(),
            "artifacts": state.artifacts, "approval_bases": state.approvals, "repair_cycles": state.cycles,
            "assurance_gaps": sorted(state.assurance_gaps), "known_issues": state.known_issues(),
            "work_scope": state.current_scope,
            "phase_readiness": {p["id"]: state.phase_ready(p["id"]) for p in state.phases[:-1]}}
