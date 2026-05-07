"""
Routing tests for FabricSkills.
Validates that user prompts route to the correct skill based on trigger keywords
and description matching. No external dependencies required.
"""
import pytest
import json
import re
from pathlib import Path


@pytest.fixture(scope="module")
def test_cases():
    """Load test cases from tests.json."""
    tests_json = Path(__file__).parent / "tests.json"
    return json.loads(tests_json.read_text(encoding="utf-8"))


def _score_skill(prompt: str, skill_data: dict) -> float:
    """Score how well a prompt matches a skill's description and content."""
    prompt_lower = prompt.lower()
    desc = skill_data["description"].lower()
    content = skill_data["content"].lower()

    score = 0.0

    # Extract trigger phrases from description (text after "Triggers:")
    trigger_match = re.search(r'triggers?:\s*(.+?)(?:\.\s*$|\Z)', desc, re.DOTALL)
    if trigger_match:
        trigger_text = trigger_match.group(1)
        triggers = [t.strip().strip('"').strip("'") for t in trigger_text.split(",")]
        for trigger in triggers:
            trigger_words = trigger.strip().split()
            matches = sum(1 for w in trigger_words if w in prompt_lower)
            if matches == len(trigger_words):
                score += 10.0  # Full trigger match
            elif matches > 0:
                score += matches * 2.0  # Partial trigger match

    # Check description keywords
    desc_words = set(re.findall(r'\b[a-z]{3,}\b', desc))
    prompt_words = set(re.findall(r'\b[a-z]{3,}\b', prompt_lower))
    overlap = desc_words & prompt_words
    score += len(overlap) * 0.5

    # Skill name tokens in prompt
    name_tokens = skill_data["name"].replace("-", " ").split()
    name_matches = sum(1 for t in name_tokens if t in prompt_lower)
    score += name_matches * 1.0

    return score


def _route_prompt(prompt: str, all_skills: dict) -> list[str]:
    """Route a prompt to the best matching skill(s)."""
    scores = {}
    for skill_name, data in all_skills.items():
        scores[skill_name] = _score_skill(prompt, data)

    if not scores:
        return []

    max_score = max(scores.values())
    if max_score == 0:
        return []

    # Return skills within 80% of the top score
    threshold = max_score * 0.8
    return sorted(
        [name for name, s in scores.items() if s >= threshold],
        key=lambda n: scores[n],
        reverse=True,
    )


# =============================================================================
# Routing Accuracy Tests
# =============================================================================

@pytest.mark.semantic
class TestPromptRouting:
    """Verify prompts from tests.json route to their expected skills."""

    # Prompts that are ambiguous for a simple keyword router (would need LLM)
    KNOWN_HARD = {
        "spark-consumption-livy-sanity",  # "Livy" not unique enough vs authoring
    }

    def test_routing_accuracy(self, all_skills, test_cases):
        """Each test case prompt should route to its expected skill."""
        failures = []
        for tc in test_cases:
            if tc["name"] in self.KNOWN_HARD:
                continue
            expected = tc.get("expectedSkills", [])
            if not expected:
                continue  # Skip tests without expected skills (e.g., agent tests)
            routed = _route_prompt(tc["prompt"], all_skills)
            for exp_skill in expected:
                if exp_skill not in routed[:3]:
                    failures.append(
                        f"  {tc['name']}: expected '{exp_skill}' in top-3 but got {routed[:3]}"
                    )
        assert not failures, "Routing failures:\n" + "\n".join(failures)


@pytest.mark.semantic
class TestMonitoringCliRouting:
    """Verify monitoring-specific prompts route to sqldw-operations-cli."""

    MONITORING_PROMPTS = [
        "What are the slowest queries in my warehouse?",
        "Analyze execution plans for long-running queries",
        "Which DW queries consumed the most CPU based on queryinsights?",
        "Run a DW performance baseline comparison for my warehouse",
        "Were there any SQL pool pressure events in my warehouse?",
        "Which tables should I cluster for better performance?",
        "Get Fabric DW best practices for ingestion",
        "Show me cache warmth analysis for my warehouse",
    ]

    def test_monitoring_prompts_route_correctly(self, all_skills):
        """Monitoring-themed prompts should route to sqldw-operations-cli."""
        failures = []
        for prompt in self.MONITORING_PROMPTS:
            routed = _route_prompt(prompt, all_skills)
            if not routed or routed[0] != "sqldw-operations-cli":
                failures.append(f"  '{prompt}' → {routed[:3]}")
        assert not failures, (
            "Prompts not routed to sqldw-operations-cli:\n" + "\n".join(failures)
        )


@pytest.mark.semantic
class TestSparkOperationsRouting:
    """Verify diagnostic prompts route to spark-operations-cli."""

    DIAGNOSTIC_PROMPTS = [
        "My Fabric notebook run failed; debug the Spark job and show the failure reason.",
        "Check Spark session health because my Livy session is stuck in starting.",
        "Diagnose a slow Spark query with Spark Advisor and resource usage metrics.",
        "Analyze Spark shuffle spill and data skew for a failed notebook execution.",
        "Diagnose the most recent failed pipeline run and identify which Spark activity caused the failure.",
        "Review the health and diagnose failures across the past operation runs for my lakehouse.",
        "Set up a local Spark History Server to inspect DAG and SQL plans for a Fabric Spark session.",
    ]

    def test_diagnostic_prompts_route_correctly(self, all_skills):
        """Diagnostic prompts should route to spark-operations-cli."""
        failures = []
        for prompt in self.DIAGNOSTIC_PROMPTS:
            routed = _route_prompt(prompt, all_skills)
            if not routed or routed[0] != "spark-operations-cli":
                failures.append(f"  '{prompt}' -> {routed[:3]}")
        assert not failures, (
            "Prompts not routed to spark-operations-cli:\n" + "\n".join(failures)
        )


@pytest.mark.semantic
class TestNoRoutingCollisions:
    """Verify that monitoring-cli and consumption-cli have distinct routing."""

    CLI_ONLY_PROMPTS = [
        "Run a SELECT query against my warehouse",
        "Connect to my Fabric lakehouse SQL endpoint with sqlcmd",
        "Show me the schema of nyctlc table using CLI",
    ]

    def test_cli_prompts_dont_route_to_monitoring(self, all_skills):
        """CLI consumption prompts should not route to the monitoring skill."""
        for prompt in self.CLI_ONLY_PROMPTS:
            routed = _route_prompt(prompt, all_skills)
            if routed and routed[0] == "sqldw-operations-cli":
                pytest.fail(
                    f"CLI prompt incorrectly routed to monitoring: '{prompt}' → {routed[:3]}"
                )
