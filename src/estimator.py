"""
Complexity Estimator Engine
Core logic for estimating complexity based on JIRA content analysis
"""

from typing import Dict, List, Tuple, Optional
from dataclasses import dataclass, field
from enum import Enum

from .complexity_definitions import (
    ComplexityLevel,
    ComplexityDefinition,
    DEV_COMPLEXITY,
    TEST_COMPLEXITY,
    VENDOR_COMPLEXITY,
    get_story_points,
    TEAM_EFFORT_SPLIT,
    TShirtSize
)
from .jira_parser import ParsedJiraContent, WorkType, parse_jira_description


@dataclass
class ComplexityMatch:
    """Represents a matched complexity definition"""
    code: str
    category: str
    description: str
    complexity: ComplexityLevel
    effort_days: float
    confidence: float  # 0.0 to 1.0
    match_reason: str


@dataclass
class EstimationBreakdown:
    """Detailed breakdown of estimation by work type"""
    work_type: str
    complexity_matches: List[ComplexityMatch]
    total_effort_days: float
    story_points: int


@dataclass
class ComplexityEstimationResult:
    """Complete result of complexity estimation"""
    # Input reference
    jira_title: str
    jira_description: str

    # Overall estimates
    overall_complexity: ComplexityLevel
    total_effort_days: float
    recommended_story_points: int
    story_point_range: Tuple[int, int]  # (min, max)
    confidence_score: float  # 0.0 to 1.0

    # Detailed breakdown
    development_estimate: Optional[EstimationBreakdown] = None
    testing_estimate: Optional[EstimationBreakdown] = None
    vendor_support_estimate: Optional[EstimationBreakdown] = None

    # Analysis details
    parsed_content: Optional[ParsedJiraContent] = None
    estimation_notes: List[str] = field(default_factory=list)
    risk_factors: List[str] = field(default_factory=list)

    # T-shirt size equivalent
    tshirt_size: TShirtSize = TShirtSize.M


