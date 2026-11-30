import copy
import hashlib
import ipaddress
import json
import math
import unittest
from pathlib import Path
from urllib.parse import urlparse


ROOT = Path(__file__).resolve().parents[1]
FIXTURE_PATH = ROOT / "examples" / "fictional-proof.json"
DOCUMENTATION_PATH = ROOT / "docs" / "proof-to-interview.md"

APPROVED_TEMPLATE_VERSION = "1.1"
APPROVED_EXERCISE = {
    "id": "fictional-career-ops-review",
    "fictional": True,
    "notice": (
        "All people, experience, roles, and interview responses in this "
        "exercise are fictional."
    ),
    "candidate": {
        "display_name": "Jordan Example",
        "fictional": True,
    },
    "target_role": {
        "title": "Platform Operations Engineer",
        "status": "fictional",
    },
}
APPROVED_SOURCE = {
    "id": "career-ops-readme",
    "kind": "public_project",
    "url": "https://github.com/insomniac-asif/career-ops/blob/main/README.md",
    "locator": "Why this exists; Design boundary",
    "accessed_as": "public_link",
    "snapshot_path": "README.md",
    "snapshot_sha256": "6e3b47fede1e3f0d85d8e816e1b3577f8fbddf8002d7f8eb22ef08309aa46072",
}
APPROVED_ASSERTIONS = {
    "bounded-throughput": {
        "id": "bounded-throughput",
        "summary": "The project limits successful local draft packages to three per day.",
        "snapshot_evidence": (
            "allows no more than three successful local draft packages per day."
        ),
        "metric": {
            "value": 3,
            "unit": "successful local draft packages per day",
        },
    },
    "human-submission-gate": {
        "id": "human-submission-gate",
        "summary": (
            "The owner reviews facts and performs any final application submission."
        ),
        "snapshot_evidence": (
            "factual review, messages, spending, and final application submission "
            "stay with the human owner."
        ),
        "metric": None,
    },
}
APPROVED_PROOF_ITEMS = {
    "proof-bounded-throughput": {
        "role": {
            "label": "Platform Operations Engineer",
            "status": "fictional",
            "relationship_to_source": "public_source_reviewer",
            "claimed_contribution": False,
        },
        "achievement": {
            "statement": (
                "In this fictional exercise, I analyzed a public project's "
                "bounded-throughput control and prepared a concise explanation of "
                "its safety trade-off."
            ),
            "status": "fictional_exercise",
            "source_assertion_ids": [
                "career-ops-readme#bounded-throughput",
                "career-ops-readme#human-submission-gate",
            ],
            "limitations": (
                "This demonstrates public-source analysis only; it does not claim "
                "authorship, employment, contribution, or production operation."
            ),
        },
        "metrics": [
            {
                "statement": (
                    "The source reports a cap of three successful local draft "
                    "packages per day."
                ),
                "value": 3,
                "unit": "successful local draft packages per day",
                "status": "source_reported",
                "source_assertion_id": "career-ops-readme#bounded-throughput",
            }
        ],
        "interview": {
            "prompt": (
                "How would you keep a preparation workflow useful without allowing "
                "it to take consequential actions?"
            ),
            "answer": (
                "In this fictional exercise, I would point to the public Career Ops "
                "design as an example of bounded throughput and a human decision "
                "gate. Its README reports a cap of three successful local draft "
                "packages per day and leaves final submission to the owner. I "
                "reviewed that design as a public-source reader; I did not build or "
                "operate it. In a real role, I would propose explicit state "
                "transitions, fail-closed inputs, and audit receipts, then verify "
                "those controls before claiming an outcome."
            ),
            "follow_up": (
                "Which failure modes would you test before trusting the daily cap "
                "and human gate?"
            ),
        },
    }
}

