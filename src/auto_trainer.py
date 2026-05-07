#!/usr/bin/env python3
"""
Auto-Training Module for Complexity Estimator

Automatically fetches completed JIRA tickets and adds them to the calibration data.
This allows the model to learn from your team's actual velocity over time.

SAFETY: This module is DISABLED by default.
Edit auto_train_config.json to enable.

Usage:
    python -m src.auto_trainer              # Run with current config
    python -m src.auto_trainer --preview    # Force dry-run mode
    python -m src.auto_trainer --enable     # One-time enable (doesn't save)
"""

import json
import os
import sys
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass, asdict

# Add parent to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

CONFIG_FILE = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'auto_train_config.json')


@dataclass
class AutoTrainConfig:
    """Configuration for auto-training"""
    enabled: bool = False
    dry_run: bool = True
    project_keys: List[str] = None
    team_filter: str = ""
    schedule: str = "manual"
    lookback_days: int = 7
    min_story_points: int = 1
    statuses_to_include: List[str] = None
    issue_types_to_include: List[str] = None
    story_points_field: str = "customfield_10004"
    time_logged_field: str = "timespent"
    last_run: str = None
    last_run_tickets_added: int = 0

    def __post_init__(self):
        if self.project_keys is None:
            self.project_keys = []
        if self.statuses_to_include is None:
            self.statuses_to_include = ["Done", "Closed", "Resolved"]
        if self.issue_types_to_include is None:
            self.issue_types_to_include = ["Story", "Bug", "Task"]


@dataclass
class TrainingTicket:
    """A ticket fetched for training"""
    jira_id: str
    title: str
    description: str
    actual_story_points: int
    actual_effort_days: float
    ticket_type: str
    category: str
    completed_date: str
    status: str


@dataclass
class AutoTrainResult:
    """Result of an auto-training run"""
    success: bool
    dry_run: bool
    tickets_found: int
    tickets_added: int
    tickets_skipped: int
    errors: List[str]
    preview_data: List[dict]
    message: str


def load_config() -> AutoTrainConfig:
    """Load auto-train configuration"""
    if os.path.exists(CONFIG_FILE):
        try:
            with open(CONFIG_FILE, 'r') as f:
                data = json.load(f)
                # Remove _comments field if present
                data.pop('_comments', None)
                return AutoTrainConfig(**data)
        except Exception as e:
            print(f"Warning: Could not load config: {e}")
    return AutoTrainConfig()


def save_config(config: AutoTrainConfig):
    """Save auto-train configuration"""
    data = asdict(config)
    # Preserve comments
    if os.path.exists(CONFIG_FILE):
        try:
            with open(CONFIG_FILE, 'r') as f:
                existing = json.load(f)
                if '_comments' in existing:
                    data['_comments'] = existing['_comments']
        except:
            pass

    with open(CONFIG_FILE, 'w') as f:
        json.dump(data, f, indent=2)


def build_jql(config: AutoTrainConfig) -> str:
    """Build JQL query to fetch completed tickets"""
    parts = []

    # Project filter
    if config.project_keys:
        projects = ', '.join(config.project_keys)
        parts.append(f"project in ({projects})")

    # Status filter
    if config.statuses_to_include:
        statuses = ', '.join(f'"{s}"' for s in config.statuses_to_include)
        parts.append(f"status in ({statuses})")

    # Issue type filter
    if config.issue_types_to_include:
        types = ', '.join(f'"{t}"' for t in config.issue_types_to_include)
        parts.append(f"issuetype in ({types})")

    # Date filter - resolved in last N days
    parts.append(f"resolved >= -{config.lookback_days}d")

    # Must have story points
    parts.append(f"{config.story_points_field} is not EMPTY")

    # Team/component filter
    if config.team_filter:
        parts.append(f'component = "{config.team_filter}"')

    # Order by resolved date
    jql = " AND ".join(parts) + " ORDER BY resolved DESC"

    return jql