class ComplexityEstimator:
    """
    Main complexity estimation engine.
    Analyzes JIRA content and produces complexity-based estimates.
    """

    def __init__(self):
        self.dev_definitions = DEV_COMPLEXITY
        self.test_definitions = TEST_COMPLEXITY
        self.vendor_definitions = VENDOR_COMPLEXITY

    def estimate(self, jira_description: str, title: str = "") -> ComplexityEstimationResult:
        """
        Estimate complexity for a JIRA ticket.

        Args:
            jira_description: The JIRA ticket description
            title: The JIRA ticket title

        Returns:
            ComplexityEstimationResult with full estimation details
        """
        # Parse the JIRA content
        parsed = parse_jira_description(jira_description, title)

        # Initialize result
        result = ComplexityEstimationResult(
            jira_title=title,
            jira_description=jira_description,
            overall_complexity=ComplexityLevel.LOW,
            total_effort_days=0.0,
            recommended_story_points=1,
            story_point_range=(1, 2),
            confidence_score=0.0,
            parsed_content=parsed
        )

        # Estimate for each work type
        breakdowns = []

        if WorkType.DEVELOPMENT in parsed.work_types:
            dev_estimate = self._estimate_development(parsed)
            result.development_estimate = dev_estimate
            breakdowns.append(dev_estimate)

        if WorkType.TESTING in parsed.work_types:
            test_estimate = self._estimate_testing(parsed)
            result.testing_estimate = test_estimate
            breakdowns.append(test_estimate)

        if WorkType.VENDOR_SUPPORT in parsed.work_types:
            vendor_estimate = self._estimate_vendor_support(parsed)
            result.vendor_support_estimate = vendor_estimate
            breakdowns.append(vendor_estimate)

        # If no specific work type identified, default to development
        if not breakdowns:
            dev_estimate = self._estimate_development(parsed)
            result.development_estimate = dev_estimate
            breakdowns.append(dev_estimate)

        # Calculate totals
        result = self._calculate_totals(result, breakdowns)

        # Add notes and risk factors
        result = self._add_analysis_notes(result, parsed)

        return result

    def _estimate_development(self, parsed: ParsedJiraContent) -> EstimationBreakdown:
        """Estimate development complexity"""
        matches = []

        combined_text = f"{parsed.title} {parsed.description}".lower()

        # Check for API work
        if parsed.has_api_changes:
            api_match = self._find_best_dev_match(
                combined_text,
                ["AP1", "AP2", "AP3"],
                parsed
            )
            if api_match:
                matches.append(api_match)

        # Check for UI work
        if parsed.has_ui_changes:
            ui_match = self._find_best_dev_match(
                combined_text,
                ["SC1", "SC2", "SC3", "SC4"],
                parsed
            )
            if ui_match:
                matches.append(ui_match)

        # Check for integration work
        if parsed.has_external_integration or parsed.integration_count > 0:
            int_match = self._find_best_dev_match(
                combined_text,
                ["IN1", "IN2", "IN3"],
                parsed
            )
            if int_match:
                matches.append(int_match)

        # Check for configuration work
        if parsed.has_config_changes:
            cfg_match = self._find_best_dev_match(
                combined_text,
                ["CF1", "CF2"],
                parsed
            )
            if cfg_match:
                matches.append(cfg_match)

        # Check for application logic (if no specific match found)
        if not matches:
            logic_match = self._find_best_dev_match(
                combined_text,
                ["AL1", "AL2", "AL3", "AL4", "AL5"],
                parsed
            )
            if logic_match:
                matches.append(logic_match)

        # Calculate total effort
        total_effort = sum(m.effort_days for m in matches)

        # Apply multipliers based on complexity indicators
        total_effort = self._apply_dev_multipliers(total_effort, parsed)

        return EstimationBreakdown(
            work_type="Development",
            complexity_matches=matches,
            total_effort_days=total_effort,
            story_points=get_story_points(total_effort)
        )

    def _estimate_testing(self, parsed: ParsedJiraContent) -> EstimationBreakdown:
        """Estimate testing complexity"""
        matches = []

        combined_text = f"{parsed.title} {parsed.description}".lower()

        # Check for API testing
        if parsed.has_api_changes or "api" in combined_text:
            api_match = self._find_best_test_match(
                combined_text,
                ["AP1", "AP2", "AP3", "AP4"],
                parsed
            )
            if api_match:
                matches.append(api_match)

        # Check for UI testing
        if parsed.has_ui_changes:
            ui_match = self._find_best_test_match(
                combined_text,
                ["UI1", "UI2", "UI3", "UI4"],
                parsed
            )
            if ui_match:
                matches.append(ui_match)

        # Check for database testing
        if parsed.has_database_changes:
            db_match = self._find_best_test_match(
                combined_text,
                ["DB1", "DB2", "DB3", "DB4"],
                parsed
            )
            if db_match:
                matches.append(db_match)

        # Check for hybrid/e2e testing
        if parsed.has_ui_changes and parsed.has_api_changes:
            hybrid_match = self._find_best_test_match(
                combined_text,
                ["HD1", "HD2", "HD3", "HD4"],
                parsed
            )
            if hybrid_match:
                matches.append(hybrid_match)

        # Check for infrastructure testing
        if parsed.has_infrastructure_changes:
            infra_match = self._find_best_test_match(
                combined_text,
                ["IL1", "IL2", "IL3", "IL4"],
                parsed
            )
            if infra_match:
                matches.append(infra_match)

        # Check for performance testing
        if parsed.requires_performance_testing:
            perf_match = self._find_best_test_match(
                combined_text,
                ["ST1", "ST2", "ST3"],
                parsed
            )
            if perf_match:
                matches.append(perf_match)

        # Default to API testing if nothing else matches
        if not matches:
            matches.append(ComplexityMatch(
                code="AP2",
                category="API Testing",
                description="API - Simple",
                complexity=ComplexityLevel.LOW,
                effort_days=2.0,
                confidence=0.5,
                match_reason="Default API testing estimate"
            ))

        total_effort = sum(m.effort_days for m in matches)

        return EstimationBreakdown(
            work_type="Testing",
            complexity_matches=matches,
            total_effort_days=total_effort,
            story_points=get_story_points(total_effort)
        )

    def _estimate_vendor_support(self, parsed: ParsedJiraContent) -> EstimationBreakdown:
        """Estimate vendor support complexity"""
        matches = []

        combined_text = f"{parsed.title} {parsed.description}".lower()

        # Check various vendor support types
        if "coordination" in combined_text or "meeting" in combined_text:
            matches.append(ComplexityMatch(
                code="COOR2",
                category="Vendor Coordination",
                description="Coordinate with vendor",
                complexity=ComplexityLevel.MEDIUM,
                effort_days=3.0,
                confidence=0.7,
                match_reason="Vendor coordination identified"
            ))

        if "infrastructure" in combined_text or "environment" in combined_text:
            matches.append(ComplexityMatch(
                code="INF2",
                category="Infrastructure Setup",
                description="Infrastructure support - Hybrid",
                complexity=ComplexityLevel.MEDIUM,
                effort_days=5.0,
                confidence=0.6,
                match_reason="Infrastructure setup identified"
            ))

        if "uat" in combined_text or "user acceptance" in combined_text:
            matches.append(ComplexityMatch(
                code="UAT1",
                category="UAT Support",
                description="Support during internal UAT",
                complexity=ComplexityLevel.LOW,
                effort_days=2.0,
                confidence=0.7,
                match_reason="UAT support identified"
            ))

        if "sit" in combined_text or "system integration" in combined_text:
            matches.append(ComplexityMatch(
                code="SIT1",
                category="SIT Support",
                description="Support during internal SIT",
                complexity=ComplexityLevel.MEDIUM,
                effort_days=5.0,
                confidence=0.7,
                match_reason="SIT support identified"
            ))

        if not matches:
            matches.append(ComplexityMatch(
                code="COOR1",
                category="Vendor Coordination",
                description="Coordinate with vendor - Light",
                complexity=ComplexityLevel.LOW,
                effort_days=2.0,
                confidence=0.5,
                match_reason="Default vendor support estimate"
            ))

        total_effort = sum(m.effort_days for m in matches)

        return EstimationBreakdown(
            work_type="Vendor Support",
            complexity_matches=matches,
            total_effort_days=total_effort,
            story_points=get_story_points(total_effort)
        )

    def _find_best_dev_match(
        self,
        text: str,
        code_candidates: List[str],
        parsed: ParsedJiraContent
    ) -> Optional[ComplexityMatch]:
        """Find the best matching development complexity definition"""
        best_match = None
        best_score = 0

        for code in code_candidates:
            if code not in self.dev_definitions:
                continue

            definition = self.dev_definitions[code]
            score = self._calculate_match_score(text, definition, parsed)

            if score > best_score:
                best_score = score
                best_match = ComplexityMatch(
                    code=code,
                    category=definition.category,
                    description=definition.description,
                    complexity=definition.complexity,
                    effort_days=definition.effort_days,
                    confidence=min(score, 1.0),
                    match_reason=f"Keywords matched: {', '.join(k for k in definition.keywords if k in text)}"
                )

        return best_match

    def _find_best_test_match(
        self,
        text: str,
        code_candidates: List[str],
        parsed: ParsedJiraContent
    ) -> Optional[ComplexityMatch]:
        """Find the best matching testing complexity definition"""
        best_match = None
        best_score = 0

        for code in code_candidates:
            if code not in self.test_definitions:
                continue

            definition = self.test_definitions[code]
            score = self._calculate_match_score(text, definition, parsed)

            if score > best_score:
                best_score = score
                best_match = ComplexityMatch(
                    code=code,
                    category=definition.category,
                    description=definition.description,
                    complexity=definition.complexity,
                    effort_days=definition.effort_days,
                    confidence=min(score, 1.0),
                    match_reason=f"Keywords matched: {', '.join(k for k in definition.keywords if k in text)}"
                )

        return best_match

    def _calculate_match_score(
        self,
        text: str,
        definition: ComplexityDefinition,
        parsed: ParsedJiraContent
    ) -> float:
        """Calculate how well a definition matches the text"""
        score = 0.0

        # Keyword matching
        keyword_matches = sum(1 for k in definition.keywords if k in text)
        if definition.keywords:
            score = keyword_matches / len(definition.keywords)

        # Boost score based on parsed indicators
        if definition.category == "API" and parsed.has_api_changes:
            score += 0.2
        if definition.category == "UI Screen" and parsed.has_ui_changes:
            score += 0.2
        if definition.category == "Integration" and parsed.has_external_integration:
            score += 0.2
        if "Database" in definition.category and parsed.has_database_changes:
            score += 0.2

        # Adjust based on complexity indicators
        if parsed.multi_system_impact and definition.complexity == ComplexityLevel.HIGH:
            score += 0.1

        return score

    def _apply_dev_multipliers(self, effort: float, parsed: ParsedJiraContent) -> float:
        """Apply multipliers based on complexity indicators"""
        multiplier = 1.0

        # Multiple integrations
        if parsed.integration_count > 1:
            multiplier += 0.2 * (parsed.integration_count - 1)

        # Multiple endpoints
        if parsed.endpoint_count > 3:
            multiplier += 0.1 * (parsed.endpoint_count - 3)

        # Multiple screens
        if parsed.screen_count > 2:
            multiplier += 0.15 * (parsed.screen_count - 2)

        # Migration work
        if parsed.requires_migration:
            multiplier += 0.3

        # Infrastructure changes
        if parsed.has_infrastructure_changes:
            multiplier += 0.2

        return effort * multiplier

    def _calculate_totals(
        self,
        result: ComplexityEstimationResult,
        breakdowns: List[EstimationBreakdown]
    ) -> ComplexityEstimationResult:
        """Calculate total estimates from breakdowns"""

        # Sum total effort
        result.total_effort_days = sum(b.total_effort_days for b in breakdowns)

        # Calculate recommended story points
        result.recommended_story_points = get_story_points(result.total_effort_days)

        # Calculate story point range (±20%)
        min_effort = result.total_effort_days * 0.8
        max_effort = result.total_effort_days * 1.3
        result.story_point_range = (
            get_story_points(min_effort),
            get_story_points(max_effort)
        )

        # Determine overall complexity
        if result.total_effort_days < 3:
            result.overall_complexity = ComplexityLevel.LOW
        elif result.total_effort_days < 6:
            result.overall_complexity = ComplexityLevel.MEDIUM
        else:
            result.overall_complexity = ComplexityLevel.HIGH

        # Calculate confidence score
        all_matches = []
        for b in breakdowns:
            all_matches.extend(b.complexity_matches)

        if all_matches:
            result.confidence_score = sum(m.confidence for m in all_matches) / len(all_matches)
        else:
            result.confidence_score = 0.3  # Low confidence if no matches

        # Determine T-shirt size
        if result.total_effort_days <= 1:
            result.tshirt_size = TShirtSize.XS
        elif result.total_effort_days <= 3:
            result.tshirt_size = TShirtSize.S
        elif result.total_effort_days <= 5:
            result.tshirt_size = TShirtSize.M
        elif result.total_effort_days <= 10:
            result.tshirt_size = TShirtSize.L
        else:
            result.tshirt_size = TShirtSize.XL

        return result

    def _add_analysis_notes(
        self,
        result: ComplexityEstimationResult,
        parsed: ParsedJiraContent
    ) -> ComplexityEstimationResult:
        """Add analysis notes and risk factors"""

        # Notes about what was detected
        if parsed.has_api_changes:
            result.estimation_notes.append(f"API changes detected ({parsed.endpoint_count} endpoint(s))")
        if parsed.has_ui_changes:
            result.estimation_notes.append(f"UI changes detected ({parsed.screen_count} screen(s))")
        if parsed.has_database_changes:
            result.estimation_notes.append("Database changes detected")
        if parsed.has_external_integration:
            result.estimation_notes.append(f"External integration(s) detected ({parsed.integration_count})")
        if parsed.technologies:
            result.estimation_notes.append(f"Technologies: {', '.join(parsed.technologies)}")

        # Risk factors
        if parsed.multi_system_impact:
            result.risk_factors.append("Multi-system impact - coordination overhead expected")
        if parsed.requires_migration:
            result.risk_factors.append("Migration work - may require rollback planning")
        if parsed.has_infrastructure_changes:
            result.risk_factors.append("Infrastructure changes - deployment complexity")
        if result.confidence_score < 0.5:
            result.risk_factors.append("Low confidence estimate - recommend manual review")
        if result.total_effort_days > 13:
            result.risk_factors.append("Large effort - consider breaking down into smaller items")

        return result


def estimate_complexity(jira_description: str, title: str = "") -> ComplexityEstimationResult:
    """
    Convenience function to estimate complexity for a JIRA ticket.

    Args:
        jira_description: The JIRA ticket description
        title: The JIRA ticket title

    Returns:
        ComplexityEstimationResult with full estimation details
    """
    estimator = ComplexityEstimator()
    return estimator.estimate(jira_description, title)

