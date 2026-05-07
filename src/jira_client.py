#!/usr/bin/env python3
"""
JIRA API Client for fetching ticket details
Supports both JIRA Cloud and JIRA Server/Data Center
"""

import json
import os
import base64
from urllib.request import Request, urlopen
from urllib.error import URLError, HTTPError
from dataclasses import dataclass
from typing import Optional, Dict, Any
from enum import Enum


class JiraAuthType(Enum):
    """Authentication types for JIRA"""
    BASIC = "basic"           # Username + Password/API Token
    BEARER = "bearer"         # Personal Access Token (PAT)
    NO_AUTH = "none"          # No authentication (for public projects)


@dataclass
class JiraConfig:
    """JIRA connection configuration"""
    base_url: str                          # e.g., https://jira.emirates.com or https://company.atlassian.net
    auth_type: JiraAuthType = JiraAuthType.BASIC
    username: Optional[str] = None         # Email for Cloud, username for Server
    api_token: Optional[str] = None        # API Token for Cloud, Password for Server
    personal_access_token: Optional[str] = None  # PAT for Server/Data Center
    verify_ssl: bool = True

    @classmethod
    def from_env(cls) -> 'JiraConfig':
        """Load configuration from environment variables"""
        base_url = os.environ.get('JIRA_BASE_URL', '')
        auth_type_str = os.environ.get('JIRA_AUTH_TYPE', 'basic').lower()

        auth_type = JiraAuthType.BASIC
        if auth_type_str == 'bearer':
            auth_type = JiraAuthType.BEARER
        elif auth_type_str == 'none':
            auth_type = JiraAuthType.NO_AUTH

        return cls(
            base_url=base_url,
            auth_type=auth_type,
            username=os.environ.get('JIRA_USERNAME', ''),
            api_token=os.environ.get('JIRA_API_TOKEN', ''),
            personal_access_token=os.environ.get('JIRA_PAT', ''),
            verify_ssl=os.environ.get('JIRA_VERIFY_SSL', 'true').lower() == 'true'
        )

    @classmethod
    def from_file(cls, config_path: str = None) -> 'JiraConfig':
        """Load configuration from a JSON file"""
        if config_path is None:
            # Look for config in standard locations
            possible_paths = [
                os.path.join(os.path.dirname(os.path.dirname(__file__)), 'jira_config.json'),
                os.path.expanduser('~/.jira_config.json'),
                '/etc/complexity-estimator/jira_config.json'
            ]
            for path in possible_paths:
                if os.path.exists(path):
                    config_path = path
                    break

        if config_path and os.path.exists(config_path):
            with open(config_path, 'r') as f:
                data = json.load(f)
                auth_type_str = data.get('auth_type', 'basic').lower()
                auth_type = JiraAuthType.BASIC
                if auth_type_str == 'bearer':
                    auth_type = JiraAuthType.BEARER
                elif auth_type_str == 'none':
                    auth_type = JiraAuthType.NO_AUTH

                return cls(
                    base_url=data.get('base_url', ''),
                    auth_type=auth_type,
                    username=data.get('username', ''),
                    api_token=data.get('api_token', ''),
                    personal_access_token=data.get('personal_access_token', ''),
                    verify_ssl=data.get('verify_ssl', True)
                )

        # Fall back to environment variables
        return cls.from_env()


@dataclass
class JiraTicket:
    """Represents a JIRA ticket"""
    key: str                    # e.g., TREX-1234
    summary: str                # Title
    description: str            # Description
    issue_type: str             # Bug, Story, Task, etc.
    status: str                 # To Do, In Progress, Done, etc.
    priority: Optional[str] = None
    assignee: Optional[str] = None
    reporter: Optional[str] = None
    labels: Optional[list] = None
    components: Optional[list] = None
    epic_link: Optional[str] = None
    story_points: Optional[float] = None
    sprint: Optional[str] = None  # Sprint name (parsed)
    raw_data: Optional[Dict[str, Any]] = None

    @property
    def full_title(self) -> str:
        """Return key + summary as full title"""
        return f"{self.key}: {self.summary}"


class JiraClientError(Exception):
    """Custom exception for JIRA client errors"""
    pass


