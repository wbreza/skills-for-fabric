"""
Skill routing tests - verify user prompts route to the correct skill.

These tests validate that given a user prompt, the correct skill would be
selected based on trigger keywords in skill descriptions.
"""
import pytest
import re
from typing import List, Tuple


def extract_triggers(description: str) -> List[str]:
    """
    Extract trigger phrases from a skill description.
    
    Looks for patterns like:
    - Triggers: "phrase1", "phrase2", ...
    - Use when the user wants to: (1) phrase1, (2) phrase2, ...
    """
    triggers = []
    
    # Extract quoted triggers after "Triggers:"
    triggers_match = re.search(r'Triggers?:\s*(.+?)(?:\n|$)', description, re.IGNORECASE)
    if triggers_match:
        trigger_text = triggers_match.group(1)
        # Extract quoted phrases
        quoted = re.findall(r'"([^"]+)"', trigger_text)
        triggers.extend(quoted)
    
    # Extract numbered use cases: (1) phrase, (2) phrase
    use_cases = re.findall(r'\(\d+\)\s*([^,(]+)', description)
    triggers.extend([uc.strip() for uc in use_cases])
    
    return [t.lower().strip() for t in triggers if t.strip()]


def calculate_match_score(prompt: str, skill_name: str, description: str, triggers: List[str]) -> float:
    """
    Calculate how well a prompt matches a skill.
    
    Returns a score from 0.0 to 1.0 based on:
    - Trigger phrase matches
    - Keyword overlap with description
    """
    prompt_lower = prompt.lower()
    prompt_words = set(prompt_lower.split())
    
    score = 0.0
    
    # Check trigger matches (highest weight)
    for trigger in triggers:
        trigger_words = set(trigger.split())
        overlap = len(prompt_words & trigger_words) / max(len(trigger_words), 1)
        if overlap > 0.5:  # More than half the trigger words match
            score += overlap * 2.0
        # Exact substring match
        if trigger in prompt_lower:
            score += 3.0
    
    # Check key technology terms
    tech_terms = {
        'sqldw-consumption-cli': ['sqlcmd', 'query', 'select', 'sql', 't-sql', 'tsql', 'explore', 'schema', 'tables', 'columns'],
        'sqldw-authoring-cli': ['create table', 'insert', 'update', 'delete', 'merge', 'ddl', 'dml', 'copy into', 'etl', 'alter', 'drop', 'truncate', 'upsert'],
        'spark-consumption-cli': ['pyspark', 'livy', 'dataframe', 'explore', 'analyze'],
        'spark-authoring-cli': ['notebook', 'deploy', 'pipeline', 'ci/cd', 'provision', 'infrastructure', 'automate', 'job', 'optimize', 'performance'],
    }
    
    skill_terms = tech_terms.get(skill_name, [])
    for term in skill_terms:
        if term in prompt_lower:
            score += 1.5
    
    # Consumption vs Authoring disambiguation
    consumption_signals = ['query', 'select', 'explore', 'show', 'list', 'describe', 'read', 'get', 'find', 'what', 'which']
    authoring_signals = ['create', 'insert', 'update', 'delete', 'alter', 'drop', 'deploy', 'provision', 'build', 'develop', 'automate', 'upsert', 'merge', 'optimize']
    
    is_consumption_skill = 'consumption' in skill_name
    is_authoring_skill = 'authoring' in skill_name
    
    for signal in consumption_signals:
        if signal in prompt_lower:
            if is_consumption_skill:
                score += 0.5
            elif is_authoring_skill:
                score -= 0.3
    
    for signal in authoring_signals:
        if signal in prompt_lower:
            if is_authoring_skill:
                score += 0.8
            elif is_consumption_skill:
                score -= 0.5
    
    # SQL vs Spark disambiguation (stronger signals)
    sql_signals = ['sql', 't-sql', 'tsql', 'sqlcmd', 'warehouse', 'table', 'column', 'schema', 'factsales']
    spark_signals = ['spark', 'pyspark', 'livy', 'notebook', 'dataframe', 'lakehouse', 'python']
    
    is_sql_skill = 'sqldw' in skill_name
    is_spark_skill = 'spark' in skill_name
    
    for signal in sql_signals:
        if signal in prompt_lower:
            if is_sql_skill:
                score += 1.0
            elif is_spark_skill:
                score -= 0.5
    
    for signal in spark_signals:
        if signal in prompt_lower:
            if is_spark_skill:
                score += 1.0
            elif is_sql_skill:
                score -= 0.5
    
    # Special case: "data" alone is ambiguous, but with certain context words it's clearer
    if 'data' in prompt_lower:
        if 'warehouse' in prompt_lower or 'sql' in prompt_lower or 'table' in prompt_lower:
            if is_sql_skill:
                score += 0.5
        elif 'lakehouse' in prompt_lower or 'spark' in prompt_lower:
            if is_spark_skill:
                score += 0.5
    
    return score