def categorize_ticket(ticket) -> str:
    """Determine category from ticket labels/components"""
    labels = ticket.labels or []
    components = ticket.components or []
    description = (ticket.description or "").lower()

    # Check labels and components
    all_tags = [l.lower() for l in labels] + [c.lower() for c in components]

    if any('api' in t or 'rest' in t or 'service' in t for t in all_tags):
        return 'api_integration'
    if any('ui' in t or 'frontend' in t or 'react' in t for t in all_tags):
        return 'ui_frontend'
    if any('db' in t or 'database' in t or 'migration' in t for t in all_tags):
        return 'database'
    if any('test' in t or 'qa' in t or 'automation' in t for t in all_tags):
        return 'testing'
    if any('infra' in t or 'devops' in t or 'deploy' in t for t in all_tags):
        return 'infrastructure'
    if any('config' in t or 'feature flag' in t for t in all_tags):
        return 'configuration'

    # Check description keywords
    if 'api' in description or 'endpoint' in description or 'rest' in description:
        return 'api_integration'
    if 'ui' in description or 'screen' in description or 'component' in description:
        return 'ui_frontend'
    if 'database' in description or 'query' in description or 'migration' in description:
        return 'database'

    return 'backend_logic'  # Default


def extract_effort_days(ticket, config: AutoTrainConfig) -> float:
    """Extract actual effort from ticket (time logged or estimate from SP)"""
    raw_data = ticket.raw_data or {}
    fields = raw_data.get('fields', {})

    # Try to get time spent (in seconds)
    time_spent = fields.get(config.time_logged_field) or fields.get('timespent')
    if time_spent and time_spent > 0:
        # Convert seconds to days (8 hour workday)
        return round(time_spent / (8 * 60 * 60), 1)

    # Fall back to story points -> days estimate
    story_points = ticket.story_points or 0
    if story_points > 0:
        # Rough conversion: 1 SP ≈ 0.5-1 day
        return round(story_points * 0.75, 1)

    return 1.0  # Default


