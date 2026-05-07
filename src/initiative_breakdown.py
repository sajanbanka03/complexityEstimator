#!/usr/bin/env python3
"""
Initiative Breakdown Module
Automatically detects if a description is an initiative and breaks it down into stories
"""

import re
from dataclasses import dataclass, field
from typing import List, Tuple, Optional
from enum import Enum


class TicketType(Enum):
    """Type of ticket based on content analysis"""
    SINGLE_STORY = "single_story"
    EPIC = "epic"
    INITIATIVE = "initiative"
    FEATURE = "feature"


@dataclass
class DetectionResult:
    """Result of ticket type detection"""
    ticket_type: TicketType
    confidence: float  # 0.0 to 1.0
    indicators: List[str]
    suggested_breakdown: bool


@dataclass
class StoryBreakdown:
    """A broken-down story from an initiative"""
    title: str
    description: str
    category: str  # e.g., "API Integration", "UI", "Testing"
    estimated_complexity: str  # "Low", "Medium", "High"


@dataclass
class InitiativeBreakdownResult:
    """Result of initiative breakdown"""
    original_title: str
    original_description: str
    ticket_type: TicketType
    stories: List[StoryBreakdown]
    summary: str


# Keywords that indicate an initiative or feature-level description
INITIATIVE_INDICATORS = {
    'scope_keywords': [
        'scope', 'overview', 'objective', 'goals', 'benefits',
        'product scope', 'project scope', 'initiative', 'feature'
    ],
    'multi_channel': [
        'channels', 'desktop', 'mobile web', 'mobile app', 'ios', 'android',
        'resconnect', 'dex', 'api', 'all channels'
    ],
    'multi_product': [
        'products covered', 'all products', 'flight', 'seat', 'baggage',
        'lounge', 'ancillary', 'ancillaries'
    ],
    'business_terms': [
        'customer proposition', 'benefits', 'roi', 'conversion', 'revenue',
        'business case', 'next steps', 'stakeholders', 'eligibility'
    ],
    'flow_indicators': [
        'proposed flow', 'payment flow', 'user flow', 'customer journey',
        'end to end', 'e2e flow'
    ],
    'section_headers': [
        'overview:', 'scope:', 'requirements:', 'technical:', 'benefits:',
        'acceptance criteria:', 'eligibility:', 'next steps:'
    ]
}

# Categories for story breakdown
STORY_CATEGORIES = {
    'api_integration': {
        'keywords': ['api', 'integration', 'service', 'endpoint', 'rest', 'gateway', 'webhook'],
        'title_template': '{prefix}: API Integration - {detail}',
        'description_template': 'Implement API integration for {feature}.\n\nTechnical Requirements:\n{requirements}'
    },
    'ui_frontend': {
        'keywords': ['ui', 'frontend', 'display', 'screen', 'page', 'component', 'button', 'form'],
        'title_template': '{prefix}: UI - {detail}',
        'description_template': 'Implement UI components for {feature}.\n\nUI Requirements:\n{requirements}'
    },
    'backend_logic': {
        'keywords': ['logic', 'processing', 'calculation', 'validation', 'rule', 'engine'],
        'title_template': '{prefix}: Backend Logic - {detail}',
        'description_template': 'Implement backend logic for {feature}.\n\nTechnical Requirements:\n{requirements}'
    },
    'database': {
        'keywords': ['database', 'db', 'table', 'schema', 'migration', 'query', 'storage'],
        'title_template': '{prefix}: Database - {detail}',
        'description_template': 'Database changes for {feature}.\n\nRequirements:\n{requirements}'
    },
    'configuration': {
        'keywords': ['config', 'configuration', 'settings', 'rules', 'eligibility', 'parameters'],
        'title_template': '{prefix}: Configuration - {detail}',
        'description_template': 'Configuration and business rules for {feature}.\n\nConfiguration:\n{requirements}'
    },
    'mobile': {
        'keywords': ['mobile', 'ios', 'android', 'app', 'native'],
        'title_template': '{prefix}: Mobile App - {detail}',
        'description_template': 'Mobile app implementation for {feature}.\n\nRequirements:\n{requirements}'
    },
    'testing': {
        'keywords': ['test', 'testing', 'qa', 'e2e', 'component test', 'integration test'],
        'title_template': '{prefix}: Testing - {detail}',
        'description_template': 'Testing for {feature}.\n\nTest Coverage:\n{requirements}'
    },
    'communication': {
        'keywords': ['email', 'notification', 'communication', 'confirmation', 'message'],
        'title_template': '{prefix}: Communication - {detail}',
        'description_template': 'Customer communication for {feature}.\n\nRequirements:\n{requirements}'
    },
    'analytics': {
        'keywords': ['analytics', 'reporting', 'metrics', 'tracking', 'dashboard'],
        'title_template': '{prefix}: Analytics - {detail}',
        'description_template': 'Analytics and reporting for {feature}.\n\nMetrics:\n{requirements}'
    },
    'documentation': {
        'keywords': ['documentation', 'docs', 'runbook', 'vendor', 'coordination'],
        'title_template': '{prefix}: Documentation & Support - {detail}',
        'description_template': 'Documentation and vendor coordination for {feature}.\n\nDeliverables:\n{requirements}'
    }
}


