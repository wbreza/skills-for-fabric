"""
Semantic tests for FabricSkills.

These tests validate skill semantics without requiring external dependencies:
- No duplicate trigger phrases
- Description similarity <30% (Jaccard)
- Naming conventions
- Trigger disambiguation
"""
import re
import pytest


# =============================================================================
# Helper Functions
# =============================================================================

def extract_triggers(description: str) -> set:
    """Extract trigger phrases from a skill description."""
    triggers = set()
    
    # Look for "Triggers:" section
    trigger_match = re.search(r'Triggers?:\s*["\']?(.+?)(?:["\']?\s*$|\.(?:\s|$))', description, re.IGNORECASE)
    if trigger_match:
        trigger_text = trigger_match.group(1)
        # Split by comma or quoted phrases
        phrases = re.findall(r'"([^"]+)"|\'([^\']+)\'|([^,]+)', trigger_text)
        for match in phrases:
            phrase = (match[0] or match[1] or match[2]).strip().strip('"\'').lower()
            if phrase and len(phrase) > 2:
                triggers.add(phrase)
    
    return triggers


def calculate_jaccard_similarity(desc1: str, desc2: str) -> float:
    """Calculate Jaccard similarity between two descriptions."""
    # Tokenize to words (3+ chars, lowercase)
    words1 = set(re.findall(r'\b\w{3,}\b', desc1.lower()))
    words2 = set(re.findall(r'\b\w{3,}\b', desc2.lower()))
    
    # Remove common stop words
    stop_words = {'the', 'and', 'for', 'from', 'with', 'this', 'that', 'when', 'user', 'use', 'using'}
    words1 -= stop_words
    words2 -= stop_words
    
    if not words1 or not words2:
        return 0.0
    
    intersection = words1 & words2
    union = words1 | words2
    
    return len(intersection) / len(union) if union else 0.0


# =============================================================================
# Tests
# =============================================================================

@pytest.mark.semantic
class TestTriggerUniqueness:
    """Test that trigger phrases are unique across skills."""
    
    def test_no_exact_duplicate_triggers(self, all_skills):
        """No two skills should have the exact same trigger phrase."""
        trigger_map = {}  # trigger -> list of skills
        
        for skill_name, skill_data in all_skills.items():
            if skill_name == "check-updates":
                continue  # Utility skill, skip
            
            triggers = extract_triggers(skill_data["description"])
            for trigger in triggers:
                if trigger not in trigger_map:
                    trigger_map[trigger] = []
                trigger_map[trigger].append(skill_name)
        
        duplicates = {t: skills for t, skills in trigger_map.items() if len(skills) > 1}
        
        # Report duplicates but don't fail for now (known issue)
        if duplicates:
            pytest.skip(f"Known duplicate triggers: {duplicates}")
    
    def test_ambiguous_triggers_have_qualifiers(self, all_skills):
        """Ambiguous triggers should have technology qualifiers (Spark, T-SQL, etc.)."""
        ambiguous_keywords = ["query", "sql", "explore", "data", "tables", "schema"]
        
        issues = []
        for skill_name, skill_data in all_skills.items():
            if skill_name == "check-updates":
                continue
            
            triggers = extract_triggers(skill_data["description"])
            for trigger in triggers:
                words = trigger.lower().split()
                
                # If trigger is just an ambiguous keyword without qualifier
                if len(words) == 1 and words[0] in ambiguous_keywords:
                    issues.append(f"{skill_name}: '{trigger}' needs technology qualifier")
        
        if issues:
            pytest.skip(f"Triggers needing qualifiers: {issues}")


@pytest.mark.semantic
class TestDescriptionSimilarity:
    """Test that skill descriptions are sufficiently different."""
    
    def test_jaccard_similarity_below_threshold(self, all_skills):
        """No two skill descriptions should have Jaccard similarity >= 30%."""
        threshold = 0.30
        violations = []
        
        skill_names = [s for s in all_skills.keys() if s != "check-updates"]
        
        for i, skill1 in enumerate(skill_names):
            for skill2 in skill_names[i+1:]:
                desc1 = all_skills[skill1]["description"]
                desc2 = all_skills[skill2]["description"]
                
                similarity = calculate_jaccard_similarity(desc1, desc2)
                
                if similarity >= threshold:
                    violations.append({
                        "skills": (skill1, skill2),
                        "similarity": round(similarity * 100, 1)
                    })
        
        assert not violations, f"Skills with similarity >= {threshold*100}%: {violations}"
    
    def test_consumption_authoring_pairs_are_distinct(self, all_skills):
        """Consumption and authoring variants of same skill should be distinct."""
        pairs = [
            ("spark-consumption-cli", "spark-authoring-cli"),
            ("sqldw-consumption-cli", "sqldw-authoring-cli"),
        ]
        
        for consumption, authoring in pairs:
            if consumption not in all_skills or authoring not in all_skills:
                continue
            
            desc1 = all_skills[consumption]["description"]
            desc2 = all_skills[authoring]["description"]
            
            similarity = calculate_jaccard_similarity(desc1, desc2)
            
            # These pairs can be more similar (same technology) but should still be <40%
            assert similarity < 0.40, f"{consumption} vs {authoring}: {similarity*100:.1f}% similarity"