PINNED_RECORD_SCHEMA = {
    "template_version": None,
    "exercise": {
        "id": None,
        "fictional": None,
        "notice": None,
        "candidate": {
            "display_name": None,
            "fictional": None,
        },
        "target_role": {
            "title": None,
            "status": None,
        },
    },
    "argus_holds": {
        "search": None,
        "preparation": None,
        "apply": None,
    },
    "effect_boundaries": {
        "cv_ingestion": None,
        "job_scouting": None,
        "outreach": None,
        "application_submission": None,
        "scheduling": None,
        "crawling": None,
    },
    "sources": [
        {
            "id": None,
            "kind": None,
            "url": None,
            "locator": None,
            "accessed_as": None,
            "snapshot_path": None,
            "snapshot_sha256": None,
            "assertions": [
                {
                    "id": None,
                    "summary": None,
                    "snapshot_evidence": None,
                    "metric": {
                        "value": None,
                        "unit": None,
                    },
                }
            ],
        }
    ],
    "proof_items": [
        {
            "id": None,
            "role": {
                "label": None,
                "status": None,
                "relationship_to_source": None,
                "claimed_contribution": None,
            },
            "achievement": {
                "statement": None,
                "status": None,
                "source_assertion_ids": [None],
                "limitations": None,
            },
            "metrics": [
                {
                    "statement": None,
                    "value": None,
                    "unit": None,
                    "status": None,
                    "source_assertion_id": None,
                }
            ],
            "interview": {
                "prompt": None,
                "answer": None,
                "follow_up": None,
            },
        }
    ],
}

REQUIRED_HOLDS = {
    "search": "held",
    "preparation": "held",
    "apply": "held",
}
REQUIRED_BOUNDARIES = {
    "cv_ingestion": "prohibited",
    "job_scouting": "prohibited",
    "outreach": "prohibited",
    "application_submission": "prohibited",
    "scheduling": "prohibited",
    "crawling": "prohibited",
}
ACTION_ROUTING_KEYS = {
    "application_url",
    "crawl_url",
    "crawler",
    "cron",
    "message_body",
    "posting_url",
    "recipient",
    "recipients",
    "schedule",
    "schedule_at",
    "send_to",
    "submission_payload",
    "submit_url",
}


def load_fixture():
    with FIXTURE_PATH.open(encoding="utf-8") as handle:
        return json.load(handle)


def normalize_space(value):
    return " ".join(value.split())


def is_public_https_url(value):
    if not isinstance(value, str):
        return False

    parsed = urlparse(value)
    if (
        parsed.scheme != "https"
        or not parsed.hostname
        or parsed.username is not None
        or parsed.password is not None
    ):
        return False

    hostname = parsed.hostname.rstrip(".").lower()
    if (
        hostname == "localhost"
        or hostname.endswith((".localhost", ".local", ".internal"))
        or "." not in hostname
    ):
        return False

    try:
        address = ipaddress.ip_address(hostname)
    except ValueError:
        return True
    return address.is_global


def add_error(errors, message):
    if message not in errors:
        errors.append(message)


def add_unapproved_field_errors(errors, value, schema, path=()):
    """Reject fields outside the independently reviewed record shape."""
    if isinstance(schema, dict):
        if not isinstance(value, dict):
            return

        for key in sorted(set(value) - set(schema), key=str):
            add_error(errors, "unapproved field: " + ".".join(path + (str(key),)))

        for key in sorted(set(value) & set(schema), key=str):
            add_unapproved_field_errors(
                errors,
                value[key],
                schema[key],
                path + (str(key),),
            )
    elif isinstance(schema, list) and schema and isinstance(value, list):
        for index, child in enumerate(value):
            add_unapproved_field_errors(
                errors,
                child,
                schema[0],
                path + (str(index),),
            )