def detect_ticket_type(title: str, description: str) -> DetectionResult:
    """
    Analyze title and description to detect if it's an initiative, epic, or single story
    """
    text = f"{title} {description}".lower()
    indicators_found = []
    score = 0

    # Check for initiative indicators
    for category, keywords in INITIATIVE_INDICATORS.items():
        for keyword in keywords:
            if keyword.lower() in text:
                indicators_found.append(f"{category}: {keyword}")
                score += 1

    # Check description length (initiatives tend to be longer)
    if len(description) > 2000:
        score += 3
        indicators_found.append("Long description (>2000 chars)")
    elif len(description) > 1000:
        score += 2
        indicators_found.append("Medium description (>1000 chars)")

    # Check for multiple sections (headers with colons)
    sections = re.findall(r'\n\s*[A-Z][^:\n]+:', description)
    if len(sections) >= 3:
        score += 2
        indicators_found.append(f"Multiple sections ({len(sections)} found)")

    # Check for bullet point lists
    bullet_count = len(re.findall(r'^\s*[-•*]\s+', description, re.MULTILINE))
    if bullet_count >= 10:
        score += 2
        indicators_found.append(f"Many bullet points ({bullet_count})")
    elif bullet_count >= 5:
        score += 1
        indicators_found.append(f"Several bullet points ({bullet_count})")

    # Check for numbered lists
    numbered_count = len(re.findall(r'^\s*\d+[\.\)]\s+', description, re.MULTILINE))
    if numbered_count >= 5:
        score += 1
        indicators_found.append(f"Numbered list ({numbered_count} items)")

    # Check for channel mentions
    channels = ['ibe', 'myb', 'mobile', 'desktop', 'app', 'api', 'resconnect', 'dex']
    channel_count = sum(1 for c in channels if c in text)
    if channel_count >= 3:
        score += 2
        indicators_found.append(f"Multiple channels ({channel_count})")

    # Determine ticket type based on score
    if score >= 10:
        ticket_type = TicketType.INITIATIVE
        confidence = min(0.95, 0.5 + score * 0.03)
    elif score >= 6:
        ticket_type = TicketType.FEATURE
        confidence = min(0.85, 0.4 + score * 0.05)
    elif score >= 3:
        ticket_type = TicketType.EPIC
        confidence = min(0.75, 0.3 + score * 0.1)
    else:
        ticket_type = TicketType.SINGLE_STORY
        confidence = max(0.6, 1.0 - score * 0.1)

    return DetectionResult(
        ticket_type=ticket_type,
        confidence=confidence,
        indicators=indicators_found,
        suggested_breakdown=ticket_type in [TicketType.INITIATIVE, TicketType.FEATURE]
    )


def extract_sections(description: str) -> dict:
    """Extract sections from description based on headers"""
    sections = {}

    # Split by section headers (words followed by colon at start of line or after newline)
    pattern = r'(?:^|\n)([A-Z][^:\n]{2,30}):\s*\n?'
    parts = re.split(pattern, description, flags=re.MULTILINE)

    current_section = 'overview'
    for i, part in enumerate(parts):
        if i == 0:
            if part.strip():
                sections['overview'] = part.strip()
        elif i % 2 == 1:
            current_section = part.strip().lower().replace(' ', '_')
        else:
            sections[current_section] = part.strip()

    return sections


def extract_requirements(text: str) -> List[str]:
    """Extract requirements/bullet points from text"""
    requirements = []

    # Find bullet points
    bullets = re.findall(r'^\s*[-•*]\s+(.+)$', text, re.MULTILINE)
    requirements.extend(bullets)

    # Find numbered items
    numbered = re.findall(r'^\s*\d+[\.\)]\s+(.+)$', text, re.MULTILINE)
    requirements.extend(numbered)

    return requirements


