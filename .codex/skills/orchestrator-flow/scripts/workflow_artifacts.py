"""Orchestrator Flow artifact validation using local schemas and the skill's VERSION symlink."""
from __future__ import annotations

import json
import re
from functools import lru_cache
from pathlib import Path
BUNDLE = Path(__file__).resolve().parent.parent

try:
    from jsonschema import Draft202012Validator, FormatChecker
    from jsonschema.exceptions import best_match
    from referencing import Registry, Resource
except ImportError as exc:
    raise SystemExit("Install validation dependencies: python -m pip install -r <workflow>/scripts/requirements.txt") from exc

SCHEMAS = {
    "common": "common.schema.json",
    "task-log": "task_log_schema.json",
    "repository-config": "repository_config.schema.json",
    **{name: f"wrappers/{name.replace('-', '_')}.schema.json" for name in (
        "spec-change-wrapper", "spec-review-wrapper", "change-wrapper", "review-wrapper")},
}


class ValidationError(ValueError):
    pass


def require(condition, message):
    if not condition:
        raise ValidationError(message)


def workflow_version(bundle=BUNDLE):
    version = Path(bundle) / "VERSION"
    require(version.is_symlink() and not version.readlink().is_absolute() and version.is_file(),
            f"Workflow setup: repair the real relative VERSION symlink in {bundle}")
    return version.read_text(encoding="utf-8").strip()


def version_tuple(value):
    require(isinstance(value, str) and re.fullmatch(r"(?:0|[1-9]\d*)\.(?:0|[1-9]\d*)\.(?:0|[1-9]\d*)", value),
            "Missing or invalid workflow_version; pre-2.0 logs require separately directed work")
    return tuple(map(int, value.split(".")))


def check_compatibility(writer, reader=None):
    written, current = version_tuple(writer), version_tuple(reader or workflow_version())
    require((2, 0, 0) <= written <= current and written[0] == current[0] == 2,
            f"Unsupported workflow version {writer!r} for reader {reader or workflow_version()}; stop before mutation")


@lru_cache(maxsize=4)
def load_schemas(bundle=BUNDLE):
    schemas = {name: json.loads((Path(bundle) / "references" / filename).read_text(encoding="utf-8"))
               for name, filename in SCHEMAS.items()}
    for value in schemas.values():
        Draft202012Validator.check_schema(value)
    registry = Registry().with_resources((value["$id"], Resource.from_contents(value)) for value in schemas.values())
    return schemas, registry


def validate_shape(kind, value, bundle=BUNDLE):
    schemas, registry = load_schemas(bundle)
    root = schemas["task-log" if kind == "task-log-entry" else kind]
    validator = Draft202012Validator(root, registry=registry, format_checker=FormatChecker())
    if kind == "task-log-entry":
        validator = validator.evolve(schema=root["properties"]["history"]["items"])
    error = best_match(validator.iter_errors(value))
    if error is not None:
        location = ".".join(map(str, error.absolute_path)) or "$"
        message = error.message if error.validator in {"required", "additionalProperties"} else f"violates {error.validator} constraint"
        raise ValidationError(f"{kind} {location}: {message[:300]}")


def readable_log(value, bundle=BUNDLE):
    """Keep declared fields for replay, leaving the recorded JSON untouched."""
    schemas, registry = load_schemas(bundle)
    root = schemas["task-log"]

    def project(value, schema, resolver):
        if "$ref" in schema:
            resolved = resolver.lookup(schema["$ref"])
            return project(value, resolved.contents, resolved.resolver)
        if isinstance(value, list) and isinstance(schema.get("items"), dict):
            return [project(item, schema["items"], resolver) for item in value]
        if not isinstance(value, dict):
            return value
        if "oneOf" in schema:
            branches = schema["oneOf"]
            # History events, work scopes and override targets have explicit
            # discriminators. Preserve an invalid discriminator for validation.
            for key in ("event", "kind", "target"):
                if all("const" in branch.get("properties", {}).get(key, {}) for branch in branches):
                    selected = next((branch for branch in branches
                                     if branch["properties"][key]["const"] == value.get(key)), None)
                    return project(value, selected, resolver) if selected else value
            # The two Planner revision shapes share fields and differ by presence.
            properties = {key: field for branch in branches for key, field in branch.get("properties", {}).items()}
            return {key: project(item, properties[key], resolver)
                    for key, item in value.items() if key in properties}
        if "anyOf" in schema:
            objects = [branch for branch in schema["anyOf"]
                       if "$ref" in branch or branch.get("type") == "object"]
            if len(objects) == 1:
                return project(value, objects[0], resolver)
        if "properties" in schema:
            return {key: project(item, schema["properties"][key], resolver)
                    for key, item in value.items() if key in schema["properties"]}
        return value

    return project(value, root, registry.resolver(root["$id"]))