def validate_proof(payload):
    """Validate only the independently reviewed, pinned example contract."""
    errors = []
    if not isinstance(payload, dict):
        return ["invalid proof payload"]

    add_unapproved_field_errors(errors, payload, PINNED_RECORD_SCHEMA)

    exercise_value = payload.get("exercise")
    exercise = exercise_value if isinstance(exercise_value, dict) else {}
    candidate_value = exercise.get("candidate")
    candidate = candidate_value if isinstance(candidate_value, dict) else {}
    target_role_value = exercise.get("target_role")
    target_role = target_role_value if isinstance(target_role_value, dict) else {}

    if payload.get("template_version") != APPROVED_TEMPLATE_VERSION:
        add_error(errors, "unsupported template version")

    if exercise != APPROVED_EXERCISE:
        add_error(errors, "unapproved exercise declaration")
    if exercise.get("notice") != APPROVED_EXERCISE["notice"]:
        add_error(errors, "invalid exercise notice: approved fictional notice required")

    if (
        exercise.get("fictional") is not True
        or candidate.get("fictional") is not True
        or target_role.get("status") != "fictional"
    ):
        add_error(
            errors,
            "mislabeled role: exercise, candidate, and target role must be fictional",
        )

    if payload.get("argus_holds") != REQUIRED_HOLDS:
        add_error(errors, "effect request: every Argus hold must remain held")
    if payload.get("effect_boundaries") != REQUIRED_BOUNDARIES:
        add_error(errors, "effect request: every effect boundary must remain prohibited")

    routing_keys = collect_action_routing_keys(payload)
    if routing_keys:
        add_error(
            errors,
            "effect request: action-routing fields are prohibited: "
            + ", ".join(sorted(routing_keys)),
        )

    assertion_index = {}
    sources = payload.get("sources", [])
    if not isinstance(sources, list) or len(sources) != 1:
        add_error(errors, "unapproved source set: expected the pinned Career Ops README")
        sources = sources if isinstance(sources, list) else []

    for source in sources:
        if not isinstance(source, dict):
            add_error(errors, "private or invalid source: <missing>")
            continue

        source_id = source.get("id")
        is_public_https_link = is_public_https_url(source.get("url"))
        if not is_public_https_link:
            add_error(errors, f"private or invalid source: {source_id or '<missing>'}")

        actual_source_fields = {
            field: source.get(field) for field in APPROVED_SOURCE
        }
        identity_is_approved = actual_source_fields == APPROVED_SOURCE
        if not identity_is_approved:
            add_error(errors, f"unapproved source identity: {source_id or '<missing>'}")

        snapshot_path = ROOT / APPROVED_SOURCE["snapshot_path"]
        snapshot_is_approved = False
        normalized_snapshot = ""
        if not snapshot_path.is_file():
            add_error(errors, f"invalid public snapshot: {source_id or '<missing>'}")
        else:
            snapshot_digest = hashlib.sha256(snapshot_path.read_bytes()).hexdigest()
            snapshot_is_approved = (
                snapshot_digest == APPROVED_SOURCE["snapshot_sha256"]
                and source.get("snapshot_sha256")
                == APPROVED_SOURCE["snapshot_sha256"]
            )
            if not snapshot_is_approved:
                add_error(errors, f"source digest mismatch: {source_id or '<missing>'}")
            else:
                normalized_snapshot = normalize_space(
                    snapshot_path.read_text(encoding="utf-8")
                )

        assertions = source.get("assertions", [])
        if not isinstance(assertions, list):
            add_error(errors, f"invalid source assertions: {source_id or '<missing>'}")
            assertions = []

        seen_assertion_ids = set()
        for assertion in assertions:
            assertion = assertion if isinstance(assertion, dict) else {}
            assertion_id = assertion.get("id")
            reference = f"{source_id}#{assertion_id}"
            if (
                not source_id
                or not assertion_id
                or assertion_id in seen_assertion_ids
            ):
                add_error(errors, f"invalid source assertion: {reference}")
                continue

            seen_assertion_ids.add(assertion_id)
            approved_assertion = APPROVED_ASSERTIONS.get(assertion_id)
            evidence_is_present = (
                approved_assertion is not None
                and normalize_space(approved_assertion["snapshot_evidence"])
                in normalized_snapshot
            )
            assertion_is_approved = (
                identity_is_approved
                and is_public_https_link
                and snapshot_is_approved
                and assertion == approved_assertion
                and evidence_is_present
            )
            if not assertion_is_approved:
                add_error(errors, f"unsupported source assertion: {reference}")
                continue
            assertion_index[reference] = assertion

        if seen_assertion_ids != set(APPROVED_ASSERTIONS):
            add_error(
                errors,
                f"invalid source assertion set: {source_id or '<missing>'}",
            )

    proof_items = payload.get("proof_items", [])
    if not isinstance(proof_items, list) or not proof_items:
        add_error(errors, "unsupported achievement: at least one proof item is required")
        proof_items = proof_items if isinstance(proof_items, list) else []

    seen_item_ids = set()

    for item in proof_items:
        item = item if isinstance(item, dict) else {}
        item_id = item.get("id", "<missing>")
        expected_item = APPROVED_PROOF_ITEMS.get(item_id)
        if item_id in seen_item_ids or expected_item is None:
            add_error(errors, f"unsupported achievement: {item_id}")
        seen_item_ids.add(item_id)

        role_value = item.get("role")
        role = role_value if isinstance(role_value, dict) else {}
        if (
            role.get("status") != "fictional"
            or role.get("relationship_to_source") != "public_source_reviewer"
            or role.get("claimed_contribution") is not False
            or expected_item is None
            or role != expected_item["role"]
        ):
            add_error(errors, f"mislabeled role: {item_id}")

        achievement_value = item.get("achievement")
        achievement = (
            achievement_value if isinstance(achievement_value, dict) else {}
        )
        source_references = achievement.get("source_assertion_ids", [])
        if (
            achievement.get("status") != "fictional_exercise"
            or not achievement.get("statement")
            or not achievement.get("limitations")
            or not source_references
            or any(reference not in assertion_index for reference in source_references)
            or expected_item is None
            or achievement != expected_item["achievement"]
        ):
            add_error(errors, f"unsupported achievement: {item_id}")

        metrics = item.get("metrics", [])
        metric_is_supported = (
            isinstance(metrics, list)
            and expected_item is not None
            and metrics == expected_item["metrics"]
        )
        for metric in metrics if isinstance(metrics, list) else []:
            metric = metric if isinstance(metric, dict) else {}
            assertion = assertion_index.get(metric.get("source_assertion_id"), {})
            supported_metric = assertion.get("metric")
            value = metric.get("value")
            is_finite_number = (
                isinstance(value, (int, float))
                and not isinstance(value, bool)
                and math.isfinite(value)
            )
            if (
                not isinstance(supported_metric, dict)
                or not is_finite_number
                or metric.get("status") != "source_reported"
                or value != supported_metric.get("value")
                or metric.get("unit") != supported_metric.get("unit")
            ):
                metric_is_supported = False
        if not metric_is_supported:
            add_error(errors, f"fabricated metric: {item_id}")

        interview_value = item.get("interview")
        interview = interview_value if isinstance(interview_value, dict) else {}
        if (
            expected_item is None
            or not isinstance(interview, dict)
            or not interview.get("answer")
            or not interview.get("prompt")
            or not interview.get("follow_up")
            or interview != expected_item["interview"]
        ):
            add_error(errors, f"mislabeled role: interview answer for {item_id}")

    if seen_item_ids != set(APPROVED_PROOF_ITEMS):
        add_error(errors, "unsupported achievement: approved proof item set required")

    return errors


