"""
JIRA Description Parser
Extracts parameters from JIRA ticket descriptions to identify complexity indicators
"""

import re
from typing import Dict, List, Tuple, Optional, Set
from dataclasses import dataclass, field
from enum import Enum


class WorkType(Enum):
    """Type of work being performed"""
    DEVELOPMENT = "development"
    TESTING = "testing"
    VENDOR_SUPPORT = "vendor_support"
    MIXED = "mixed"


@dataclass
class ParsedJiraContent:
    """Structured representation of parsed JIRA content"""
    title: str = ""
    description: str = ""
    acceptance_criteria: List[str] = field(default_factory=list)
    technical_details: str = ""

    # Extracted indicators
    work_types: Set[WorkType] = field(default_factory=set)
    technologies: Set[str] = field(default_factory=set)
    integrations: List[str] = field(default_factory=list)
    ui_components: List[str] = field(default_factory=list)
    api_endpoints: List[str] = field(default_factory=list)
    database_changes: List[str] = field(default_factory=list)
    test_requirements: List[str] = field(default_factory=list)

    # Complexity indicators
    has_external_integration: bool = False
    has_ui_changes: bool = False
    has_api_changes: bool = False
    has_database_changes: bool = False
    has_config_changes: bool = False
    has_infrastructure_changes: bool = False
    requires_migration: bool = False
    requires_performance_testing: bool = False
    multi_system_impact: bool = False

    # Counts for complexity calculation
    endpoint_count: int = 0
    screen_count: int = 0
    integration_count: int = 0

    # Raw keywords found
    keywords_found: List[str] = field(default_factory=list)


