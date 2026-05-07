#!/usr/bin/env python3
"""
Calibration Module for Complexity Estimator

This module allows you to:
1. Add historical data (completed tickets with actual effort)
2. Calibrate the estimation model based on your team's velocity
3. Add custom complexity definitions specific to your domain
4. Override default effort values

Usage:
1. Create calibration_data.json with your historical tickets
2. Run calibrate() to adjust the model
3. Add domain-specific keywords and complexity codes
"""

import json
import os
from dataclasses import dataclass, asdict
from typing import Dict, List, Optional, Tuple
from datetime import datetime

CALIBRATION_FILE = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'calibration_data.json')
CUSTOM_COMPLEXITY_FILE = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'custom_complexity.json')


@dataclass
class HistoricalTicket:
    """A completed ticket with actual effort data"""
    jira_id: str
    title: str
    description: str
    actual_story_points: int
    actual_effort_days: float
    ticket_type: str  # story, epic, bug, etc.
    category: str  # api, ui, integration, etc.
    completed_date: str
    notes: str = ""


@dataclass
class CalibrationResult:
    """Result of calibration analysis"""
    sample_size: int
    average_deviation: float  # How far off estimates are on average
    suggested_multiplier: float  # Multiplier to apply to estimates
    category_adjustments: Dict[str, float]  # Per-category adjustments
    recommendations: List[str]


class CalibrationManager:
    """Manages calibration data and model adjustments"""

    def __init__(self):
        self.historical_data: List[HistoricalTicket] = []
        self.custom_complexity: Dict[str, dict] = {}
        self.multiplier: float = 1.0
        self.category_multipliers: Dict[str, float] = {}
        self._load_data()

    def _load_data(self):
        """Load existing calibration data"""
        if os.path.exists(CALIBRATION_FILE):
            try:
                with open(CALIBRATION_FILE, 'r') as f:
                    data = json.load(f)
                    self.historical_data = [
                        HistoricalTicket(**t) for t in data.get('historical_tickets', [])
                    ]
                    self.multiplier = data.get('multiplier', 1.0)
                    self.category_multipliers = data.get('category_multipliers', {})
            except Exception as e:
                print(f"Warning: Could not load calibration data: {e}")

        if os.path.exists(CUSTOM_COMPLEXITY_FILE):
            try:
                with open(CUSTOM_COMPLEXITY_FILE, 'r') as f:
                    self.custom_complexity = json.load(f)
            except Exception as e:
                print(f"Warning: Could not load custom complexity: {e}")

    def save_data(self):
        """Save calibration data"""
        data = {
            'historical_tickets': [asdict(t) for t in self.historical_data],
            'multiplier': self.multiplier,
            'category_multipliers': self.category_multipliers,
            'last_updated': datetime.now().isoformat()
        }
        with open(CALIBRATION_FILE, 'w') as f:
            json.dump(data, f, indent=2)

        if self.custom_complexity:
            with open(CUSTOM_COMPLEXITY_FILE, 'w') as f:
                json.dump(self.custom_complexity, f, indent=2)

    def add_historical_ticket(self, ticket: HistoricalTicket):
        """Add a completed ticket for calibration"""
        self.historical_data.append(ticket)
        self.save_data()

    def add_historical_tickets_bulk(self, tickets: List[dict]):
        """Add multiple tickets at once"""
        for t in tickets:
            self.historical_data.append(HistoricalTicket(**t))
        self.save_data()

    def calibrate(self) -> CalibrationResult:
        """
        Analyze historical data and calibrate the model

        Returns calibration recommendations
        """
        if len(self.historical_data) < 5:
            return CalibrationResult(
                sample_size=len(self.historical_data),
                average_deviation=0,
                suggested_multiplier=1.0,
                category_adjustments={},
                recommendations=[
                    "Add at least 5 historical tickets for meaningful calibration",
                    f"Currently have {len(self.historical_data)} tickets"
                ]
            )

        # Import estimator to compare estimates vs actuals
        from .estimator import estimate_complexity

        deviations = []
        category_deviations: Dict[str, List[float]] = {}

        for ticket in self.historical_data:
            # Get estimated values
            result = estimate_complexity(ticket.description, ticket.title)
            estimated_sp = result.recommended_story_points
            estimated_days = result.total_effort_days

            # Calculate deviation
            sp_deviation = (estimated_sp - ticket.actual_story_points) / max(ticket.actual_story_points, 1)
            days_deviation = (estimated_days - ticket.actual_effort_days) / max(ticket.actual_effort_days, 0.5)

            avg_deviation = (sp_deviation + days_deviation) / 2
            deviations.append(avg_deviation)

            # Track by category
            cat = ticket.category.lower()
            if cat not in category_deviations:
                category_deviations[cat] = []
            category_deviations[cat].append(avg_deviation)

        # Calculate overall multiplier
        avg_deviation = sum(deviations) / len(deviations)

        # If estimates are too high, multiplier < 1; if too low, multiplier > 1
        suggested_multiplier = 1.0 / (1.0 + avg_deviation) if avg_deviation != -1 else 1.0

        # Calculate per-category adjustments
        category_adjustments = {}
        for cat, devs in category_deviations.items():
            cat_avg = sum(devs) / len(devs)
            category_adjustments[cat] = 1.0 / (1.0 + cat_avg) if cat_avg != -1 else 1.0

        # Generate recommendations
        recommendations = []
        if avg_deviation > 0.3:
            recommendations.append("Estimates are running HIGH by ~{:.0%}. Consider reducing base effort values.".format(avg_deviation))
        elif avg_deviation < -0.3:
            recommendations.append("Estimates are running LOW by ~{:.0%}. Consider increasing base effort values.".format(abs(avg_deviation)))
        else:
            recommendations.append("Estimates are within acceptable range (±30%)")

        for cat, mult in category_adjustments.items():
            if mult < 0.7:
                recommendations.append(f"'{cat}' category is over-estimated. Suggested multiplier: {mult:.2f}")
            elif mult > 1.3:
                recommendations.append(f"'{cat}' category is under-estimated. Suggested multiplier: {mult:.2f}")

        return CalibrationResult(
            sample_size=len(self.historical_data),
            average_deviation=avg_deviation,
            suggested_multiplier=suggested_multiplier,
            category_adjustments=category_adjustments,
            recommendations=recommendations
        )

    def apply_calibration(self, result: CalibrationResult):
        """Apply calibration results to the model"""
        self.multiplier = result.suggested_multiplier
        self.category_multipliers = result.category_adjustments
        self.save_data()

    def add_custom_keyword(self, keyword: str, category: str, complexity_code: str):
        """Add a custom keyword mapping"""
        if 'keywords' not in self.custom_complexity:
            self.custom_complexity['keywords'] = {}

        self.custom_complexity['keywords'][keyword.lower()] = {
            'category': category,
            'complexity_code': complexity_code
        }
        self.save_data()

    def add_custom_complexity(self, code: str, category: str, description: str,
                             complexity: str, effort_days: float, keywords: List[str]):
        """Add a custom complexity definition"""
        if 'definitions' not in self.custom_complexity:
            self.custom_complexity['definitions'] = {}

        self.custom_complexity['definitions'][code] = {
            'code': code,
            'category': category,
            'description': description,
            'complexity': complexity,
            'effort_days': effort_days,
            'keywords': keywords
        }
        self.save_data()

    def get_adjusted_effort(self, base_effort: float, category: str = None) -> float:
        """Get effort adjusted by calibration"""
        effort = base_effort * self.multiplier

        if category and category.lower() in self.category_multipliers:
            effort *= self.category_multipliers[category.lower()]

        return effort