def execution_provider(capability, assignment):
    return (assignment or {}).get("provider", capability["platform"])


def capability_assignments(capability):
    return (*capability["roles"].values(), *capability.get("stage_assignments", {}).values())


def validate_capability(config):
    capability = config["capability"]
    assignments = capability_assignments(capability)
    special = any(assignment["model"] == "platform_default" or
                  assignment["reasoning_effort"] in {"platform_default", "not_supported"}
                  for assignment in assignments)
    require(not special or capability["acknowledged_limitations"],
            "Native defaults/unsupported effort require acknowledged_limitations in feature configuration")
    require(all(a["model"] != "not_supported" for a in assignments),
            "Use platform_default for an acknowledged native model default, not not_supported")
    intermediate = capability.get("stage_assignments", {}).get("intermediate_reviewer")
    if intermediate:
        full = capability["roles"]["reviewer"]
        require(execution_provider(capability, intermediate) == execution_provider(capability, full),
                "Intermediate review retains the accepted Reviewer provider")
        require(intermediate["model"] == full["model"], "Intermediate review retains the accepted Reviewer model")
        effort = {"max": "high", "xhigh": "medium", "high": "low"}.get(full["reasoning_effort"])
        require(intermediate["reasoning_effort"] == effort if effort else bool(capability["acknowledged_limitations"]),
                "Intermediate effort must use the selected mapping or an explicitly accepted limitation for unmapped settings")


def work_scope(value):
    """The only implicit scope is the existing whole-feature operation."""
    return value.get("work_scope", {"kind": "feature"})


def validate_progress(value):
    tasks = value.get("task_progress", [])
    progress = {task["task_id"]: task for task in tasks}
    require(len(progress) == len(tasks), "Duplicate task progress identity")
    blocked = {task_id for blocker in value.get("blockers", []) for task_id in blocker["task_ids"]}
    independent = {task_id for blocker in value.get("blockers", []) for task_id in blocker["independent_task_ids"]}
    require((blocked | independent).issubset(progress), "Blocker reports must include progress for referenced tasks")
    require(not blocked.intersection(independent), "A blocked task cannot also be independent work")
    require(all(progress[task_id]["status"] in {"pending", "in_progress"} for task_id in independent),
            "Independent work must still be pending or in progress")


def all_findings(wrapper):
    return {finding["id"]: {**finding, "severity": severity}
            for severity, findings in wrapper["issue_details"].items() for finding in findings}