class JiraClient:
    """Client for interacting with JIRA REST API"""

    def __init__(self, config: JiraConfig = None):
        """Initialize JIRA client with configuration"""
        self.config = config or JiraConfig.from_file()
        self._validate_config()

    def _validate_config(self):
        """Validate the configuration"""
        if not self.config.base_url:
            raise JiraClientError(
                "JIRA base URL not configured. Please set JIRA_BASE_URL environment variable "
                "or create a jira_config.json file."
            )

        # Remove trailing slash from base URL
        self.config.base_url = self.config.base_url.rstrip('/')

    def _get_auth_header(self) -> Dict[str, str]:
        """Get authentication header based on auth type"""
        headers = {
            'Accept': 'application/json',
            'Content-Type': 'application/json'
        }

        if self.config.auth_type == JiraAuthType.BASIC:
            if self.config.username and self.config.api_token:
                credentials = f"{self.config.username}:{self.config.api_token}"
                encoded = base64.b64encode(credentials.encode()).decode()
                headers['Authorization'] = f'Basic {encoded}'
        elif self.config.auth_type == JiraAuthType.BEARER:
            if self.config.personal_access_token:
                headers['Authorization'] = f'Bearer {self.config.personal_access_token}'

        return headers

    def _make_request(self, endpoint: str, timeout: int = 60) -> Dict[str, Any]:
        """Make a request to the JIRA API"""
        url = f"{self.config.base_url}{endpoint}"
        headers = self._get_auth_header()

        try:
            request = Request(url, headers=headers)

            # Handle SSL verification
            import ssl
            context = ssl.create_default_context()
            if not self.config.verify_ssl:
                context.check_hostname = False
                context.verify_mode = ssl.CERT_NONE

            with urlopen(request, context=context, timeout=timeout) as response:
                return json.loads(response.read().decode('utf-8'))

        except HTTPError as e:
            if e.code == 401:
                raise JiraClientError(
                    "Authentication failed. Please check your JIRA credentials."
                )
            elif e.code == 403:
                raise JiraClientError(
                    "Access forbidden. You may not have permission to view this issue."
                )
            elif e.code == 404:
                raise JiraClientError(
                    f"Issue not found. Please check the JIRA ID."
                )
            else:
                raise JiraClientError(f"JIRA API error: {e.code} - {e.reason}")
        except URLError as e:
            raise JiraClientError(f"Failed to connect to JIRA: {e.reason}")
        except Exception as e:
            raise JiraClientError(f"Unexpected error: {str(e)}")

    def get_ticket(self, ticket_id: str) -> JiraTicket:
        """
        Fetch a JIRA ticket by its ID

        Args:
            ticket_id: JIRA issue key (e.g., TREX-1234)

        Returns:
            JiraTicket object with ticket details
        """
        # Normalize ticket ID (uppercase, trim whitespace)
        ticket_id = ticket_id.strip().upper()

        # Validate ticket ID format
        if not self._is_valid_ticket_id(ticket_id):
            raise JiraClientError(
                f"Invalid JIRA ticket ID format: {ticket_id}. "
                "Expected format: PROJECT-NUMBER (e.g., TREX-1234)"
            )

        # Fetch issue from JIRA API
        endpoint = f"/rest/api/2/issue/{ticket_id}"
        data = self._make_request(endpoint)

        return self._parse_ticket(data)

    def _is_valid_ticket_id(self, ticket_id: str) -> bool:
        """Validate JIRA ticket ID format"""
        import re
        # Pattern: PROJECT-NUMBER (e.g., TREX-1234, ABC-1)
        pattern = r'^[A-Z][A-Z0-9]+-\d+$'
        return bool(re.match(pattern, ticket_id))

    def _parse_ticket(self, data: Dict[str, Any]) -> JiraTicket:
        """Parse JIRA API response into JiraTicket object"""
        fields = data.get('fields', {})

        # Extract description (handle different formats)
        description = fields.get('description', '') or ''

        # JIRA Cloud uses Atlassian Document Format (ADF)
        if isinstance(description, dict):
            description = self._parse_adf(description)

        # Extract story points (custom field - common field names)
        story_points = None
        for field_name in ['customfield_10004', 'customfield_10002', 'customfield_10016', 'story_points']:
            if field_name in fields and fields[field_name] is not None:
                sp_value = fields[field_name]
                # Validate that story_points is actually a number, not a Sprint object or other garbage
                if isinstance(sp_value, (int, float)):
                    story_points = sp_value
                    break
                elif isinstance(sp_value, str):
                    # Check if it's a numeric string
                    try:
                        story_points = float(sp_value)
                        break
                    except ValueError:
                        # Not a number - skip this field (might be Sprint object)
                        if 'com.atlassian' in sp_value or 'Sprint@' in sp_value:
                            continue
                        pass

        # Extract labels
        labels = fields.get('labels', [])

        # Extract components
        components = [c.get('name', '') for c in fields.get('components', [])]

        # Extract epic link (custom field)
        epic_link = None
        for field_name in ['customfield_10014', 'customfield_10008', 'epic_link', 'parent']:
            if field_name in fields and fields[field_name]:
                epic_value = fields[field_name]
                if isinstance(epic_value, dict):
                    epic_link = epic_value.get('key', '')
                else:
                    epic_link = str(epic_value)
                break

        # Extract sprint (common custom field names for sprint)
        sprint = None
        for field_name in ['customfield_10020', 'customfield_10007', 'customfield_10005', 'sprint']:
            if field_name in fields and fields[field_name]:
                sprint = self._parse_sprint_field(fields[field_name])
                if sprint:
                    break

        # Extract issue type (handle different formats)
        issue_type_raw = fields.get('issuetype', {})
        issue_type = self._extract_safe_string(issue_type_raw, 'name', 'Story')

        # Extract status (handle different formats)
        status_raw = fields.get('status', {})
        status = self._extract_safe_string(status_raw, 'name', 'Unknown')

        # Extract priority
        priority_raw = fields.get('priority')
        priority = self._extract_safe_string(priority_raw, 'name', None) if priority_raw else None

        # Extract assignee
        assignee_raw = fields.get('assignee')
        assignee = self._extract_safe_string(assignee_raw, 'displayName', None) if assignee_raw else None

        # Extract reporter
        reporter_raw = fields.get('reporter')
        reporter = self._extract_safe_string(reporter_raw, 'displayName', None) if reporter_raw else None

        # Clean summary - should not contain sprint data
        summary = fields.get('summary', '')
        if isinstance(summary, str):
            import re
            if 'com.atlassian' in summary or 'Sprint@' in summary or 'greenhopper' in summary:
                # Remove the Java garbage completely using regex
                summary = re.sub(r'com\.atlassian[^\]]*\]?', '', summary)
                summary = re.sub(r'Sprint@[a-f0-9]+\[[^\]]*\]?', '', summary, flags=re.IGNORECASE)
                summary = re.sub(r'\[id=\d+[^\]]*\]?', '', summary)
                # Clean up whitespace
                summary = re.sub(r'\s+', ' ', summary).strip()

        # Clean key - ensure it's just the ticket ID
        raw_key = data.get('key', '')
        ticket_key = raw_key
        if isinstance(raw_key, str):
            import re
            # First try: clean key at the start (most common case)
            key_match = re.match(r'^([A-Z][A-Z0-9]+-\d+)', raw_key)
            if key_match:
                ticket_key = key_match.group(1)
            elif 'com.atlassian' in raw_key or 'Sprint@' in raw_key or 'greenhopper' in raw_key:
                # Key is contaminated - extract project prefix and number separately
                # Pattern: PROJECT-garbage...NUMBER (the number is at the END after garbage)
                # Example: "RESMYB-com.atlassian...6846" -> extract "RESMYB-" and "6846"

                # Get the project prefix (everything before the garbage)
                prefix_match = re.match(r'^([A-Z][A-Z0-9]*-)', raw_key)
                prefix = prefix_match.group(1) if prefix_match else ''

                # Get the ticket number (digits at the very end of the string)
                number_match = re.search(r'(\d+)\s*$', raw_key)
                number = number_match.group(1) if number_match else ''

                if prefix and number:
                    ticket_key = prefix + number
                elif prefix:
                    # If we can't find the number, just use prefix (fallback)
                    ticket_key = prefix.rstrip('-')
                else:
                    # Last resort: try to find any JIRA key pattern anywhere
                    any_key = re.search(r'([A-Z][A-Z0-9]+-\d+)', raw_key)
                    ticket_key = any_key.group(1) if any_key else raw_key

        return JiraTicket(
            key=ticket_key,
            summary=summary,
            description=description,
            issue_type=issue_type,
            status=status,
            priority=priority,
            assignee=assignee,
            reporter=reporter,
            labels=labels,
            components=components,
            epic_link=epic_link,
            story_points=story_points,
            sprint=sprint,
            raw_data=data
        )

    def _extract_safe_string(self, value, key: str, default: str) -> str:
        """
        Safely extract a string value, filtering out raw Java object strings.
        Handles dict, string, and other types.
        """
        result = default

        if isinstance(value, dict):
            result = value.get(key, default)
        elif isinstance(value, str):
            result = value
        elif value is not None:
            result = str(value)

        # Filter out raw Java object strings (Sprint, etc.)
        if result and isinstance(result, str):
            if 'com.atlassian.greenhopper' in result or 'Sprint@' in result:
                return default

        return result

    def _parse_adf(self, adf: Dict[str, Any]) -> str:
        """
        Parse Atlassian Document Format (ADF) to plain text
        Used by JIRA Cloud for rich text fields
        """
        if not isinstance(adf, dict):
            return str(adf) if adf else ''

        content = adf.get('content', [])
        return self._extract_text_from_adf(content)

    def _parse_sprint_field(self, sprint_value) -> Optional[str]:
        """
        Parse sprint field from JIRA - handles multiple formats:
        1. JIRA Server: Raw Java object string like 'com.atlassian.greenhopper.service.sprint.Sprint@...[id=...,name=Sprint 1,...]'
        2. JIRA Cloud: List of dicts with 'name' key
        3. Simple string
        """
        import re

        if not sprint_value:
            return None

        # Handle list (could be multiple sprints)
        if isinstance(sprint_value, list):
            if not sprint_value:
                return None
            # Get the first (or last active) sprint
            sprint_item = sprint_value[-1] if sprint_value else None
            if isinstance(sprint_item, dict):
                # JIRA Cloud format: [{"id": 123, "name": "Sprint 1", ...}]
                return sprint_item.get('name', '')
            elif isinstance(sprint_item, str):
                # JIRA Server format: list of raw strings
                sprint_value = sprint_item
            else:
                return None

        # Handle dict (JIRA Cloud single sprint)
        if isinstance(sprint_value, dict):
            return sprint_value.get('name', '')

        # Handle string - could be raw Java object from JIRA Server
        if isinstance(sprint_value, str):
            # Pattern to extract name from Java object string:
            # com.atlassian.greenhopper.service.sprint.Sprint@22248ef7[id=62671,rapidViewId=25400,state=FUTURE,name=Sprint Name,...]
            name_match = re.search(r'name=([^,\]]+)', sprint_value)
            if name_match:
                return name_match.group(1).strip()

            # If no pattern match, check if it's just a simple string
            if 'com.atlassian' not in sprint_value and '@' not in sprint_value:
                return sprint_value

        return None

    def _extract_text_from_adf(self, content: list) -> str:
        """Recursively extract text from ADF content"""
        result = []

        for item in content:
            if not isinstance(item, dict):
                continue

            item_type = item.get('type', '')

            if item_type == 'text':
                result.append(item.get('text', ''))
            elif item_type == 'hardBreak':
                result.append('\n')
            elif item_type == 'paragraph':
                paragraph_text = self._extract_text_from_adf(item.get('content', []))
                result.append(paragraph_text + '\n')
            elif item_type == 'heading':
                heading_text = self._extract_text_from_adf(item.get('content', []))
                result.append(heading_text + '\n')
            elif item_type == 'bulletList' or item_type == 'orderedList':
                for list_item in item.get('content', []):
                    list_text = self._extract_text_from_adf(list_item.get('content', []))
                    result.append(f"- {list_text}")
            elif item_type == 'listItem':
                list_text = self._extract_text_from_adf(item.get('content', []))
                result.append(list_text)
            elif item_type == 'codeBlock':
                code_text = self._extract_text_from_adf(item.get('content', []))
                result.append(f"\n```\n{code_text}\n```\n")
            elif item_type == 'blockquote':
                quote_text = self._extract_text_from_adf(item.get('content', []))
                result.append(f"> {quote_text}")
            elif item_type == 'table':
                # Simple table handling
                for row in item.get('content', []):
                    row_text = self._extract_text_from_adf(row.get('content', []))
                    result.append(f"| {row_text} |")
            elif 'content' in item:
                result.append(self._extract_text_from_adf(item.get('content', [])))

        return ''.join(result)

    def search_tickets(self, jql: str, max_results: int = 50) -> list:
        """
        Search for tickets using JQL

        Args:
            jql: JIRA Query Language string
            max_results: Maximum number of results to return

        Returns:
            List of JiraTicket objects
        """
        from urllib.parse import quote

        encoded_jql = quote(jql)
        # Request specific fields to ensure we get proper data (not just defaults)
        fields = "key,summary,description,issuetype,status,priority,assignee,reporter,labels,components,parent,customfield_10004,customfield_10002,customfield_10014,customfield_10008,customfield_10020,customfield_10007"
        endpoint = f"/rest/api/2/search?jql={encoded_jql}&maxResults={max_results}&fields={fields}"

        data = self._make_request(endpoint)

        tickets = []
        for issue in data.get('issues', []):
            tickets.append(self._parse_ticket(issue))

        return tickets

    def test_connection(self) -> bool:
        """Test if the JIRA connection is working"""
        try:
            endpoint = "/rest/api/2/myself"
            self._make_request(endpoint)
            return True
        except JiraClientError:
            return False

    def get_children_of_epic(self, epic_key: str) -> list:
        """
        Get all stories/tasks/bugs that belong to an Epic
        Uses JQL to find issues with Epic Link = epic_key
        """
        # Common Epic Link field names across JIRA instances
        jql_queries = [
            f'"Epic Link" = {epic_key}',
            f'parent = {epic_key}',
            f'"Parent Link" = {epic_key}',
            f'cf[10014] = {epic_key}',  # Common custom field for Epic Link
            f'cf[10008] = {epic_key}',
        ]

        for jql in jql_queries:
            try:
                tickets = self.search_tickets(jql, max_results=100)
                if tickets:
                    return tickets
            except JiraClientError:
                continue

        return []

    def get_epics_under_feature(self, feature_key: str) -> list:
        """
        Get all Epics that are children of a Feature
        Features typically have Epics linked via parent or custom fields
        """
        jql_queries = [
            f'parent = {feature_key}',
            f'"Parent Link" = {feature_key}',
            f'"Feature Link" = {feature_key}',
            f'issuetype = Epic AND parent = {feature_key}',
        ]

        for jql in jql_queries:
            try:
                tickets = self.search_tickets(jql, max_results=50)
                if tickets:
                    return [t for t in tickets if t.issue_type.lower() == 'epic']
            except JiraClientError:
                continue

        return []

    def get_features_under_initiative(self, initiative_key: str) -> list:
        """
        Get all Features that are children of an Initiative
        """
        jql_queries = [
            f'parent = {initiative_key}',
            f'"Parent Link" = {initiative_key}',
            f'"Initiative Link" = {initiative_key}',
        ]

        for jql in jql_queries:
            try:
                tickets = self.search_tickets(jql, max_results=50)
                if tickets:
                    return tickets
            except JiraClientError:
                continue

        return []

    def get_all_issues_in_hierarchy(self, ticket_key: str, ticket_type: str, progress_callback=None) -> dict:
        """
        Recursively fetch all issues in the hierarchy based on ticket type

        Args:
            ticket_key: The JIRA ticket key (e.g., WEBMOBPFM-417)
            ticket_type: 'initiative', 'feature', or 'epic'
            progress_callback: Optional callback function to report progress

        Returns:
            dict with structure:
            {
                'root': JiraTicket,
                'hierarchy': {
                    'features': [...],  # For initiative
                    'epics': [...],     # For initiative/feature
                    'stories': [...]    # All leaf-level stories
                },
                'all_stories': [...]    # Flat list of all stories for estimation
            }
        """
        import sys

        def log_progress(msg):
            """Log progress to console (flush immediately)"""
            print(msg)
            sys.stdout.flush()
            if progress_callback:
                progress_callback(msg)

        log_progress(f"\n{'='*60}")
        log_progress(f"📂 Fetching hierarchy for {ticket_key} (type: {ticket_type})")
        log_progress(f"{'='*60}")

        log_progress(f"  → Fetching root ticket: {ticket_key}...")
        root_ticket = self.get_ticket(ticket_key)
        log_progress(f"  ✓ Root: {root_ticket.summary[:50]}...")

        result = {
            'root': root_ticket,
            'hierarchy': {
                'features': [],
                'epics': [],
                'stories': []
            },
            'all_stories': [],
            'progress': []  # Track progress for UI
        }

        try:
            if ticket_type == 'initiative':
                # Initiative -> Features -> Epics -> Stories
                log_progress(f"\n  📦 Fetching features under initiative...")
                features = self.get_features_under_initiative(ticket_key)
                result['hierarchy']['features'] = features
                result['progress'].append(f"Found {len(features)} features")
                log_progress(f"  ✓ Found {len(features)} features")

                for i, feature in enumerate(features):
                    log_progress(f"\n    [{i+1}/{len(features)}] Feature: {feature.key} - {feature.summary[:40]}...")
                    try:
                        epics = self.get_epics_under_feature(feature.key)
                        result['hierarchy']['epics'].extend(epics)
                        log_progress(f"      ✓ Found {len(epics)} epics under this feature")

                        for j, epic in enumerate(epics):
                            log_progress(f"        [{j+1}/{len(epics)}] Epic: {epic.key}...")
                            try:
                                stories = self.get_children_of_epic(epic.key)
                                result['hierarchy']['stories'].extend(stories)
                                result['all_stories'].extend(stories)
                                log_progress(f"          ✓ Found {len(stories)} stories")
                            except Exception as e:
                                log_progress(f"          ⚠ Error fetching stories: {str(e)[:50]}")
                    except Exception as e:
                        log_progress(f"      ⚠ Error fetching epics: {str(e)[:50]}")

                # If no features found, try direct epics
                if not features:
                    log_progress(f"\n  📚 No features found. Trying direct epics...")
                    try:
                        epics = self.get_epics_under_feature(ticket_key)
                        result['hierarchy']['epics'].extend(epics)
                        log_progress(f"  ✓ Found {len(epics)} direct epics")

                        for j, epic in enumerate(epics):
                            log_progress(f"    [{j+1}/{len(epics)}] Epic: {epic.key}...")
                            try:
                                stories = self.get_children_of_epic(epic.key)
                                result['hierarchy']['stories'].extend(stories)
                                result['all_stories'].extend(stories)
                                log_progress(f"      ✓ Found {len(stories)} stories")
                            except Exception as e:
                                log_progress(f"      ⚠ Error: {str(e)[:50]}")
                    except Exception as e:
                        log_progress(f"  ⚠ Error fetching direct epics: {str(e)[:50]}")

                # If still no children, try direct stories
                if not result['all_stories']:
                    log_progress(f"\n  📝 No epics found. Trying direct stories...")
                    try:
                        stories = self.get_children_of_epic(ticket_key)
                        result['all_stories'].extend(stories)
                        log_progress(f"  ✓ Found {len(stories)} direct stories")
                    except Exception as e:
                        log_progress(f"  ⚠ Error: {str(e)[:50]}")

            elif ticket_type == 'feature':
                # Feature -> Epics -> Stories
                log_progress(f"\n  📚 Fetching epics under feature...")
                try:
                    epics = self.get_epics_under_feature(ticket_key)
                    result['hierarchy']['epics'] = epics
                    log_progress(f"  ✓ Found {len(epics)} epics")

                    for j, epic in enumerate(epics):
                        log_progress(f"    [{j+1}/{len(epics)}] Epic: {epic.key} - {epic.summary[:40]}...")
                        try:
                            stories = self.get_children_of_epic(epic.key)
                            result['hierarchy']['stories'].extend(stories)
                            result['all_stories'].extend(stories)
                            log_progress(f"      ✓ Found {len(stories)} stories")
                        except Exception as e:
                            log_progress(f"      ⚠ Error: {str(e)[:50]}")
                except Exception as e:
                    log_progress(f"  ⚠ Error fetching epics: {str(e)[:50]}")

                # If no epics found, try direct stories
                if not result['hierarchy']['epics']:
                    log_progress(f"\n  📝 No epics found. Trying direct stories...")
                    try:
                        stories = self.get_children_of_epic(ticket_key)
                        result['all_stories'].extend(stories)
                        log_progress(f"  ✓ Found {len(stories)} direct stories")
                    except Exception as e:
                        log_progress(f"  ⚠ Error: {str(e)[:50]}")

            elif ticket_type == 'epic':
                # Epic -> Stories
                log_progress(f"\n  📝 Fetching stories under epic...")
                try:
                    stories = self.get_children_of_epic(ticket_key)
                    result['hierarchy']['stories'] = stories
                    result['all_stories'] = stories
                    log_progress(f"  ✓ Found {len(stories)} stories")
                except Exception as e:
                    log_progress(f"  ⚠ Error: {str(e)[:50]}")

        except Exception as e:
            log_progress(f"\n  ❌ Error during hierarchy fetch: {str(e)}")

        log_progress(f"\n{'='*60}")
        log_progress(f"📊 HIERARCHY SUMMARY for {ticket_key}:")
        log_progress(f"   Features: {len(result['hierarchy']['features'])}")
        log_progress(f"   Epics: {len(result['hierarchy']['epics'])}")
        log_progress(f"   Stories: {len(result['all_stories'])}")
        log_progress(f"{'='*60}\n")

        return result


