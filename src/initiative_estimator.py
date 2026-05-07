"""
Initiative Estimator
Aggregates multiple JIRA tickets into a project/initiative-level estimation
"""

from typing import List, Dict, Optional
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum

from .estimator import estimate_complexity, ComplexityEstimationResult
from .complexity_definitions import ComplexityLevel, TShirtSize, TEAM_EFFORT_SPLIT


class InitiativeConfidence(Enum):
    """Confidence level for initiative estimates"""
    GOLD = "Gold"      # 80-100% detailed
    SILVER = "Silver"  # 50-80% detailed
    BRONZE = "Bronze"  # 30-50% detailed


@dataclass
class SprintPlan:
    """Sprint planning information"""
    sprint_number: int
    tickets: List[str]
    story_points: int
    effort_days: float


@dataclass
class TeamAllocation:
    """Team resource allocation"""
    role: str
    percentage: float
    effort_days: float
    ftes_required: float


@dataclass
class InitiativeEstimationResult:
    """Complete initiative/project estimation result"""
    # Initiative info
    initiative_name: str
    initiative_id: str
    description: str
    created_at: datetime = field(default_factory=datetime.now)

    # Ticket results
    ticket_results: List[ComplexityEstimationResult] = field(default_factory=list)

    # Summary metrics
    total_tickets: int = 0
    total_effort_days: float = 0.0
    total_story_points: int = 0

    # Breakdown by complexity
    low_complexity_count: int = 0
    medium_complexity_count: int = 0
    high_complexity_count: int = 0

    # Breakdown by work type
    development_effort_days: float = 0.0
    testing_effort_days: float = 0.0
    vendor_support_effort_days: float = 0.0

    # T-shirt distribution
    tshirt_distribution: Dict[str, int] = field(default_factory=dict)

    # Planning estimates
    estimated_sprints: int = 0
    sprint_velocity: int = 40  # Default velocity
    team_size: int = 6

    # Team allocation
    team_allocations: List[TeamAllocation] = field(default_factory=list)

    # Sprint plan
    sprint_plan: List[SprintPlan] = field(default_factory=list)

    # Confidence
    confidence_level: InitiativeConfidence = InitiativeConfidence.BRONZE
    average_confidence: float = 0.0

    # Risk summary
    high_risk_tickets: List[str] = field(default_factory=list)
    overall_risks: List[str] = field(default_factory=list)

    # Cost estimate (optional)
    estimated_cost_aed: float = 0.0
    cost_breakdown: Dict[str, float] = field(default_factory=dict)