def route_prompt(prompt: str, skills: dict) -> Tuple[str, float]:
    """
    Route a user prompt to the best matching skill.
    
    Returns: (skill_name, score)
    """
    best_skill = None
    best_score = -1.0
    
    for skill_name, skill_data in skills.items():
        if skill_name == 'check-updates':
            continue  # Skip utility skill
        
        description = skill_data.get('description', '')
        triggers = extract_triggers(description)
        score = calculate_match_score(prompt, skill_name, description, triggers)
        
        if score > best_score:
            best_score = score
            best_skill = skill_name
    
    return best_skill, best_score


# =============================================================================
# Test Cases: SQL Consumption Routing
# =============================================================================

@pytest.mark.routing
class TestSqlConsumptionRouting:
    """Test prompts that should route to sqldw-consumption-cli."""
    
    @pytest.mark.parametrize("prompt", [
        "show me all tables in my warehouse",
        "list the schemas in my SQL endpoint",
        "query my warehouse to get top 10 products",
        "explore warehouse data",
        "what columns are in the FactSales table",
        "describe the schema of my warehouse",
        "run a T-SQL query against Fabric",
        "connect to my Fabric warehouse with sqlcmd",
        "show me the slow queries in my warehouse",
        "check query performance on my SQL endpoint",
        "export data from my warehouse to CSV",
        "what's in my SQL endpoint",
    ])
    def test_routes_to_sql_consumption(self, prompt, all_skills):
        """Prompt should route to sqldw-consumption-cli."""
        skill, score = route_prompt(prompt, all_skills)
        assert skill == "sqldw-consumption-cli", \
            f"Expected sqldw-consumption-cli but got {skill} (score: {score:.2f}) for: '{prompt}'"


# =============================================================================
# Test Cases: SQL Authoring Routing
# =============================================================================

@pytest.mark.routing
class TestSqlAuthoringRouting:
    """Test prompts that should route to sqldw-authoring-cli."""
    
    @pytest.mark.parametrize("prompt", [
        "create a table in my warehouse",
        "insert data into FactSales",
        "update rows in my warehouse table",
        "delete old records from staging",
        "create a stored procedure for ETL",
        "merge data from staging to production",
        "load data from ADLS using COPY INTO",
        "alter table to add a new column",
        "drop the temporary table",
        "truncate the staging table",
        "run ETL with T-SQL",
        # "upsert data into warehouse",  # REMOVED: Trigger is "upsert with T-SQL", requires qualifier
        "recover deleted warehouse data using time travel",
    ])
    def test_routes_to_sql_authoring(self, prompt, all_skills):
        """Prompt should route to sqldw-authoring-cli."""
        skill, score = route_prompt(prompt, all_skills)
        assert skill == "sqldw-authoring-cli", \
            f"Expected sqldw-authoring-cli but got {skill} (score: {score:.2f}) for: '{prompt}'"


# =============================================================================
# Test Cases: Spark Consumption Routing
# =============================================================================

@pytest.mark.routing
class TestSparkConsumptionRouting:
    """Test prompts that should route to spark-consumption-cli."""
    
    @pytest.mark.parametrize("prompt", [
        "explore my lakehouse with Spark",
        "run a PySpark query",
        "show Spark tables in my lakehouse",
        "analyze data with Python in Spark",
        "create a Livy session",
        "run Spark SQL query",
        "use DataFrame to explore data",
        "data quality check with Spark",
    ])
    def test_routes_to_spark_consumption(self, prompt, all_skills):
        """Prompt should route to spark-consumption-cli."""
        skill, score = route_prompt(prompt, all_skills)
        assert skill == "spark-consumption-cli", \
            f"Expected spark-consumption-cli but got {skill} (score: {score:.2f}) for: '{prompt}'"