class JiraParser:
    """Parses JIRA ticket content and extracts complexity indicators"""

    # Keywords indicating different work types
    DEV_KEYWORDS = [
        "implement", "develop", "create", "build", "code", "refactor",
        "add feature", "new feature", "enhancement", "api", "endpoint",
        "service", "microservice", "function", "method", "class"
    ]

    TEST_KEYWORDS = [
        "test", "testing", "qa", "quality", "automation", "automate",
        "verify", "validate", "regression", "e2e", "end-to-end",
        "component test", "unit test", "integration test", "performance test"
    ]

    VENDOR_KEYWORDS = [
        "vendor", "external", "third-party", "partner", "supplier",
        "coordination", "workshop", "training", "support vendor"
    ]

    # Technology indicators
    TECHNOLOGY_PATTERNS = {
        "java": r"\b(java|spring|springboot|maven|gradle)\b",
        "javascript": r"\b(javascript|js|react|angular|vue|node|nodejs)\b",
        "python": r"\b(python|django|flask|fastapi)\b",
        "database": r"\b(sql|mysql|postgres|oracle|mongodb|redis|database|db)\b",
        "cloud": r"\b(aws|azure|gcp|kubernetes|k8s|docker|cloud)\b",
        "messaging": r"\b(kafka|rabbitmq|mq|queue|event|pubsub)\b",
    }

    # UI indicators
    UI_PATTERNS = [
        r"\b(screen|page|form|button|modal|dialog|component|widget)\b",
        r"\b(ui|ux|frontend|front-end|react|angular|vue)\b",
        r"\b(display|show|render|view|layout)\b",
    ]

    # API indicators
    API_PATTERNS = [
        r"\b(api|endpoint|rest|graphql|soap|webservice)\b",
        r"\b(get|post|put|delete|patch)\s+/",
        r"/api/v\d+/",
        r"\b(request|response|payload|json|xml)\b",
    ]

    # Integration indicators
    INTEGRATION_PATTERNS = [
        r"\b(integrate|integration|connect|interface|sync)\b",
        r"\b(external|third-party|vendor|partner)\b",
        r"\b(downstream|upstream|consumer|producer)\b",
    ]

    # Database indicators
    DB_PATTERNS = [
        r"\b(table|column|schema|migration|query)\b",
        r"\b(insert|update|delete|select|join)\b",
        r"\b(database|db|sql|nosql|plsql)\b",
    ]

    # Config/Infrastructure indicators
    CONFIG_PATTERNS = [
        r"\b(config|configuration|property|yml|yaml|properties)\b",
        r"\b(environment|env|variable|setting)\b",
        r"\b(feature flag|toggle|switch)\b",
    ]

    INFRA_PATTERNS = [
        r"\b(infrastructure|infra|deployment|deploy|pipeline)\b",
        r"\b(kubernetes|k8s|docker|container|pod)\b",
        r"\b(ci/cd|jenkins|gitlab|github actions)\b",
    ]

    def __init__(self):
        self.parsed_content = ParsedJiraContent()

    def parse(self, jira_content: str, title: str = "") -> ParsedJiraContent:
        """
        Parse JIRA content and extract complexity indicators

        Args:
            jira_content: The full JIRA description/content
            title: The JIRA ticket title

        Returns:
            ParsedJiraContent with extracted information
        """
        self.parsed_content = ParsedJiraContent()
        self.parsed_content.title = title
        self.parsed_content.description = jira_content

        # Normalize content for analysis
        content_lower = jira_content.lower()
        combined_text = f"{title.lower()} {content_lower}"

        # Extract work types
        self._identify_work_types(combined_text)

        # Extract technologies
        self._identify_technologies(combined_text)

        # Check for various change types
        self._check_ui_changes(combined_text)
        self._check_api_changes(combined_text)
        self._check_database_changes(combined_text)
        self._check_config_changes(combined_text)
        self._check_infrastructure_changes(combined_text)
        self._check_integrations(combined_text)

        # Extract counts
        self._count_endpoints(jira_content)
        self._count_screens(combined_text)
        self._count_integrations(combined_text)

        # Check for special requirements
        self._check_special_requirements(combined_text)

        # Extract acceptance criteria
        self._extract_acceptance_criteria(jira_content)

        return self.parsed_content

    def _identify_work_types(self, content: str):
        """Identify the types of work involved"""
        for keyword in self.DEV_KEYWORDS:
            if keyword in content:
                self.parsed_content.work_types.add(WorkType.DEVELOPMENT)
                self.parsed_content.keywords_found.append(f"dev:{keyword}")
                break

        for keyword in self.TEST_KEYWORDS:
            if keyword in content:
                self.parsed_content.work_types.add(WorkType.TESTING)
                self.parsed_content.keywords_found.append(f"test:{keyword}")
                break

        for keyword in self.VENDOR_KEYWORDS:
            if keyword in content:
                self.parsed_content.work_types.add(WorkType.VENDOR_SUPPORT)
                self.parsed_content.keywords_found.append(f"vendor:{keyword}")
                break

        # If no work type identified, assume development
        if not self.parsed_content.work_types:
            self.parsed_content.work_types.add(WorkType.DEVELOPMENT)

    def _identify_technologies(self, content: str):
        """Identify technologies mentioned"""
        for tech, pattern in self.TECHNOLOGY_PATTERNS.items():
            if re.search(pattern, content, re.IGNORECASE):
                self.parsed_content.technologies.add(tech)

    def _check_ui_changes(self, content: str):
        """Check for UI-related changes"""
        for pattern in self.UI_PATTERNS:
            if re.search(pattern, content, re.IGNORECASE):
                self.parsed_content.has_ui_changes = True
                match = re.search(pattern, content, re.IGNORECASE)
                if match:
                    self.parsed_content.ui_components.append(match.group())

    def _check_api_changes(self, content: str):
        """Check for API-related changes"""
        for pattern in self.API_PATTERNS:
            if re.search(pattern, content, re.IGNORECASE):
                self.parsed_content.has_api_changes = True
                break

    def _check_database_changes(self, content: str):
        """Check for database-related changes"""
        for pattern in self.DB_PATTERNS:
            if re.search(pattern, content, re.IGNORECASE):
                self.parsed_content.has_database_changes = True
                break

    def _check_config_changes(self, content: str):
        """Check for configuration changes"""
        for pattern in self.CONFIG_PATTERNS:
            if re.search(pattern, content, re.IGNORECASE):
                self.parsed_content.has_config_changes = True
                break

    def _check_infrastructure_changes(self, content: str):
        """Check for infrastructure changes"""
        for pattern in self.INFRA_PATTERNS:
            if re.search(pattern, content, re.IGNORECASE):
                self.parsed_content.has_infrastructure_changes = True
                break

    def _check_integrations(self, content: str):
        """Check for integration requirements"""
        for pattern in self.INTEGRATION_PATTERNS:
            if re.search(pattern, content, re.IGNORECASE):
                self.parsed_content.has_external_integration = True
                break

    def _count_endpoints(self, content: str):
        """Count API endpoints mentioned"""
        # Look for explicit endpoint patterns
        endpoint_patterns = [
            r"(GET|POST|PUT|DELETE|PATCH)\s+[/\w]+",
            r"/api/[^\s]+",
            r"endpoint[s]?\s*[:=]\s*(\d+)",
        ]

        count = 0
        for pattern in endpoint_patterns:
            matches = re.findall(pattern, content, re.IGNORECASE)
            count += len(matches)

        # Also check for numbered lists of endpoints
        numbered_match = re.search(r"(\d+)\s*endpoint", content, re.IGNORECASE)
        if numbered_match:
            count = max(count, int(numbered_match.group(1)))

        self.parsed_content.endpoint_count = max(1, count) if self.parsed_content.has_api_changes else 0

    def _count_screens(self, content: str):
        """Count UI screens mentioned"""
        screen_patterns = [
            r"(\d+)\s*(screen|page|form|view)",
            r"(screen|page|form|view)[s]?\s*[:=]\s*(\d+)",
        ]

        count = 0
        for pattern in screen_patterns:
            matches = re.findall(pattern, content, re.IGNORECASE)
            for match in matches:
                try:
                    num = int(match[0]) if isinstance(match, tuple) else int(match)
                    count = max(count, num)
                except (ValueError, IndexError):
                    pass

        self.parsed_content.screen_count = max(1, count) if self.parsed_content.has_ui_changes else 0

    def _count_integrations(self, content: str):
        """Count external integrations"""
        integration_keywords = [
            "integrate with", "integration with", "connect to", "interface with",
            "call to", "calls to", "external service", "third-party"
        ]

        count = 0
        for keyword in integration_keywords:
            count += content.count(keyword)

        self.parsed_content.integration_count = count
        self.parsed_content.multi_system_impact = count > 1

    def _check_special_requirements(self, content: str):
        """Check for special requirements"""
        # Migration
        if re.search(r"\b(migration|migrate|data transfer)\b", content, re.IGNORECASE):
            self.parsed_content.requires_migration = True

        # Performance testing
        if re.search(r"\b(performance|load test|stress test|benchmark)\b", content, re.IGNORECASE):
            self.parsed_content.requires_performance_testing = True

    def _extract_acceptance_criteria(self, content: str):
        """Extract acceptance criteria from JIRA content"""
        # Common AC patterns
        ac_patterns = [
            r"acceptance criteria[:\s]*\n(.*?)(?=\n\n|\Z)",
            r"ac[:\s]*\n(.*?)(?=\n\n|\Z)",
            r"given.*when.*then",
        ]

        for pattern in ac_patterns:
            matches = re.findall(pattern, content, re.IGNORECASE | re.DOTALL)
            for match in matches:
                if isinstance(match, str) and match.strip():
                    self.parsed_content.acceptance_criteria.append(match.strip())


def parse_jira_description(description: str, title: str = "") -> ParsedJiraContent:
    """
    Convenience function to parse JIRA content

    Args:
        description: JIRA ticket description
        title: JIRA ticket title

    Returns:
        ParsedJiraContent object
    """
    parser = JiraParser()
    return parser.parse(description, title)

