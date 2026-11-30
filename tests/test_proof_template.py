import copy
import hashlib
import json
import math
import unittest
from pathlib import Path
from urllib.parse import urlparse


ROOT = Path(__file__).resolve().parents[1]
FIXTURE_PATH = ROOT / "examples" / "fictional-proof.json"
DOCUMENTATION_PATH = ROOT / "docs" / "proof-to-interview.md"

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
PUBLIC_SNAPSHOT_PATHS = {
    "README.md",
    "SECURITY.md",
}


def load_fixture():
    with FIXTURE_PATH.open(encoding="utf-8") as handle:
        return json.load(handle)


def validate_proof(payload):
    """Return stable, user-facing refusal reasons for the documented contract."""
    errors = []
    exercise = payload.get("exercise", {})
    candidate = exercise.get("candidate", {})
    target_role = exercise.get("target_role", {})

    if (
        exercise.get("fictional") is not True
        or candidate.get("fictional") is not True
        or target_role.get("status") != "fictional"
    ):
        errors.append("mislabeled role: exercise, candidate, and target role must be fictional")

    if payload.get("argus_holds") != REQUIRED_HOLDS:
        errors.append("effect request: every Argus hold must remain held")
    if payload.get("effect_boundaries") != REQUIRED_BOUNDARIES:
        errors.append("effect request: every effect boundary must remain prohibited")

    assertion_index = {}
    for source in payload.get("sources", []):
        source_id = source.get("id")
        parsed_url = urlparse(source.get("url", ""))
        is_public_https_link = (
            source.get("kind") == "public_project"
            and source.get("accessed_as") == "public_link"
            and parsed_url.scheme == "https"
            and bool(parsed_url.hostname)
            and parsed_url.username is None
            and parsed_url.password is None
        )
        if not is_public_https_link:
            errors.append(f"private or invalid source: {source_id or '<missing>'}")

        snapshot_name = source.get("snapshot_path")
        snapshot_path = ROOT / snapshot_name if snapshot_name in PUBLIC_SNAPSHOT_PATHS else None
        if snapshot_path is None or not snapshot_path.is_file():
            errors.append(f"invalid public snapshot: {source_id or '<missing>'}")
        else:
            snapshot_digest = hashlib.sha256(snapshot_path.read_bytes()).hexdigest()
            if source.get("snapshot_sha256") != snapshot_digest:
                errors.append(f"source digest mismatch: {source_id or '<missing>'}")

        for assertion in source.get("assertions", []):
            reference = f"{source_id}#{assertion.get('id')}"
            if not source_id or not assertion.get("id") or reference in assertion_index:
                errors.append(f"invalid source assertion: {reference}")
                continue
            assertion_index[reference] = assertion

    proof_items = payload.get("proof_items", [])
    if not proof_items:
        errors.append("unsupported achievement: at least one proof item is required")

    for item in proof_items:
        item_id = item.get("id", "<missing>")
        role = item.get("role", {})
        if (
            role.get("status") != "fictional"
            or role.get("relationship_to_source") != "public_source_reviewer"
            or role.get("claimed_contribution") is not False
        ):
            errors.append(f"mislabeled role: {item_id}")

        achievement = item.get("achievement", {})
        source_references = achievement.get("source_assertion_ids", [])
        if (
            achievement.get("status") != "fictional_exercise"
            or not achievement.get("statement")
            or not achievement.get("limitations")
            or not source_references
            or any(reference not in assertion_index for reference in source_references)
        ):
            errors.append(f"unsupported achievement: {item_id}")

        for metric in item.get("metrics", []):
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
                errors.append(f"fabricated metric: {item_id}")

        interview = item.get("interview", {})
        answer = interview.get("answer", "").lower()
        if (
            not interview.get("prompt")
            or not interview.get("follow_up")
            or "fictional" not in answer
            or "public-source reader" not in answer
            or "did not build or operate" not in answer
        ):
            errors.append(f"mislabeled role: interview answer for {item_id}")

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

    def test_argus_holds_and_effect_boundaries_remain_closed(self):
        self.assertEqual(self.fixture["argus_holds"], REQUIRED_HOLDS)
        self.assertEqual(self.fixture["effect_boundaries"], REQUIRED_BOUNDARIES)
        self.assertEqual(collect_action_routing_keys(self.fixture), set())

    def test_documentation_records_the_refusal_contract(self):
        documentation = DOCUMENTATION_PATH.read_text(encoding="utf-8")
        for required_text in (
            "## Argus holds and safety boundary",
            "**Unsupported achievement:**",
            "**Fabricated metric:**",
            "**Mislabeled role:**",
            "../examples/fictional-proof.json",
        ):
            with self.subTest(required_text=required_text):
                self.assertIn(required_text, documentation)


if __name__ == "__main__":
    unittest.main()