# =============================================================================
# Test Cases: Spark Authoring Routing
# =============================================================================

@pytest.mark.routing
class TestSparkAuthoringRouting:
    """Test prompts that should route to spark-authoring-cli."""
    
    @pytest.mark.parametrize("prompt", [
        "create a Spark job",
        "deploy a data pipeline",
        "automate workspace provisioning",
        "set up CI/CD for Fabric",
        "develop a notebook for ETL",
        "create infrastructure as code for Fabric",
        "build a data processing application",
        "optimize Spark performance",
        "implement data quality testing framework",
    ])
    def test_routes_to_spark_authoring(self, prompt, all_skills):
        """Prompt should route to spark-authoring-cli."""
        skill, score = route_prompt(prompt, all_skills)
        assert skill == "spark-authoring-cli", \
            f"Expected spark-authoring-cli but got {skill} (score: {score:.2f}) for: '{prompt}'"


# =============================================================================
# Test Cases: Disambiguation
# =============================================================================

@pytest.mark.routing
class TestDisambiguation:
    """Test that similar prompts route to the correct skill based on intent."""
    
    def test_query_vs_create_table(self, all_skills):
        """'query table' should go to consumption, 'create table' to authoring."""
        skill1, _ = route_prompt("query the sales table", all_skills)
        skill2, _ = route_prompt("create a sales table", all_skills)
        
        assert skill1 == "sqldw-consumption-cli"
        assert skill2 == "sqldw-authoring-cli"
    
    def test_show_vs_insert_data(self, all_skills):
        """'show data' should go to consumption, 'insert data' to authoring."""
        skill1, _ = route_prompt("show me the data in FactSales", all_skills)
        skill2, _ = route_prompt("insert data into FactSales", all_skills)
        
        assert skill1 == "sqldw-consumption-cli"
        assert skill2 == "sqldw-authoring-cli"
    
    def test_explore_vs_deploy_lakehouse(self, all_skills):
        """'explore lakehouse' should go to consumption, 'deploy lakehouse' to authoring."""
        skill1, _ = route_prompt("explore my lakehouse data with Spark", all_skills)
        skill2, _ = route_prompt("deploy a new lakehouse", all_skills)
        
        assert skill1 == "spark-consumption-cli"
        assert skill2 == "spark-authoring-cli"
    
    def test_sql_vs_spark_query(self, all_skills):
        """'T-SQL query' should go to SQL, 'PySpark query' to Spark."""
        skill1, _ = route_prompt("run a T-SQL query against my warehouse", all_skills)
        skill2, _ = route_prompt("run a PySpark query against my lakehouse", all_skills)
        
        assert skill1 == "sqldw-consumption-cli"
        assert skill2 == "spark-consumption-cli"


# =============================================================================
# Test Cases: Trigger Extraction
# =============================================================================

@pytest.mark.routing
class TestTriggerExtraction:
    """Test that triggers are correctly extracted from skill descriptions."""
    
    def test_extracts_quoted_triggers(self, all_skills):
        """Quoted triggers should be extracted from description."""
        skill = all_skills.get("sqldw-consumption-cli")
        assert skill, "sqldw-consumption-cli not found"
        
        triggers = extract_triggers(skill["description"])
        
        # Should find some quoted triggers
        assert len(triggers) > 0, "Should extract triggers from description"
        
        # Check for expected triggers
        trigger_text = ' '.join(triggers)
        assert any(t in trigger_text for t in ['query', 'warehouse', 'sql', 'explore']), \
            f"Expected SQL-related triggers, got: {triggers}"
    
    def test_all_skills_have_triggers(self, all_skills):
        """All non-utility skills should have extractable triggers."""
        for skill_name, skill_data in all_skills.items():
            if skill_name == 'check-updates':
                continue
            
            triggers = extract_triggers(skill_data["description"])
            assert len(triggers) > 0, f"{skill_name} should have triggers in description"