def generate_story_from_requirements(
    prefix: str,
    category: str,
    requirements: List[str],
    feature_name: str
) -> Optional[StoryBreakdown]:
    """Generate a story breakdown from requirements"""
    if not requirements:
        return None

    cat_config = STORY_CATEGORIES.get(category)
    if not cat_config:
        return None

    # Determine detail from requirements
    detail = requirements[0][:50] if requirements else category.replace('_', ' ').title()

    # Build description
    req_text = '\n'.join(f"- {r}" for r in requirements[:10])  # Limit to 10 items

    title = cat_config['title_template'].format(
        prefix=prefix,
        detail=detail.split('\n')[0][:40]
    )

    description = cat_config['description_template'].format(
        feature=feature_name,
        requirements=req_text
    )

    # Estimate complexity based on requirement count
    if len(requirements) >= 8:
        complexity = "High"
    elif len(requirements) >= 4:
        complexity = "Medium"
    else:
        complexity = "Low"

    return StoryBreakdown(
        title=title,
        description=description,
        category=category,
        estimated_complexity=complexity
    )


def categorize_requirement(requirement: str) -> str:
    """Categorize a requirement into a story category"""
    req_lower = requirement.lower()

    for category, config in STORY_CATEGORIES.items():
        for keyword in config['keywords']:
            if keyword in req_lower:
                return category

    return 'backend_logic'  # Default category


def breakdown_initiative(title: str, description: str) -> InitiativeBreakdownResult:
    """
    Break down an initiative into multiple stories
    """
    # Extract prefix from title (e.g., "OSA-142" from "OSA-142: Feature Name")
    prefix_match = re.match(r'^([A-Z]+-\d+)', title)
    prefix = prefix_match.group(1) if prefix_match else "STORY"

    # Extract feature name
    feature_match = re.search(r':\s*(.+?)(?:\s*[-|]|$)', title)
    feature_name = feature_match.group(1).strip() if feature_match else title[:50]

    # Detect ticket type
    detection = detect_ticket_type(title, description)

    # If it's a single story, don't break down
    if detection.ticket_type == TicketType.SINGLE_STORY:
        return InitiativeBreakdownResult(
            original_title=title,
            original_description=description,
            ticket_type=detection.ticket_type,
            stories=[StoryBreakdown(
                title=title,
                description=description,
                category='single',
                estimated_complexity='Medium'
            )],
            summary="Single story - no breakdown needed"
        )

    # Extract sections and requirements
    sections = extract_sections(description)
    all_requirements = extract_requirements(description)

    # Group requirements by category
    categorized_reqs = {}
    for req in all_requirements:
        category = categorize_requirement(req)
        if category not in categorized_reqs:
            categorized_reqs[category] = []
        categorized_reqs[category].append(req)

    # Generate stories
    stories = []
    story_num = 1

    # Always create core stories for initiatives
    core_categories = ['api_integration', 'ui_frontend', 'backend_logic', 'configuration', 'testing']

    for category in core_categories:
        reqs = categorized_reqs.get(category, [])

        # Generate reasonable requirements if none found
        if not reqs:
            if category == 'api_integration' and ('api' in description.lower() or 'integration' in description.lower()):
                reqs = [f"API integration for {feature_name}", "Error handling", "Retry logic"]
            elif category == 'ui_frontend' and ('ui' in description.lower() or 'page' in description.lower() or 'display' in description.lower()):
                reqs = [f"UI components for {feature_name}", "Mobile responsive", "User experience"]
            elif category == 'testing':
                reqs = ["Unit tests", "Component tests", "Integration tests", "E2E tests"]
            elif category == 'configuration' and ('config' in description.lower() or 'eligib' in description.lower()):
                reqs = ["Business rules configuration", "Eligibility rules", "Admin settings"]
            else:
                continue

        story = generate_story_from_requirements(
            prefix=f"{prefix}-{story_num}",
            category=category,
            requirements=reqs,
            feature_name=feature_name
        )

        if story:
            stories.append(story)
            story_num += 1

    # Add additional stories for found categories
    for category, reqs in categorized_reqs.items():
        if category not in core_categories and reqs:
            story = generate_story_from_requirements(
                prefix=f"{prefix}-{story_num}",
                category=category,
                requirements=reqs,
                feature_name=feature_name
            )
            if story:
                stories.append(story)
                story_num += 1

    # Ensure minimum stories for initiatives
    if detection.ticket_type == TicketType.INITIATIVE and len(stories) < 5:
        # Add documentation story
        stories.append(StoryBreakdown(
            title=f"{prefix}-{story_num}: Documentation & Coordination",
            description=f"Documentation and coordination for {feature_name}.\n\n- Technical design document\n- API documentation\n- Runbook\n- Stakeholder coordination",
            category='documentation',
            estimated_complexity='Low'
        ))

    summary = f"Broke down into {len(stories)} stories based on {len(all_requirements)} requirements found"

    return InitiativeBreakdownResult(
        original_title=title,
        original_description=description,
        ticket_type=detection.ticket_type,
        stories=stories,
        summary=summary
    )