def run_auto_training(force_preview: bool = False, force_enable: bool = False) -> AutoTrainResult:
    """
    Main auto-training function

    Args:
        force_preview: If True, runs in dry-run mode regardless of config
        force_enable: If True, runs even if disabled (for one-time manual runs)

    Returns:
        AutoTrainResult with details of what happened
    """
    config = load_config()
    errors = []
    preview_data = []

    # Check if enabled
    if not config.enabled and not force_enable:
        return AutoTrainResult(
            success=False,
            dry_run=True,
            tickets_found=0,
            tickets_added=0,
            tickets_skipped=0,
            errors=["Auto-training is DISABLED. Set 'enabled: true' in auto_train_config.json or use --enable flag"],
            preview_data=[],
            message="Auto-training is disabled. Edit auto_train_config.json to enable."
        )

    # Check if project keys configured
    if not config.project_keys:
        return AutoTrainResult(
            success=False,
            dry_run=True,
            tickets_found=0,
            tickets_added=0,
            tickets_skipped=0,
            errors=["No project keys configured. Add project keys to auto_train_config.json"],
            preview_data=[],
            message="No project keys configured."
        )

    dry_run = config.dry_run or force_preview

    print(f"\n{'='*60}")
    print(f"🤖 AUTO-TRAINING {'(DRY RUN)' if dry_run else ''}")
    print(f"{'='*60}")
    print(f"Projects: {', '.join(config.project_keys)}")
    print(f"Lookback: {config.lookback_days} days")
    print(f"Statuses: {', '.join(config.statuses_to_include)}")

    # Build JQL
    jql = build_jql(config)
    print(f"\nJQL Query:\n  {jql}\n")

    # Import JIRA client
    try:
        from src.jira_client import JiraClient, JiraClientError
    except ImportError:
        from jira_client import JiraClient, JiraClientError

    # Fetch tickets from JIRA
    try:
        client = JiraClient()
        print("Fetching tickets from JIRA...")
        tickets = client.search_tickets(jql, max_results=100)
        print(f"Found {len(tickets)} completed tickets\n")
    except JiraClientError as e:
        return AutoTrainResult(
            success=False,
            dry_run=dry_run,
            tickets_found=0,
            tickets_added=0,
            tickets_skipped=0,
            errors=[f"JIRA error: {str(e)}"],
            preview_data=[],
            message=f"Failed to fetch from JIRA: {str(e)}"
        )

    # Process tickets
    training_tickets = []
    skipped = 0

    for ticket in tickets:
        # Get story points
        story_points = ticket.story_points
        if not story_points or story_points < config.min_story_points:
            skipped += 1
            continue

        # Get resolved date
        raw_data = ticket.raw_data or {}
        fields = raw_data.get('fields', {})
        resolved_date = fields.get('resolutiondate', '')
        if resolved_date:
            resolved_date = resolved_date[:10]  # Just the date part
        else:
            resolved_date = datetime.now().strftime('%Y-%m-%d')

        # Create training ticket
        training_ticket = TrainingTicket(
            jira_id=ticket.key,
            title=ticket.summary,
            description=ticket.description or "",
            actual_story_points=int(story_points),
            actual_effort_days=extract_effort_days(ticket, config),
            ticket_type=ticket.issue_type.lower(),
            category=categorize_ticket(ticket),
            completed_date=resolved_date,
            status=ticket.status
        )

        training_tickets.append(training_ticket)
        preview_data.append(asdict(training_ticket))

        # Print preview
        print(f"  ✓ {ticket.key}: {ticket.summary[:50]}...")
        print(f"    SP: {story_points} | Days: {training_ticket.actual_effort_days} | Category: {training_ticket.category}")

    print(f"\n{'='*60}")
    print(f"Summary: {len(training_tickets)} tickets to add, {skipped} skipped")
    print(f"{'='*60}")

    # If dry run, don't save
    if dry_run:
        print("\n⚠️  DRY RUN - No data saved. Set 'dry_run: false' to save.\n")
        return AutoTrainResult(
            success=True,
            dry_run=True,
            tickets_found=len(tickets),
            tickets_added=0,
            tickets_skipped=skipped,
            errors=errors,
            preview_data=preview_data,
            message=f"DRY RUN: Would add {len(training_tickets)} tickets to calibration data."
        )

    # Save to calibration data
    try:
        from src.calibration import get_calibration_manager, HistoricalTicket
    except ImportError:
        from calibration import get_calibration_manager, HistoricalTicket

    manager = get_calibration_manager()
    added = 0

    for tt in training_tickets:
        # Check if already exists
        existing_ids = [t.jira_id for t in manager.historical_data]
        if tt.jira_id in existing_ids:
            print(f"  ⏭️  {tt.jira_id} already exists, skipping")
            skipped += 1
            continue

        # Add to calibration
        manager.add_historical_ticket(HistoricalTicket(
            jira_id=tt.jira_id,
            title=tt.title,
            description=tt.description[:1000],  # Truncate long descriptions
            actual_story_points=tt.actual_story_points,
            actual_effort_days=tt.actual_effort_days,
            ticket_type=tt.ticket_type,
            category=tt.category,
            completed_date=tt.completed_date,
            notes=f"Auto-imported on {datetime.now().strftime('%Y-%m-%d')}"
        ))
        added += 1
        print(f"  ✅ Added {tt.jira_id}")

    # Update config with last run info
    config.last_run = datetime.now().isoformat()
    config.last_run_tickets_added = added
    save_config(config)

    print(f"\n✅ Auto-training complete! Added {added} tickets to calibration data.\n")

    return AutoTrainResult(
        success=True,
        dry_run=False,
        tickets_found=len(tickets),
        tickets_added=added,
        tickets_skipped=skipped,
        errors=errors,
        preview_data=preview_data,
        message=f"Successfully added {added} tickets to calibration data."
    )


def get_status() -> dict:
    """Get current auto-training status"""
    config = load_config()

    # Count existing calibration data
    try:
        from src.calibration import get_calibration_manager
    except ImportError:
        try:
            from calibration import get_calibration_manager
        except:
            get_calibration_manager = lambda: type('obj', (object,), {'historical_data': []})()

    manager = get_calibration_manager()

    return {
        "enabled": config.enabled,
        "dry_run": config.dry_run,
        "schedule": config.schedule,
        "project_keys": config.project_keys,
        "lookback_days": config.lookback_days,
        "last_run": config.last_run,
        "last_run_tickets_added": config.last_run_tickets_added,
        "total_calibration_tickets": len(manager.historical_data)
    }


# CLI interface
if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Auto-training for Complexity Estimator")
    parser.add_argument('--preview', action='store_true', help='Force dry-run mode')
    parser.add_argument('--enable', action='store_true', help='Run even if disabled (one-time)')
    parser.add_argument('--status', action='store_true', help='Show current status')

    args = parser.parse_args()

    if args.status:
        status = get_status()
        print("\n📊 Auto-Training Status")
        print("=" * 40)
        for key, value in status.items():
            print(f"  {key}: {value}")
        print()
    else:
        result = run_auto_training(
            force_preview=args.preview,
            force_enable=args.enable
        )

        if not result.success:
            print(f"\n❌ {result.message}")
            for err in result.errors:
                print(f"   - {err}")

