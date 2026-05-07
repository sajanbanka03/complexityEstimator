"""
Report Generator
Generates formatted reports from complexity estimation results
"""

from typing import Optional
from datetime import datetime

from .estimator import ComplexityEstimationResult, EstimationBreakdown
from .complexity_definitions import ComplexityLevel, TShirtSize


class ReportGenerator:
    """Generates various report formats from estimation results"""

    def generate_console_report(self, result: ComplexityEstimationResult) -> str:
        """Generate a detailed console report"""
        lines = []
        lines.append("=" * 70)
        lines.append("BUSLA COMPLEXITY ESTIMATION REPORT")
        lines.append("=" * 70)
        lines.append(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        lines.append("")

        # JIRA Info
        if result.jira_title:
            lines.append(f"JIRA Title: {result.jira_title}")
        lines.append("")

        # Summary Section
        lines.append("-" * 70)
        lines.append("ESTIMATION SUMMARY")
        lines.append("-" * 70)
        lines.append(f"Overall Complexity:      {result.overall_complexity.value} ({self._complexity_label(result.overall_complexity)})")
        lines.append(f"T-Shirt Size:            {result.tshirt_size.name}")
        lines.append(f"Total Effort:            {result.total_effort_days:.1f} person-days")
        lines.append(f"Recommended Story Points: {result.recommended_story_points}")
        lines.append(f"Story Point Range:       {result.story_point_range[0]} - {result.story_point_range[1]}")
        lines.append(f"Confidence Score:        {result.confidence_score:.0%}")
        lines.append("")

        # Breakdown by work type
        lines.append("-" * 70)
        lines.append("EFFORT BREAKDOWN BY WORK TYPE")
        lines.append("-" * 70)

        if result.development_estimate:
            lines.extend(self._format_breakdown("Development (SWE)", result.development_estimate))

        if result.testing_estimate:
            lines.extend(self._format_breakdown("Testing (QA)", result.testing_estimate))

        if result.vendor_support_estimate:
            lines.extend(self._format_breakdown("Vendor Support", result.vendor_support_estimate))

        # Analysis Notes
        if result.estimation_notes:
            lines.append("-" * 70)
            lines.append("ANALYSIS NOTES")
            lines.append("-" * 70)
            for note in result.estimation_notes:
                lines.append(f"  • {note}")
            lines.append("")

        # Risk Factors
        if result.risk_factors:
            lines.append("-" * 70)
            lines.append("RISK FACTORS")
            lines.append("-" * 70)
            for risk in result.risk_factors:
                lines.append(f"  ⚠ {risk}")
            lines.append("")

        # Detected Work Types
        if result.parsed_content and result.parsed_content.work_types:
            lines.append("-" * 70)
            lines.append("DETECTED PARAMETERS")
            lines.append("-" * 70)
            work_types = [wt.value for wt in result.parsed_content.work_types]
            lines.append(f"  Work Types:     {', '.join(work_types)}")
            lines.append(f"  API Changes:    {'Yes' if result.parsed_content.has_api_changes else 'No'}")
            lines.append(f"  UI Changes:     {'Yes' if result.parsed_content.has_ui_changes else 'No'}")
            lines.append(f"  DB Changes:     {'Yes' if result.parsed_content.has_database_changes else 'No'}")
            lines.append(f"  Integrations:   {result.parsed_content.integration_count}")
            lines.append(f"  Endpoints:      {result.parsed_content.endpoint_count}")
            lines.append(f"  Screens:        {result.parsed_content.screen_count}")
            lines.append("")

        lines.append("=" * 70)

        return "\n".join(lines)

    def generate_markdown_report(self, result: ComplexityEstimationResult) -> str:
        """Generate a markdown report suitable for JIRA or Confluence"""
        lines = []

        lines.append("# BUSLA Complexity Estimation Report")
        lines.append("")
        lines.append(f"*Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}*")
        lines.append("")

        if result.jira_title:
            lines.append(f"**JIRA:** {result.jira_title}")
            lines.append("")

        # Summary Table
        lines.append("## Summary")
        lines.append("")
        lines.append("| Metric | Value |")
        lines.append("|--------|-------|")
        lines.append(f"| Overall Complexity | **{result.overall_complexity.value}** ({self._complexity_label(result.overall_complexity)}) |")
        lines.append(f"| T-Shirt Size | **{result.tshirt_size.name}** |")
        lines.append(f"| Total Effort | **{result.total_effort_days:.1f}** person-days |")
        lines.append(f"| Recommended Story Points | **{result.recommended_story_points}** |")
        lines.append(f"| Story Point Range | {result.story_point_range[0]} - {result.story_point_range[1]} |")
        lines.append(f"| Confidence Score | {result.confidence_score:.0%} |")
        lines.append("")

        # Breakdown
        lines.append("## Effort Breakdown")
        lines.append("")

        if result.development_estimate:
            lines.extend(self._format_breakdown_markdown("Development (SWE)", result.development_estimate))

        if result.testing_estimate:
            lines.extend(self._format_breakdown_markdown("Testing (QA)", result.testing_estimate))

        if result.vendor_support_estimate:
            lines.extend(self._format_breakdown_markdown("Vendor Support", result.vendor_support_estimate))

        # Notes
        if result.estimation_notes:
            lines.append("## Analysis Notes")
            lines.append("")
            for note in result.estimation_notes:
                lines.append(f"- {note}")
            lines.append("")

        # Risks
        if result.risk_factors:
            lines.append("## Risk Factors")
            lines.append("")
            for risk in result.risk_factors:
                lines.append(f"- ⚠️ {risk}")
            lines.append("")

        return "\n".join(lines)

    def generate_json_report(self, result: ComplexityEstimationResult) -> dict:
        """Generate a JSON-serializable report"""
        return {
            "metadata": {
                "generated_at": datetime.now().isoformat(),
                "version": "1.0.0"
            },
            "jira": {
                "title": result.jira_title,
                "description_length": len(result.jira_description)
            },
            "summary": {
                "overall_complexity": result.overall_complexity.value,
                "complexity_label": self._complexity_label(result.overall_complexity),
                "tshirt_size": result.tshirt_size.name,
                "total_effort_days": round(result.total_effort_days, 2),
                "recommended_story_points": result.recommended_story_points,
                "story_point_range": {
                    "min": result.story_point_range[0],
                    "max": result.story_point_range[1]
                },
                "confidence_score": round(result.confidence_score, 2)
            },
            "breakdown": {
                "development": self._breakdown_to_dict(result.development_estimate) if result.development_estimate else None,
                "testing": self._breakdown_to_dict(result.testing_estimate) if result.testing_estimate else None,
                "vendor_support": self._breakdown_to_dict(result.vendor_support_estimate) if result.vendor_support_estimate else None
            },
            "analysis": {
                "notes": result.estimation_notes,
                "risk_factors": result.risk_factors
            },
            "detected_parameters": {
                "work_types": [wt.value for wt in result.parsed_content.work_types] if result.parsed_content else [],
                "has_api_changes": result.parsed_content.has_api_changes if result.parsed_content else False,
                "has_ui_changes": result.parsed_content.has_ui_changes if result.parsed_content else False,
                "has_database_changes": result.parsed_content.has_database_changes if result.parsed_content else False,
                "has_external_integration": result.parsed_content.has_external_integration if result.parsed_content else False,
                "integration_count": result.parsed_content.integration_count if result.parsed_content else 0,
                "endpoint_count": result.parsed_content.endpoint_count if result.parsed_content else 0,
                "screen_count": result.parsed_content.screen_count if result.parsed_content else 0
            }
        }

    def generate_csv_row(self, result: ComplexityEstimationResult) -> str:
        """Generate a CSV row for batch processing"""
        fields = [
            result.jira_title.replace(",", ";"),
            result.overall_complexity.value,
            result.tshirt_size.name,
            str(round(result.total_effort_days, 2)),
            str(result.recommended_story_points),
            f"{result.story_point_range[0]}-{result.story_point_range[1]}",
            f"{result.confidence_score:.2f}",
            str(result.parsed_content.endpoint_count if result.parsed_content else 0),
            str(result.parsed_content.screen_count if result.parsed_content else 0),
            str(result.parsed_content.integration_count if result.parsed_content else 0),
        ]
        return ",".join(fields)

    @staticmethod
    def get_csv_header() -> str:
        """Get CSV header row"""
        return "Title,Complexity,TShirt,EffortDays,StoryPoints,Range,Confidence,Endpoints,Screens,Integrations"

    def _complexity_label(self, complexity: ComplexityLevel) -> str:
        """Get human-readable label for complexity level"""
        labels = {
            ComplexityLevel.LOW: "Low - Less than 3 days",
            ComplexityLevel.MEDIUM: "Medium - 3 to 5 days",
            ComplexityLevel.HIGH: "High - 6+ days"
        }
        return labels.get(complexity, "Unknown")

    def _format_breakdown(self, title: str, breakdown: EstimationBreakdown) -> list:
        """Format a breakdown section for console output"""
        lines = []
        lines.append(f"\n{title}:")
        lines.append(f"  Total Effort: {breakdown.total_effort_days:.1f} days ({breakdown.story_points} SP)")

        if breakdown.complexity_matches:
            lines.append("  Components:")
            for match in breakdown.complexity_matches:
                lines.append(f"    [{match.code}] {match.description}")
                lines.append(f"           Effort: {match.effort_days} days | Confidence: {match.confidence:.0%}")
                if match.match_reason:
                    lines.append(f"           Reason: {match.match_reason}")
        lines.append("")
        return lines

    def _format_breakdown_markdown(self, title: str, breakdown: EstimationBreakdown) -> list:
        """Format a breakdown section for markdown output"""
        lines = []
        lines.append(f"### {title}")
        lines.append("")
        lines.append(f"**Total Effort:** {breakdown.total_effort_days:.1f} days ({breakdown.story_points} SP)")
        lines.append("")

        if breakdown.complexity_matches:
            lines.append("| Code | Description | Effort | Confidence |")
            lines.append("|------|-------------|--------|------------|")
            for match in breakdown.complexity_matches:
                lines.append(f"| {match.code} | {match.description} | {match.effort_days} days | {match.confidence:.0%} |")
        lines.append("")
        return lines

    def _breakdown_to_dict(self, breakdown: EstimationBreakdown) -> dict:
        """Convert breakdown to dictionary"""
        return {
            "work_type": breakdown.work_type,
            "total_effort_days": round(breakdown.total_effort_days, 2),
            "story_points": breakdown.story_points,
            "components": [
                {
                    "code": m.code,
                    "category": m.category,
                    "description": m.description,
                    "complexity": m.complexity.value,
                    "effort_days": m.effort_days,
                    "confidence": round(m.confidence, 2),
                    "match_reason": m.match_reason
                }
                for m in breakdown.complexity_matches
            ]
        }


def generate_report(
    result: ComplexityEstimationResult,
    format: str = "console"
) -> str:
    """
    Convenience function to generate a report.

    Args:
        result: The estimation result
        format: Output format - "console", "markdown", "json", or "csv"

    Returns:
        Formatted report string
    """
    generator = ReportGenerator()

    if format == "markdown":
        return generator.generate_markdown_report(result)
    elif format == "json":
        import json
        return json.dumps(generator.generate_json_report(result), indent=2)
    elif format == "csv":
        return generator.generate_csv_row(result)
    else:
        return generator.generate_console_report(result)

