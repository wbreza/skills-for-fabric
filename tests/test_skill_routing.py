"""
Routing tests for skills-for-fabric.

Validates that user prompts route to the correct skill based on
description matching (Jaccard similarity on trigger phrases).
"""
import re
import pytest


def tokenize(text: str) -> set[str]:
    """Lowercase tokenize, strip punctuation."""
    return set(re.findall(r"[a-z0-9%%]+", text.lower()))


def route_prompt(prompt: str, all_skills: dict) -> tuple[str, float]:
    """Route a prompt to the best-matching skill using Jaccard similarity."""
    prompt_tokens = tokenize(prompt)
    best_skill = None
    best_score = -1.0

    for skill_name, skill_data in all_skills.items():
        desc = skill_data.get("description", "")
        desc_tokens = tokenize(desc)
        if not desc_tokens:
            continue
        intersection = prompt_tokens & desc_tokens
        union = prompt_tokens | desc_tokens
        score = len(intersection) / len(union) if union else 0.0
        if score > best_score:
            best_score = score
            best_skill = skill_name

    return best_skill, best_score


# =============================================================================
# Spark Authoring — Notebook Code Authoring Routing (merged from notebook-authoring-cli)
# =============================================================================


@pytest.mark.routing
class TestSparkAuthoringNotebookRouting:
    """Prompts for notebook code authoring must route to spark-authoring-cli."""

    @pytest.mark.parametrize("prompt", [
        "Write PySpark code in a notebook cell to read a CSV file",
        "Write notebook code using notebookutils to mount ADLS Gen2 storage",
        "Write a %%sql cell to query a lakehouse table in a Fabric notebook",
        "Write a %%configure cell for a Fabric notebook with Spark development settings",
        "Write notebook code to run a child notebook with parameters",
        "Develop a PySpark notebook for Spark data engineering in Fabric",
        "Write notebook code to access resource files in a Fabric notebook cell",
        "Run notebook in Fabric workspace for data engineering",
        "Notebook deployment to a Fabric workspace",
    ])
    def test_routes_to_spark_authoring(self, prompt, all_skills):
        """Notebook code authoring prompts should route to spark-authoring-cli."""
        skill, score = route_prompt(prompt, all_skills)
        assert skill == "spark-authoring-cli", (
            f"Prompt '{prompt}' routed to '{skill}' (score={score:.3f}), "
            f"expected 'spark-authoring-cli'"
        )


# =============================================================================
# Spark Authoring — Original Infrastructure Routing
# =============================================================================


@pytest.mark.routing
class TestSparkAuthoringInfraRouting:
    """Prompts for Spark infrastructure management must route to spark-authoring-cli."""

    @pytest.mark.parametrize("prompt", [
        "Manage Fabric workspace resources and create a lakehouse for Spark development",
        "Develop a Spark notebook for data engineering workflows",
        "Spark development workspace setup with lakehouse configuration",
        "Pipeline design for data engineering orchestration in Fabric",
    ])
    def test_routes_to_spark_authoring(self, prompt, all_skills):
        """Spark infra prompts should route to spark-authoring-cli."""
        skill, score = route_prompt(prompt, all_skills)
        assert skill == "spark-authoring-cli", (
            f"Prompt '{prompt}' routed to '{skill}' (score={score:.3f}), "
            f"expected 'spark-authoring-cli'"
        )


# =============================================================================
# Boundary Tests — Must NOT route to spark-authoring-cli
# =============================================================================


@pytest.mark.routing
class TestSparkAuthoringBoundary:
    """Prompts for other skills must NOT route to spark-authoring-cli."""

    @pytest.mark.parametrize("prompt,expected_skill", [
        ("Show warehouse tables and run a T-SQL SELECT query to explore data", "sqldw-consumption-cli"),
        ("Run a KQL query against my Eventhouse database", "eventhouse-consumption-cli"),
        ("Execute a DAX query on a Power BI semantic model", "powerbi-consumption-cli"),
        ("Analyze lakehouse data with PySpark DataFrames using a Livy session", "spark-consumption-cli"),
    ])
    def test_does_not_route_to_spark_authoring(self, prompt, expected_skill, all_skills):
        """Non-authoring prompts should route to their respective skills."""
        skill, score = route_prompt(prompt, all_skills)
        assert skill == expected_skill, (
            f"Prompt '{prompt}' routed to '{skill}' (score={score:.3f}), "
            f"expected '{expected_skill}'"
        )
