#!/usr/bin/env python3
"""
BUSLA Complexity Estimator - Command Line Interface
Estimate complexity and story points from JIRA ticket descriptions
"""

import argparse
import sys
import json
from pathlib import Path

# Add src to path for imports
sys.path.insert(0, str(Path(__file__).parent))

from src.estimator import estimate_complexity
from src.report_generator import generate_report, ReportGenerator

# Try to import JIRA client (optional)
JIRA_AVAILABLE = False
try:
    from src.jira_client import JiraClient, JiraClientError, JiraConfig
    config = JiraConfig.from_file()
    if config.base_url:
        JIRA_AVAILABLE = True
except Exception:
    pass


def main():
    parser = argparse.ArgumentParser(
        description="BUSLA Complexity Estimator - Estimate story points from JIRA descriptions",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Estimate from inline text
  python cli.py --title "Add new API endpoint" --description "Create a REST API endpoint for user authentication"

  # Fetch from JIRA and estimate (requires jira_config.json)
  python cli.py --jira TREX-1234

  # Fetch multiple JIRA tickets
  python cli.py --jira TREX-1234 TREX-1235 TREX-1236

  # Estimate from file
  python cli.py --file jira_ticket.txt

  # Output as markdown
  python cli.py --title "Feature" --description "..." --format markdown

  # Batch process multiple tickets
  python cli.py --batch tickets.json --output results.csv

Complexity Levels:
  L (Low)    - Less than 3 person-days
  M (Medium) - 3 to 5 person-days
  H (High)   - 6+ person-days
        """
    )

    # Input options
    input_group = parser.add_argument_group("Input Options")
    input_group.add_argument(
        "-t", "--title",
        help="JIRA ticket title"
    )
    input_group.add_argument(
        "-d", "--description",
        help="JIRA ticket description"
    )
    input_group.add_argument(
        "-j", "--jira",
        nargs='+',
        metavar='TICKET_ID',
        help="Fetch ticket(s) from JIRA by ID (e.g., TREX-1234)"
    )
    input_group.add_argument(
        "-f", "--file",
        help="Read description from a text file"
    )
    input_group.add_argument(
        "-b", "--batch",
        help="Batch process from JSON file containing array of {title, description}"
    )
    input_group.add_argument(
        "-i", "--interactive",
        action="store_true",
        help="Interactive mode - enter description manually"
    )

    # Output options
    output_group = parser.add_argument_group("Output Options")
    output_group.add_argument(
        "--format",
        choices=["console", "markdown", "json", "csv"],
        default="console",
        help="Output format (default: console)"
    )
    output_group.add_argument(
        "-o", "--output",
        help="Write output to file"
    )
    output_group.add_argument(
        "-q", "--quiet",
        action="store_true",
        help="Only output the story points number"
    )
    output_group.add_argument(
        "-v", "--verbose",
        action="store_true",
        help="Show detailed analysis information"
    )

    args = parser.parse_args()

    # Handle different input modes
    if args.interactive:
        run_interactive_mode(args)
    elif args.jira:
        run_jira_mode(args)
    elif args.batch:
        run_batch_mode(args)
    elif args.file:
        run_file_mode(args)
    elif args.description or args.title:
        run_single_mode(args)
    else:
        # No input provided, show help
        parser.print_help()
        sys.exit(1)


def run_single_mode(args):
    """Process a single JIRA ticket"""
    title = args.title or ""
    description = args.description or ""

    if not description and not title:
        print("Error: Please provide at least a title or description")
        sys.exit(1)

    result = estimate_complexity(description, title)

    if args.quiet:
        print(result.recommended_story_points)
    else:
        report = generate_report(result, args.format)

        if args.output:
            with open(args.output, 'w', encoding='utf-8') as f:
                f.write(report)
            print(f"Report saved to {args.output}")
        else:
            print(report)


def run_jira_mode(args):
    """Fetch ticket(s) from JIRA and estimate complexity"""
    if not JIRA_AVAILABLE:
        print("Error: JIRA integration not configured.")
        print("Please create jira_config.json from jira_config.json.example")
        print("\nYou can also set environment variables:")
        print("  JIRA_BASE_URL=https://jira.yourcompany.com")
        print("  JIRA_USERNAME=your.email@company.com")
        print("  JIRA_API_TOKEN=your-api-token")
        sys.exit(1)

    try:
        client = JiraClient()
    except JiraClientError as e:
        print(f"Error connecting to JIRA: {e}")
        sys.exit(1)

    ticket_ids = args.jira
    results = []
    generator = ReportGenerator()

    print("=" * 70)
    print("BUSLA Complexity Estimator - JIRA Mode")
    print("=" * 70)
    print()

    for i, ticket_id in enumerate(ticket_ids, 1):
        try:
            print(f"[{i}/{len(ticket_ids)}] Fetching {ticket_id}...", end=" ", flush=True)
            ticket = client.get_ticket(ticket_id)
            print(f"✓ {ticket.summary[:50]}..." if len(ticket.summary) > 50 else f"✓ {ticket.summary}")

            # Estimate complexity
            result = estimate_complexity(ticket.description, ticket.full_title)
            results.append({
                'ticket': ticket,
                'result': result
            })

            if not args.quiet:
                existing_sp = f" (existing: {ticket.story_points})" if ticket.story_points else ""
                print(f"    → {result.recommended_story_points} SP{existing_sp} | "
                      f"{result.tshirt_size.name} | "
                      f"{result.overall_complexity.value} complexity")

        except JiraClientError as e:
            print(f"✗ Error: {e}")
            continue

    print()

    if not results:
        print("No tickets were successfully processed.")
        sys.exit(1)

    # Generate summary
    if len(results) > 1 and not args.quiet:
        print("=" * 70)
        print("SUMMARY")
        print("=" * 70)

        total_effort = sum(r['result'].total_effort_days for r in results)
        total_sp = sum(r['result'].recommended_story_points for r in results)
        total_existing_sp = sum(r['ticket'].story_points or 0 for r in results)

        print(f"Total Tickets:       {len(results)}")
        print(f"Total Effort:        {total_effort:.1f} person-days")
        print(f"Total Story Points:  {total_sp} (estimated)")

        if total_existing_sp > 0:
            diff = total_sp - total_existing_sp
            diff_str = f"+{diff}" if diff > 0 else str(diff)
            print(f"Existing SP Total:   {total_existing_sp} ({diff_str} difference)")

        print()
        print("Breakdown by ticket:")
        print("-" * 70)
        for r in results:
            existing = f" [was: {r['ticket'].story_points}]" if r['ticket'].story_points else ""
            print(f"  {r['ticket'].key}: {r['result'].recommended_story_points} SP{existing} "
                  f"({r['result'].total_effort_days:.1f} days)")

    # Handle output options
    if args.output:
        if args.format == "csv" or args.output.endswith('.csv'):
            output_lines = [generator.get_csv_header()]
            for r in results:
                output_lines.append(generator.generate_csv_row(r['result']))
            output = "\n".join(output_lines)
        elif args.format == "json":
            output_data = []
            for r in results:
                report = generator.generate_json_report(r['result'])
                report['jira'] = {
                    'key': r['ticket'].key,
                    'existing_story_points': r['ticket'].story_points,
                    'status': r['ticket'].status,
                    'type': r['ticket'].issue_type
                }
                output_data.append(report)
            output = json.dumps(output_data, indent=2)
        else:
            output_parts = []
            for r in results:
                output_parts.append(generate_report(r['result'], args.format))
            output = "\n\n".join(output_parts)

        with open(args.output, 'w', encoding='utf-8') as f:
            f.write(output)
        print(f"\nResults saved to {args.output}")


def run_file_mode(args):
    """Process description from a file"""
    file_path = Path(args.file)

    if not file_path.exists():
        print(f"Error: File not found: {args.file}")
        sys.exit(1)

    with open(file_path, 'r', encoding='utf-8') as f:
        content = f.read()

    # Try to parse as JSON first
    try:
        data = json.loads(content)
        if isinstance(data, dict):
            title = data.get('title', data.get('summary', ''))
            description = data.get('description', data.get('body', ''))
        else:
            title = args.title or file_path.stem
            description = content
    except json.JSONDecodeError:
        title = args.title or file_path.stem
        description = content

    result = estimate_complexity(description, title)

    if args.quiet:
        print(result.recommended_story_points)
    else:
        report = generate_report(result, args.format)

        if args.output:
            with open(args.output, 'w', encoding='utf-8') as f:
                f.write(report)
            print(f"Report saved to {args.output}")
        else:
            print(report)


def run_batch_mode(args):
    """Process multiple tickets from a JSON file"""
    batch_file = Path(args.batch)

    if not batch_file.exists():
        print(f"Error: Batch file not found: {args.batch}")
        sys.exit(1)

    with open(batch_file, 'r', encoding='utf-8') as f:
        tickets = json.load(f)

    if not isinstance(tickets, list):
        print("Error: Batch file must contain a JSON array of tickets")
        sys.exit(1)

    results = []
    generator = ReportGenerator()

    for i, ticket in enumerate(tickets, 1):
        title = ticket.get('title', ticket.get('summary', f'Ticket {i}'))
        description = ticket.get('description', ticket.get('body', ''))

        result = estimate_complexity(description, title)
        results.append(result)

        if not args.quiet:
            print(f"[{i}/{len(tickets)}] {title}: {result.recommended_story_points} SP ({result.tshirt_size.name})")

    # Generate output
    if args.format == "csv" or (args.output and args.output.endswith('.csv')):
        output_lines = [generator.get_csv_header()]
        for result in results:
            output_lines.append(generator.generate_csv_row(result))
        output = "\n".join(output_lines)
    elif args.format == "json":
        output = json.dumps([generator.generate_json_report(r) for r in results], indent=2)
    else:
        output_parts = []
        for result in results:
            output_parts.append(generate_report(result, args.format))
        output = "\n\n".join(output_parts)

    if args.output:
        with open(args.output, 'w', encoding='utf-8') as f:
            f.write(output)
        print(f"\nResults saved to {args.output}")
    elif not args.quiet:
        print("\n" + "=" * 70)
        print("BATCH SUMMARY")
        print("=" * 70)
        total_effort = sum(r.total_effort_days for r in results)
        total_sp = sum(r.recommended_story_points for r in results)
        print(f"Total Tickets:     {len(results)}")
        print(f"Total Effort:      {total_effort:.1f} person-days")
        print(f"Total Story Points: {total_sp}")
        print(f"Average per Ticket: {total_effort/len(results):.1f} days / {total_sp/len(results):.1f} SP")


def run_interactive_mode(args):
    """Run in interactive mode"""
    print("=" * 60)
    print("BUSLA Complexity Estimator - Interactive Mode")
    print("=" * 60)
    print()

    while True:
        print("-" * 60)
        title = input("Enter JIRA title (or 'quit' to exit): ").strip()

        if title.lower() in ['quit', 'exit', 'q']:
            print("Goodbye!")
            break

        print("Enter description (press Enter twice to finish):")
        lines = []
        while True:
            line = input()
            if line == "":
                if lines and lines[-1] == "":
                    break
                lines.append(line)
            else:
                lines.append(line)

        description = "\n".join(lines[:-1])  # Remove last empty line

        if not description and not title:
            print("No input provided, please try again.")
            continue

        result = estimate_complexity(description, title)

        print()
        report = generate_report(result, args.format)
        print(report)
        print()


if __name__ == "__main__":
    main()