class InitiativeEstimator:
    """Estimates complexity for entire initiatives/projects"""

    # Cost rates from BUSLA template (per day in AED)
    DAILY_RATES = {
        "software_engineering": 1739.88,
        "quality_engineering": 1845.97,
        "architecture": 2652.25,
        "delivery": 2652.25,
        "devops": 2196.06,
    }

    # Days per sprint
    DAYS_PER_SPRINT = 10

    # Working days per month
    DAYS_PER_MONTH = 18

    def __init__(self, sprint_velocity: int = 40, team_size: int = 6):
        """
        Initialize the initiative estimator.

        Args:
            sprint_velocity: Story points the team can deliver per sprint
            team_size: Number of team members
        """
        self.sprint_velocity = sprint_velocity
        self.team_size = team_size

    def estimate_initiative(
        self,
        tickets: List[Dict[str, str]],
        initiative_name: str = "New Initiative",
        initiative_id: str = "",
        description: str = ""
    ) -> InitiativeEstimationResult:
        """
        Estimate an entire initiative from a list of tickets.

        Args:
            tickets: List of dicts with 'title' and 'description' keys
            initiative_name: Name of the initiative
            initiative_id: Optional ID (e.g., JIRA epic key)
            description: Initiative description

        Returns:
            InitiativeEstimationResult with complete estimation
        """
        result = InitiativeEstimationResult(
            initiative_name=initiative_name,
            initiative_id=initiative_id,
            description=description,
            sprint_velocity=self.sprint_velocity,
            team_size=self.team_size
        )

        # Initialize T-shirt distribution
        for size in TShirtSize:
            result.tshirt_distribution[size.name] = 0

        # Estimate each ticket
        for ticket in tickets:
            title = ticket.get('title', ticket.get('summary', ''))
            desc = ticket.get('description', ticket.get('body', ''))

            ticket_result = estimate_complexity(desc, title)
            result.ticket_results.append(ticket_result)

            # Aggregate metrics
            result.total_tickets += 1
            result.total_effort_days += ticket_result.total_effort_days
            result.total_story_points += ticket_result.recommended_story_points

            # Complexity breakdown
            if ticket_result.overall_complexity == ComplexityLevel.LOW:
                result.low_complexity_count += 1
            elif ticket_result.overall_complexity == ComplexityLevel.MEDIUM:
                result.medium_complexity_count += 1
            else:
                result.high_complexity_count += 1

            # Work type breakdown
            if ticket_result.development_estimate:
                result.development_effort_days += ticket_result.development_estimate.total_effort_days
            if ticket_result.testing_estimate:
                result.testing_effort_days += ticket_result.testing_estimate.total_effort_days
            if ticket_result.vendor_support_estimate:
                result.vendor_support_effort_days += ticket_result.vendor_support_estimate.total_effort_days

            # T-shirt distribution
            result.tshirt_distribution[ticket_result.tshirt_size.name] += 1

            # Track high-risk tickets
            if ticket_result.risk_factors:
                result.high_risk_tickets.append(title)

        # Calculate averages and planning
        result = self._calculate_planning(result)
        result = self._calculate_team_allocation(result)
        result = self._calculate_costs(result)
        result = self._generate_sprint_plan(result)
        result = self._assess_confidence(result)
        result = self._identify_overall_risks(result)

        return result

    def _calculate_planning(self, result: InitiativeEstimationResult) -> InitiativeEstimationResult:
        """Calculate sprint and timeline planning"""
        if result.total_story_points > 0:
            result.estimated_sprints = max(1,
                (result.total_story_points + self.sprint_velocity - 1) // self.sprint_velocity
            )

        if result.ticket_results:
            result.average_confidence = sum(
                t.confidence_score for t in result.ticket_results
            ) / len(result.ticket_results)

        return result

    def _calculate_team_allocation(self, result: InitiativeEstimationResult) -> InitiativeEstimationResult:
        """Calculate team resource allocation"""
        total_effort = result.total_effort_days

        if total_effort <= 0:
            return result

        # Software Engineering allocation
        swe_effort = result.development_effort_days
        swe_pct = (swe_effort / total_effort * 100) if total_effort > 0 else 60
        result.team_allocations.append(TeamAllocation(
            role="Software Engineering",
            percentage=swe_pct,
            effort_days=swe_effort,
            ftes_required=swe_effort / (result.estimated_sprints * self.DAYS_PER_SPRINT) if result.estimated_sprints > 0 else 0
        ))

        # Quality Engineering allocation
        qa_effort = result.testing_effort_days
        qa_pct = (qa_effort / total_effort * 100) if total_effort > 0 else 20
        result.team_allocations.append(TeamAllocation(
            role="Quality Engineering",
            percentage=qa_pct,
            effort_days=qa_effort,
            ftes_required=qa_effort / (result.estimated_sprints * self.DAYS_PER_SPRINT) if result.estimated_sprints > 0 else 0
        ))

        # Other roles (Delivery, Architecture, etc.)
        other_effort = total_effort - swe_effort - qa_effort
        if other_effort > 0:
            result.team_allocations.append(TeamAllocation(
                role="Other (Delivery, Architecture)",
                percentage=(other_effort / total_effort * 100),
                effort_days=other_effort,
                ftes_required=other_effort / (result.estimated_sprints * self.DAYS_PER_SPRINT) if result.estimated_sprints > 0 else 0
            ))

        return result

    def _calculate_costs(self, result: InitiativeEstimationResult) -> InitiativeEstimationResult:
        """Calculate cost estimates"""
        # Development costs
        dev_cost = result.development_effort_days * self.DAILY_RATES["software_engineering"]
        result.cost_breakdown["Software Engineering"] = dev_cost

        # QA costs
        qa_cost = result.testing_effort_days * self.DAILY_RATES["quality_engineering"]
        result.cost_breakdown["Quality Engineering"] = qa_cost

        # Vendor support / other costs
        other_effort = result.total_effort_days - result.development_effort_days - result.testing_effort_days
        other_cost = other_effort * self.DAILY_RATES["delivery"]
        result.cost_breakdown["Other"] = other_cost

        # Total
        result.estimated_cost_aed = dev_cost + qa_cost + other_cost

        return result

    def _generate_sprint_plan(self, result: InitiativeEstimationResult) -> InitiativeEstimationResult:
        """Generate a suggested sprint plan"""
        if not result.ticket_results:
            return result

        # Sort tickets by story points (larger first for better planning)
        sorted_tickets = sorted(
            result.ticket_results,
            key=lambda t: t.recommended_story_points,
            reverse=True
        )

        current_sprint = 1
        current_sprint_points = 0
        current_sprint_tickets = []
        current_sprint_effort = 0.0

        for ticket in sorted_tickets:
            if current_sprint_points + ticket.recommended_story_points > self.sprint_velocity:
                # Save current sprint
                if current_sprint_tickets:
                    result.sprint_plan.append(SprintPlan(
                        sprint_number=current_sprint,
                        tickets=current_sprint_tickets,
                        story_points=current_sprint_points,
                        effort_days=current_sprint_effort
                    ))

                # Start new sprint
                current_sprint += 1
                current_sprint_points = 0
                current_sprint_tickets = []
                current_sprint_effort = 0.0

            current_sprint_tickets.append(ticket.jira_title)
            current_sprint_points += ticket.recommended_story_points
            current_sprint_effort += ticket.total_effort_days

        # Save last sprint
        if current_sprint_tickets:
            result.sprint_plan.append(SprintPlan(
                sprint_number=current_sprint,
                tickets=current_sprint_tickets,
                story_points=current_sprint_points,
                effort_days=current_sprint_effort
            ))

        return result

    def _assess_confidence(self, result: InitiativeEstimationResult) -> InitiativeEstimationResult:
        """Assess overall confidence level"""
        if result.average_confidence >= 0.8:
            result.confidence_level = InitiativeConfidence.GOLD
        elif result.average_confidence >= 0.5:
            result.confidence_level = InitiativeConfidence.SILVER
        else:
            result.confidence_level = InitiativeConfidence.BRONZE

        return result

    def _identify_overall_risks(self, result: InitiativeEstimationResult) -> InitiativeEstimationResult:
        """Identify overall initiative risks"""

        # Large initiative risk
        if result.total_effort_days > 100:
            result.overall_risks.append(
                f"Large initiative ({result.total_effort_days:.0f} days) - consider phased delivery"
            )

        # High complexity ratio
        if result.total_tickets > 0:
            high_pct = result.high_complexity_count / result.total_tickets * 100
            if high_pct > 40:
                result.overall_risks.append(
                    f"High complexity ratio ({high_pct:.0f}% of tickets) - may need senior resources"
                )

        # Many sprints
        if result.estimated_sprints > 6:
            result.overall_risks.append(
                f"Long timeline ({result.estimated_sprints} sprints) - scope creep risk"
            )

        # Low confidence
        if result.average_confidence < 0.5:
            result.overall_risks.append(
                "Low estimation confidence - recommend detailed analysis of unclear items"
            )

        # Many high-risk tickets
        if len(result.high_risk_tickets) > result.total_tickets * 0.3:
            result.overall_risks.append(
                f"{len(result.high_risk_tickets)} tickets flagged with risks - review required"
            )

        return result


def estimate_initiative(
    tickets: List[Dict[str, str]],
    initiative_name: str = "New Initiative",
    sprint_velocity: int = 40,
    team_size: int = 6
) -> InitiativeEstimationResult:
    """
    Convenience function to estimate an initiative.

    Args:
        tickets: List of ticket dicts with 'title' and 'description'
        initiative_name: Name of the initiative
        sprint_velocity: Team's sprint velocity in story points
        team_size: Number of team members

    Returns:
        InitiativeEstimationResult
    """
    estimator = InitiativeEstimator(sprint_velocity=sprint_velocity, team_size=team_size)
    return estimator.estimate_initiative(tickets, initiative_name=initiative_name)