def auto_estimate_initiative(title: str, description: str, user_ticket_type: str = 'auto') -> dict:
    """
    Main entry point: Auto-detect, breakdown if needed, and estimate

    Args:
        title: Ticket title
        description: Ticket description
        user_ticket_type: User-selected type ('initiative', 'feature', 'epic', 'story', 'bug', 'task', 'auto')

    Returns a dictionary with all results
    """
    import sys
    import os
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

    from src.estimator import estimate_complexity
    from src.initiative_estimator import estimate_initiative

    # Detect ticket type (for info purposes)
    detection = detect_ticket_type(title, description)

    # Determine if we should breakdown based on user selection
    # If user explicitly selected a type, use that; otherwise use auto-detection
    should_breakdown = False
    effective_type = user_ticket_type

    if user_ticket_type == 'auto':
        should_breakdown = detection.suggested_breakdown
        effective_type = detection.ticket_type.value
    elif user_ticket_type in ['initiative', 'feature', 'epic']:
        should_breakdown = True
    else:
        # story, bug, task - no breakdown
        should_breakdown = False

    result = {
        'detection': {
            'type': effective_type,
            'confidence': round(detection.confidence * 100, 1),
            'indicators': detection.indicators,
            'needs_breakdown': should_breakdown,
            'user_selected': user_ticket_type
        }
    }

    if should_breakdown:
        # Break down the initiative
        breakdown = breakdown_initiative(title, description)

        # Convert stories to ticket format for estimation
        tickets = [
            {'title': s.title, 'description': s.description}
            for s in breakdown.stories
        ]

        # Run initiative estimation
        initiative_result = estimate_initiative(
            tickets=tickets,
            initiative_name=title,
            sprint_velocity=40,
            team_size=6
        )

        result['breakdown'] = {
            'original_title': breakdown.original_title,
            'story_count': len(breakdown.stories),
            'stories': [
                {
                    'title': s.title,
                    'category': s.category,
                    'complexity': s.estimated_complexity,
                    'description_preview': s.description[:200] + '...' if len(s.description) > 200 else s.description
                }
                for s in breakdown.stories
            ],
            'summary': breakdown.summary
        }

        result['estimation'] = {
            'total_story_points': initiative_result.total_story_points,
            'total_effort_days': round(initiative_result.total_effort_days, 1),
            'estimated_sprints': initiative_result.estimated_sprints,
            'confidence': initiative_result.confidence_level.value,
            'effort_breakdown': {
                'development': round(initiative_result.development_effort_days, 1),
                'testing': round(initiative_result.testing_effort_days, 1),
                'vendor_support': round(initiative_result.vendor_support_effort_days, 1)
            },
            'cost_aed': round(initiative_result.estimated_cost_aed, 0)
        }

        # Individual story estimates
        result['story_estimates'] = []
        for i, ticket_result in enumerate(initiative_result.ticket_results):
            result['story_estimates'].append({
                'title': breakdown.stories[i].title if i < len(breakdown.stories) else f"Story {i+1}",
                'story_points': ticket_result.recommended_story_points,
                'effort_days': round(ticket_result.total_effort_days, 1),
                'tshirt_size': ticket_result.tshirt_size.name
            })
    else:
        # Single story estimation
        single_result = estimate_complexity(description, title)
        result['estimation'] = {
            'story_points': single_result.recommended_story_points,
            'effort_days': round(single_result.total_effort_days, 1),
            'tshirt_size': single_result.tshirt_size.name,
            'complexity': single_result.overall_complexity.value
        }

    return result


# For command line testing
if __name__ == "__main__":
    import sys
    import json

    if len(sys.argv) > 1:
        # Read from file
        with open(sys.argv[1], 'r') as f:
            data = json.load(f)

        if isinstance(data, list):
            data = data[0]

        title = data.get('title', '')
        description = data.get('description', '')
    else:
        title = "Test Initiative"
        description = "Test description"

    result = auto_estimate_initiative(title, description)
    print(json.dumps(result, indent=2))