def validate_wrapper(kind, value):
    validate_shape(kind, value)
    artifacts = value.get("artifacts", value.get("reviewed_artifacts"))
    if kind == "change-wrapper" or value.get("output_kind") == "consolidated" or "reviewed_artifacts" in value:
        require(all(artifacts.values()), "Consolidated/review output requires all three artifacts")
    if kind == "spec-change-wrapper":
        phases = value.get("implementation_phases", [])
        require(not phases or len(phases) >= 2, "Implementation phases require at least two phases")
        require(len({p["id"] for p in phases}) == len(phases), "Duplicate phase identity")
        tasks = [t for p in phases for t in p["task_ids"]]
        require(len(set(tasks)) == len(tasks), "Tasks belong to exactly one phase")
        require(tasks == sorted(tasks, key=int), "Phase tasks must follow approved execution order")
    changes = value.get("artifact_changes", [])
    require(len({c["artifact"] for c in changes}) == len(changes), "Duplicate artifact change")
    for change in changes:
        old = change["previous_version"] or 0
        if change["change_kind"] == "progress":
            require(change["artifact"] == "tasks" and old > 0, "Progress requires existing tasks")
            require(change["current_version"] == old, "Task progress preserves its content version")
        else:
            require(change["current_version"] == old + 1, "Content versions increase once per logical update")
        require(artifacts[change["artifact"]] and artifacts[change["artifact"]]["version"] == change["current_version"],
                "Artifact snapshot disagrees with version change")
    if kind == "change-wrapper":
        validate_progress(value)
    if value["context"] is not None:
        if "checkpoint_commit" in value:
            no_artifacts = kind == "spec-change-wrapper" and not any(artifacts.values()) and not value.get("research_updates")
            require(value["checkpoint_commit"] is not None or no_artifacts and value["output_kind"] == "incremental",
                    "Artifact-bearing handoff requires its published checkpoint")
    if "issue_details" in value:
        findings = all_findings(value)
        require(len(findings) == sum(map(len, value["issue_details"].values())), "Duplicate finding ID")
        resolved = value.get("resolved_findings", [])
        require(len(set(resolved)) == len(resolved) and not set(resolved).intersection(findings),
                "Current and resolved finding identities must be unique and disjoint")
        require(all(d["finding_id"] in findings for d in value.get("dispositions", [])),
                "Dispositions belong to current findings; preserve resolved decisions in summary/evidence")
        validate_review_scope(value, initial=value.get("review_kind") == "initial",
                              repaired=value.get("review_kind") == "follow_up" and any(
                                  value.get(key) for key in ("repair_class", "changed_surfaces")))
        for report in value.get("evidence", []):
            if report.get("freshness") in {"reused", "revalidated"}:
                require(report.get("applicability_check"), "Reused/revalidated evidence needs an applicability check")
            if value["assurance_level"] == "maximum":
                require(report.get("freshness", "new") in {"new", "revalidated", "incomplete"}, "Maximum cannot merely reuse decision-critical evidence")
        if value["context"] is None:
            # Standalone user decisions are supplied directly. Embedding the same
            # result in a log later requires real historical authority in replay.
            responses = {d["finding_id"]: d for d in value.get("dispositions", [])}
            require(len(responses) == len(value.get("dispositions", [])) and set(responses).issubset(findings),
                    "Standalone dispositions must identify current unique findings")
            unresolved = []
            for fid, finding in findings.items():
                response = responses.get(fid, {})
                user_followup = (response.get("authority") == "user"
                                 and response.get("decision") in {"fix", "clarify", "reconsider"})
                if finding["severity"] == "nit" and not user_followup:
                    continue
                settled = response.get("decision") in {"defer", "accept_limitation", "reject"}
                permitted = response.get("authority") == "user" or (finding["severity"] != "must_fix"
                    and value["assurance_level"] != "maximum" and response.get("authority") == "policy"
                    and response.get("decision") in {"defer", "accept_limitation"})
                if not settled or not permitted:
                    unresolved.append(finding)
            expected = "false" if any(f["severity"] == "must_fix" for f in unresolved) else "conditional" if unresolved else "true"
            require(value["accepted"] == expected, f"Standalone acceptance must be {expected} under supplied decisions")
        if value["accepted"] == "true":
            require(all(not c["required"] or c["status"] == "pass" or c.get("disposition_ref")
                        for c in value.get("checks", [])), "Accepted review has an unresolved required check")
    return value


def validate_review_scope(value, *, initial, repaired=False):
    """Embedded review kind comes from its start; standalone reviews supply it."""
    if initial or value["assurance_level"] == "maximum":
        require(value["review_scope"] == "full", "Initial and Maximum reviews require complete coverage")
    if repaired:
        require(all(k in value for k in ("repair_class", "changed_surfaces", "scope_reason", "meaningful_change"))
                and value["repair_class"] is not None and value["changed_surfaces"] and value["scope_reason"],
                "Repair follow-up requires repair class, changed surfaces, scope reason and meaningful progress")
    if value.get("repair_class") == "architectural_systemic":
        require(value["review_scope"] == "full", "Architectural/systemic changes require full review")
    if value["assurance_level"] == "standard" and value.get("repair_class") == "bounded_correctness":
        require(value["review_scope"] in {"affected", "full"}, "Standard correctness repair includes neighboring contracts")


def json_values_equal(left, right):
    """Compare decoded JSON exactly, without bool/number coercion or Unicode normalization."""
    if type(left) is not type(right):
        return False
    if isinstance(left, dict):
        return left.keys() == right.keys() and all(json_values_equal(left[k], right[k]) for k in left)
    if isinstance(left, list):
        return len(left) == len(right) and all(json_values_equal(a, b) for a, b in zip(left, right))
    return left == right