def create_sample_config():
    """Create a sample jira_config.json file"""
    sample_config = {
        "base_url": "https://jira.yourcompany.com",
        "auth_type": "basic",
        "username": "your.email@company.com",
        "api_token": "your-api-token-here",
        "personal_access_token": "",
        "verify_ssl": True,
        "_comments": {
            "base_url": "Your JIRA instance URL (Cloud: https://company.atlassian.net, Server: https://jira.company.com)",
            "auth_type": "basic (username+token), bearer (PAT), or none",
            "username": "Your email (Cloud) or username (Server)",
            "api_token": "API token from https://id.atlassian.com/manage-profile/security/api-tokens (Cloud) or password (Server)",
            "personal_access_token": "Personal Access Token for Server/Data Center (if using bearer auth)"
        }
    }

    config_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'jira_config.json')

    with open(config_path, 'w') as f:
        json.dump(sample_config, f, indent=2)

    print(f"Sample configuration created at: {config_path}")
    print("Please edit this file with your JIRA credentials.")
    return config_path


if __name__ == "__main__":
    # If run directly, create sample config or test connection
    import sys

    if len(sys.argv) > 1:
        if sys.argv[1] == '--create-config':
            create_sample_config()
        elif sys.argv[1] == '--test':
            try:
                client = JiraClient()
                if client.test_connection():
                    print("✅ JIRA connection successful!")
                else:
                    print("❌ JIRA connection failed.")
            except JiraClientError as e:
                print(f"❌ Error: {e}")
        else:
            # Assume it's a ticket ID
            try:
                client = JiraClient()
                ticket = client.get_ticket(sys.argv[1])
                print(f"Ticket: {ticket.full_title}")
                print(f"Type: {ticket.issue_type}")
                print(f"Status: {ticket.status}")
                print(f"Description:\n{ticket.description[:500]}...")
            except JiraClientError as e:
                print(f"❌ Error: {e}")
    else:
        print("Usage:")
        print("  python jira_client.py --create-config   Create sample config file")
        print("  python jira_client.py --test            Test JIRA connection")
        print("  python jira_client.py TREX-1234         Fetch ticket details")