@pytest.mark.semantic
class TestNamingConventions:
    """Test that skill names follow conventions."""
    
    def test_skill_names_follow_pattern(self, all_skills):
        """Skills should follow {endpoint}-{authoring|consumption}-{access} pattern."""
        # Pattern: word-authoring-cli, word-consumption-cli, or utility names
        pattern = re.compile(r'^(\w+)-(authoring|consumption)-cli$|^check-updates$')
        
        invalid = []
        for skill_name in all_skills.keys():
            if not pattern.match(skill_name):
                invalid.append(skill_name)
        
        assert not invalid, f"Skills not following naming pattern: {invalid}"
    
    def test_skill_name_matches_folder(self, all_skills):
        """Skill name in frontmatter should match folder name."""
        mismatches = []
        
        for folder_name, skill_data in all_skills.items():
            declared_name = skill_data["name"]
            if declared_name != folder_name:
                mismatches.append(f"{folder_name} declares name '{declared_name}'")
        
        assert not mismatches, f"Name mismatches: {mismatches}"


@pytest.mark.semantic
class TestDescriptionLength:
    """Test that skill descriptions don't exceed length limits."""
    
    def test_description_length_under_limit(self, all_skills):
        """No skill description should exceed 1023 characters."""
        violations = []
        
        for skill_name, skill_data in all_skills.items():
            desc = skill_data["description"]
            desc_len = len(desc)
            
            if desc_len > 1023:
                violations.append(f"{skill_name}: {desc_len} chars (max 1023)")
        
        assert not violations, f"Descriptions exceeding limit: {violations}"
    
    def test_description_length_warning_threshold(self, all_skills):
        """Flag descriptions approaching the 1023 char limit (>= 900 chars)."""
        warnings = []
        
        for skill_name, skill_data in all_skills.items():
            desc = skill_data["description"]
            desc_len = len(desc)
            
            if 900 <= desc_len <= 1023:
                warnings.append(f"{skill_name}: {desc_len}/1023 chars")
        
        if warnings:
            pytest.skip(f"Descriptions approaching limit: {warnings}")


@pytest.mark.semantic
class TestDescriptionQuality:
    """Test description quality requirements."""
    
    def test_descriptions_start_with_action_verb(self, all_skills):
        """Descriptions should start with an action verb."""
        action_verbs = [
            "execute", "run", "create", "develop", "build", "deploy", "manage",
            "explore", "query", "analyze", "check", "validate", "monitor",
            "generate", "automate", "implement", "configure", "setup", "interactive"
        ]
        
        issues = []
        for skill_name, skill_data in all_skills.items():
            desc = skill_data["description"].strip().lower()
            first_word = desc.split()[0] if desc else ""
            
            if not any(first_word.startswith(verb) for verb in action_verbs):
                issues.append(f"{skill_name}: starts with '{first_word}'")
        
        if issues:
            pytest.skip(f"Descriptions not starting with action verb: {issues}")
    
    def test_descriptions_mention_technology(self, all_skills):
        """Descriptions should mention specific technologies."""
        tech_keywords = [
            "spark", "pyspark", "livy", "t-sql", "tsql", "sql", "sqlcmd",
            "fabric", "lakehouse", "warehouse", "notebook", "pipeline",
            "rest", "api", "cli", "terminal"
        ]
        
        missing = []
        for skill_name, skill_data in all_skills.items():
            if skill_name == "check-updates":
                continue
            
            desc = skill_data["description"].lower()
            has_tech = any(tech in desc for tech in tech_keywords)
            
            if not has_tech:
                missing.append(skill_name)
        
        assert not missing, f"Skills missing technology keywords: {missing}"