# Global calibration manager instance
_calibration_manager: Optional[CalibrationManager] = None

def get_calibration_manager() -> CalibrationManager:
    """Get the global calibration manager"""
    global _calibration_manager
    if _calibration_manager is None:
        _calibration_manager = CalibrationManager()
    return _calibration_manager


# Example usage and sample data format
SAMPLE_HISTORICAL_DATA = """
# Example calibration_data.json format:
{
    "historical_tickets": [
        {
            "jira_id": "TREX-1234",
            "title": "Implement EMI payment integration with CCAvenue",
            "description": "API integration for EMI payment flow...",
            "actual_story_points": 8,
            "actual_effort_days": 10.5,
            "ticket_type": "story",
            "category": "api_integration",
            "completed_date": "2026-03-15",
            "notes": "Took longer due to vendor delays"
        },
        {
            "jira_id": "TREX-1235",
            "title": "Add baggage selection UI component",
            "description": "UI component for selecting baggage...",
            "actual_story_points": 5,
            "actual_effort_days": 4.0,
            "ticket_type": "story",
            "category": "ui_frontend",
            "completed_date": "2026-03-20",
            "notes": ""
        }
    ],
    "multiplier": 1.0,
    "category_multipliers": {}
}
"""

# Custom complexity example
SAMPLE_CUSTOM_COMPLEXITY = """
# Example custom_complexity.json format:
{
    "keywords": {
        "ccavenue": {"category": "Payment Integration", "complexity_code": "PAY3"},
        "flx": {"category": "FLX Integration", "complexity_code": "FLX2"},
        "emi": {"category": "EMI Feature", "complexity_code": "EMI2"}
    },
    "definitions": {
        "PAY3": {
            "code": "PAY3",
            "category": "Payment Integration",
            "description": "Payment gateway integration - Complex (CCAvenue, EMI)",
            "complexity": "H",
            "effort_days": 8.0,
            "keywords": ["payment gateway", "ccavenue", "emi", "instalment"]
        },
        "FLX2": {
            "code": "FLX2",
            "category": "FLX Integration",
            "description": "FLX API Integration - Standard",
            "complexity": "M",
            "effort_days": 5.0,
            "keywords": ["flx", "flight", "pricing", "availability"]
        }
    }
}
"""


if __name__ == "__main__":
    # Demo/test
    print("Calibration Module")
    print("=" * 50)

    manager = get_calibration_manager()

    print(f"Historical tickets loaded: {len(manager.historical_data)}")
    print(f"Current multiplier: {manager.multiplier}")
    print(f"Category multipliers: {manager.category_multipliers}")

    if manager.historical_data:
        result = manager.calibrate()
        print(f"\nCalibration Results:")
        print(f"  Sample size: {result.sample_size}")
        print(f"  Average deviation: {result.average_deviation:.2%}")
        print(f"  Suggested multiplier: {result.suggested_multiplier:.2f}")
        print(f"  Recommendations:")
        for rec in result.recommendations:
            print(f"    - {rec}")
    else:
        print("\nNo historical data. Add completed tickets to calibrate.")
        print("\nSample data format:")
        print(SAMPLE_HISTORICAL_DATA)