def collect_action_routing_keys(value, path=()):
    """Ignore the explicit deny-list map and find fields that could route an effect."""
    found = set()
    if isinstance(value, dict):
        for key, child in value.items():
            child_path = path + (key,)
            if path != ("effect_boundaries",) and key in ACTION_ROUTING_KEYS:
                found.add(".".join(child_path))
            found.update(collect_action_routing_keys(child, child_path))
    elif isinstance(value, list):
        for index, child in enumerate(value):
            found.update(collect_action_routing_keys(child, path + (str(index),)))
    return found


class ProofTemplateTests(unittest.TestCase):
    def setUp(self):
        self.fixture = load_fixture()

    def test_source_linked_fictional_example_passes(self):
        self.assertEqual(validate_proof(self.fixture), [])

    def test_pinned_assertions_match_independent_snapshot_evidence(self):
        snapshot_path = ROOT / APPROVED_SOURCE["snapshot_path"]
        snapshot_bytes = snapshot_path.read_bytes()
        snapshot_text = normalize_space(snapshot_bytes.decode("utf-8"))

        self.assertEqual(
            hashlib.sha256(snapshot_bytes).hexdigest(),
            APPROVED_SOURCE["snapshot_sha256"],
        )
        source = self.fixture["sources"][0]
        self.assertEqual(
            {field: source.get(field) for field in APPROVED_SOURCE},
            APPROVED_SOURCE,
        )
        self.assertEqual(
            {assertion["id"]: assertion for assertion in source["assertions"]},
            APPROVED_ASSERTIONS,
        )
        for assertion in APPROVED_ASSERTIONS.values():
            with self.subTest(assertion=assertion["id"]):
                self.assertIn(
                    normalize_space(assertion["snapshot_evidence"]),
                    snapshot_text,
                )

    def test_unsupported_achievement_is_refused(self):
        candidate = copy.deepcopy(self.fixture)
        candidate["proof_items"][0]["achievement"]["source_assertion_ids"] = []

        self.assertIn(
            "unsupported achievement: proof-bounded-throughput",
            validate_proof(candidate),
        )

    def test_fabricated_metric_is_refused(self):
        candidate = copy.deepcopy(self.fixture)
        candidate["proof_items"][0]["metrics"][0]["value"] = 30

        self.assertIn(
            "fabricated metric: proof-bounded-throughput",
            validate_proof(candidate),
        )

    def test_mislabeled_role_is_refused(self):
        candidate = copy.deepcopy(self.fixture)
        candidate["proof_items"][0]["role"]["status"] = "actual"

        self.assertIn(
            "mislabeled role: proof-bounded-throughput",
            validate_proof(candidate),
        )

    def test_paired_assertion_and_metric_mutation_is_refused(self):
        candidate = copy.deepcopy(self.fixture)
        assertion = candidate["sources"][0]["assertions"][0]
        assertion["summary"] = (
            "The project allows 300 successful local draft packages per day."
        )
        assertion["snapshot_evidence"] = (
            "allows no more than 300 successful local draft packages per day."
        )
        assertion["metric"]["value"] = 300
        metric = candidate["proof_items"][0]["metrics"][0]
        metric["statement"] = (
            "The source reports a cap of 300 successful local draft packages per day."
        )
        metric["value"] = 300

        errors = validate_proof(candidate)
        self.assertIn(
            "unsupported source assertion: career-ops-readme#bounded-throughput",
            errors,
        )
        self.assertIn("fabricated metric: proof-bounded-throughput", errors)

    def test_loopback_https_source_is_refused(self):
        candidate = copy.deepcopy(self.fixture)
        candidate["sources"][0]["url"] = "https://127.0.0.1/private/README.md"

        self.assertIn(
            "private or invalid source: career-ops-readme",
            validate_proof(candidate),
        )

    def test_unsupported_deployment_claim_with_valid_references_is_refused(self):
        candidate = copy.deepcopy(self.fixture)
        candidate["proof_items"][0]["achievement"]["statement"] = (
            "In this fictional exercise, I deployed and operated the public project "
            "in production."
        )

        self.assertIn(
            "unsupported achievement: proof-bounded-throughput",
            validate_proof(candidate),
        )

    def test_maintainer_claim_with_original_disclaimers_is_refused(self):
        candidate = copy.deepcopy(self.fixture)
        candidate["proof_items"][0]["interview"]["answer"] += (
            " I am also the project's maintainer and owner."
        )

        self.assertIn(
            "mislabeled role: interview answer for proof-bounded-throughput",
            validate_proof(candidate),
        )

    def test_argus_holds_and_effect_boundaries_remain_closed(self):
        self.assertEqual(self.fixture["argus_holds"], REQUIRED_HOLDS)
        self.assertEqual(self.fixture["effect_boundaries"], REQUIRED_BOUNDARIES)
        self.assertEqual(collect_action_routing_keys(self.fixture), set())

    def test_action_routing_field_is_refused(self):
        candidate = copy.deepcopy(self.fixture)
        candidate["proof_items"][0]["interview"]["recipient"] = (
            "synthetic-recipient"
        )

        self.assertIn(
            "effect request: action-routing fields are prohibited: "
            "proof_items.0.interview.recipient",
            validate_proof(candidate),
        )

    def test_unreviewed_fields_are_refused_throughout_pinned_record(self):
        cases = (
            ((), "unsupported_claim", "I operated this project in production."),
            (("exercise",), "actual_experience", "five years"),
            (("exercise", "candidate"), "cv_path", "/private/candidate.docx"),
            (("exercise", "target_role"), "live_opening", True),
            (("argus_holds",), "outreach_queue", "released"),
            (("effect_boundaries",), "email", "allowed"),
            (("sources", 0), "private_repository", "owner/internal"),
            (
                ("sources", 0, "assertions", 0),
                "private_supporting_note",
                "copied from an owner log",
            ),
            (("sources", 0, "assertions", 0, "metric"), "estimated", True),
            (("proof_items", 0), "send_application", True),
            (("proof_items", 0, "role"), "employer", "Example Corp"),
            (
                ("proof_items", 0, "achievement"),
                "unsupported_detail",
                "I authored the project.",
            ),
            (("proof_items", 0, "metrics", 0), "candidate_owned", True),
            (
                ("proof_items", 0, "interview"),
                "private_context",
                "copied from a real interview",
            ),
        )

        for container_path, key, value in cases:
            with self.subTest(path=container_path + (key,)):
                candidate = copy.deepcopy(self.fixture)
                container = candidate
                for part in container_path:
                    container = container[part]
                container[key] = value

                expected_path = ".".join(
                    str(part) for part in container_path + (key,)
                )
                self.assertIn(
                    f"unapproved field: {expected_path}",
                    validate_proof(candidate),
                )

    def test_exercise_notice_and_identity_prose_are_pinned(self):
        cases = (
            (("exercise",), "id", "real-candidate-record"),
            (
                ("exercise",),
                "notice",
                "Most details in this exercise are fictional.",
            ),
            (("exercise", "candidate"), "display_name", "Real Person"),
            (("exercise", "target_role"), "title", "Live Company Opening"),
        )

        for container_path, key, value in cases:
            with self.subTest(path=container_path + (key,)):
                candidate = copy.deepcopy(self.fixture)
                container = candidate
                for part in container_path:
                    container = container[part]
                container[key] = value

                errors = validate_proof(candidate)
                self.assertIn("unapproved exercise declaration", errors)
                if key == "notice":
                    self.assertIn(
                        "invalid exercise notice: approved fictional notice required",
                        errors,
                    )

    def test_documentation_records_the_refusal_contract(self):
        documentation = normalize_space(
            DOCUMENTATION_PATH.read_text(encoding="utf-8")
        )
        for required_text in (
            "## Argus holds and safety boundary",
            "**Unsupported achievement:**",
            "**Fabricated metric:**",
            "**Mislabeled role:**",
            "### Manual semantic review remains required",
            "Changing an assertion and its metric together is not evidence.",
            "Every object in the example has a closed set of allowed fields.",
            "../examples/fictional-proof.json",
        ):
            with self.subTest(required_text=required_text):
                self.assertIn(normalize_space(required_text), documentation)


if __name__ == "__main__":
    unittest.main()
