#!/usr/bin/env python3
"""
Simple HTTP Server for BUSLA Complexity Estimator
Uses Python's built-in http.server - no external dependencies required
"""

import http.server
import socketserver
import json
import os
import sys
import threading
import time
from urllib.parse import parse_qs, urlparse
from queue import Queue, Empty

# Add src to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from src.estimator import estimate_complexity
from src.initiative_estimator import estimate_initiative
from src.report_generator import ReportGenerator

# Runtime JIRA credentials storage (in-memory)
runtime_jira_config = {
    'base_url': '',
    'username': '',
    'password': '',
    'auth_type': 'basic',
    'connected': False
}

# Progress tracking for hierarchy fetching
progress_queues = {}  # session_id -> Queue

# JIRA client (optional - gracefully handle if not configured)
JIRA_AVAILABLE = False
jira_client = None
try:
    from src.jira_client import JiraClient, JiraClientError, JiraConfig, JiraAuthType
    JIRA_AVAILABLE = True
    # Check if config file exists
    try:
        config = JiraConfig.from_file()
        if config.base_url:
            jira_client = JiraClient(config)
            runtime_jira_config['base_url'] = config.base_url
            runtime_jira_config['connected'] = True
            print("✅ JIRA integration enabled (from config file)")
    except:
        print("ℹ️  JIRA config file not found - use /login to connect")
except Exception as e:
    print(f"ℹ️  JIRA client module not available: {e}")

PORT = 5000


def create_jira_client_from_runtime():
    """Create a JIRA client from runtime credentials"""
    global jira_client, runtime_jira_config

    if not runtime_jira_config['base_url']:
        return None

    auth_type = JiraAuthType.BASIC
    if runtime_jira_config['auth_type'] == 'bearer':
        auth_type = JiraAuthType.BEARER

    config = JiraConfig(
        base_url=runtime_jira_config['base_url'],
        auth_type=auth_type,
        username=runtime_jira_config['username'],
        api_token=runtime_jira_config['password'] if auth_type == JiraAuthType.BASIC else '',
        personal_access_token=runtime_jira_config['password'] if auth_type == JiraAuthType.BEARER else '',
        verify_ssl=True
    )

    return JiraClient(config)


class ComplexityEstimatorHandler(http.server.SimpleHTTPRequestHandler):
    """Custom HTTP handler for the complexity estimator"""

    def __init__(self, *args, **kwargs):
        # Set the directory to serve static files from
        super().__init__(*args, directory=os.path.dirname(os.path.abspath(__file__)), **kwargs)

    def do_GET(self):
        """Handle GET requests"""
        parsed_path = urlparse(self.path)
        path = parsed_path.path

        if path == '/' or path == '/index.html':
            self.serve_template('index.html')
        elif path == '/single':
            self.serve_template('single.html')
        elif path == '/initiative':
            self.serve_template('initiative.html')
        elif path == '/login':
            self.serve_template('login.html')
        elif path == '/upload':
            self.serve_template('upload.html')
        elif path.startswith('/static/'):
            # Serve static files
            file_path = path[1:]  # Remove leading /
            self.serve_file(file_path)
        else:
            super().do_GET()

    def do_POST(self):
        """Handle POST requests (API endpoints)"""
        parsed_path = urlparse(self.path)
        path = parsed_path.path

        # Read request body
        content_length = int(self.headers.get('Content-Length', 0))
        body = self.rfile.read(content_length).decode('utf-8')

        try:
            data = json.loads(body) if body else {}
        except json.JSONDecodeError:
            self.send_error_response(400, {'error': 'Invalid JSON'})
            return

        if path == '/api/estimate':
            self.handle_estimate(data)
        elif path == '/api/estimate-initiative':
            self.handle_initiative(data)
        elif path == '/api/batch-estimate':
            self.handle_batch(data)
        elif path == '/api/fetch-jira':
            self.handle_fetch_jira(data)
        elif path == '/api/estimate-jira':
            self.handle_estimate_jira(data)
        elif path == '/api/jira-status':
            self.handle_jira_status()
        elif path == '/api/jira-login':
            self.handle_jira_login(data)
        elif path == '/api/jira-logout':
            self.handle_jira_logout()
        elif path == '/api/auto-estimate':
            self.handle_auto_estimate(data)
        elif path == '/api/parse-file':
            self.handle_file_upload()
        elif path == '/api/estimate-hierarchy':
            self.handle_estimate_hierarchy(data)
        elif path == '/api/auto-train':
            self.handle_auto_train(data)
        elif path == '/api/auto-train-status':
            self.handle_auto_train_status()
        elif path == '/api/config':
            self.handle_get_config()
        else:
            self.send_error_response(404, {'error': 'Not found'})

    def handle_estimate(self, data):
        """Handle single ticket estimation"""
        title = data.get('title', '')
        description = data.get('description', '')

        if not title and not description:
            self.send_error_response(400, {'error': 'Please provide a title or description'})
            return

        result = estimate_complexity(description, title)
        generator = ReportGenerator()
        response = generator.generate_json_report(result)

        self.send_json_response(response)

    def handle_initiative(self, data):
        """Handle initiative estimation"""
        tickets = data.get('tickets', [])
        initiative_name = data.get('initiative_name', 'New Initiative')
        sprint_velocity = data.get('sprint_velocity', 40)
        team_size = data.get('team_size', 6)

        if not tickets:
            self.send_error_response(400, {'error': 'Please provide at least one ticket'})
            return

        result = estimate_initiative(
            tickets=tickets,
            initiative_name=initiative_name,
            sprint_velocity=sprint_velocity,
            team_size=team_size
        )

        self.send_json_response(self.initiative_to_dict(result))

    def handle_batch(self, data):
        """Handle batch estimation"""
        tickets = data.get('tickets', [])

        if not tickets:
            self.send_error_response(400, {'error': 'Please provide tickets'})
            return

        results = []
        generator = ReportGenerator()

        for ticket in tickets:
            title = ticket.get('title', ticket.get('summary', ''))
            description = ticket.get('description', ticket.get('body', ''))
            result = estimate_complexity(description, title)
            results.append(generator.generate_json_report(result))

        self.send_json_response({'results': results})

    def handle_fetch_jira(self, data):
        """Fetch JIRA ticket details without estimating"""
        global jira_client

        if not JIRA_AVAILABLE:
            self.send_error_response(503, {
                'error': 'JIRA client module not available',
                'message': 'Please go to /login to connect to JIRA'
            })
            return

        if jira_client is None:
            self.send_error_response(503, {
                'error': 'Not connected to JIRA',
                'message': 'Please go to /login to connect to JIRA first'
            })
            return

        jira_id = data.get('jira_id', '').strip()
        if not jira_id:
            self.send_error_response(400, {'error': 'Please provide a JIRA ID (e.g., TREX-1234)'})
            return

        try:
            ticket = jira_client.get_ticket(jira_id)
            self.send_json_response({
                'success': True,
                'ticket': {
                    'key': ticket.key,
                    'title': ticket.full_title,
                    'summary': ticket.summary,
                    'description': ticket.description,
                    'issue_type': ticket.issue_type,
                    'status': ticket.status,
                    'priority': ticket.priority,
                    'assignee': ticket.assignee,
                    'reporter': ticket.reporter,
                    'labels': ticket.labels,
                    'story_points': ticket.story_points,
                    'sprint': ticket.sprint,
                    'epic_link': ticket.epic_link
                }
            })
        except Exception as e:
            self.send_error_response(400, {'error': str(e)})

    def handle_estimate_jira(self, data):
        """Fetch JIRA ticket and estimate complexity in one call"""
        if not JIRA_AVAILABLE:
            self.send_error_response(503, {
                'error': 'JIRA integration not configured',
                'message': 'Please create jira_config.json from jira_config.json.example'
            })
            return

        jira_id = data.get('jira_id', '').strip()
        if not jira_id:
            self.send_error_response(400, {'error': 'Please provide a JIRA ID (e.g., TREX-1234)'})
            return

        try:
            # Fetch ticket from JIRA
            ticket = jira_client.get_ticket(jira_id)

            # Estimate complexity
            result = estimate_complexity(ticket.description, ticket.full_title)
            generator = ReportGenerator()
            estimation = generator.generate_json_report(result)

            # Combine ticket info with estimation
            response = {
                'success': True,
                'jira': {
                    'key': ticket.key,
                    'title': ticket.full_title,
                    'summary': ticket.summary,
                    'description': ticket.description[:1000] + ('...' if len(ticket.description) > 1000 else ''),
                    'issue_type': ticket.issue_type,
                    'status': ticket.status,
                    'priority': ticket.priority,
                    'existing_story_points': ticket.story_points,
                    'labels': ticket.labels,
                    'components': ticket.components
                },
                'estimation': estimation
            }

            self.send_json_response(response)
        except Exception as e:
            self.send_error_response(400, {'error': str(e)})

    def handle_jira_status(self):
        """Check JIRA integration status"""
        global jira_client, runtime_jira_config

        if jira_client is not None:
            try:
                connected = jira_client.test_connection()
                self.send_json_response({
                    'available': True,
                    'connected': connected,
                    'base_url': jira_client.config.base_url,
                    'username': runtime_jira_config.get('username', '')
                })
            except Exception as e:
                self.send_json_response({
                    'available': True,
                    'connected': False,
                    'base_url': runtime_jira_config.get('base_url', ''),
                    'error': str(e)
                })
        elif JIRA_AVAILABLE:
            self.send_json_response({
                'available': True,
                'connected': False,
                'message': 'JIRA client available but not connected. Go to /login to connect.'
            })
        else:
            self.send_json_response({
                'available': False,
                'connected': False,
                'message': 'JIRA client module not available'
            })

    def handle_jira_login(self, data):
        """Handle JIRA login - store credentials and test connection"""
        global jira_client, runtime_jira_config, JIRA_AVAILABLE

        if not JIRA_AVAILABLE:
            self.send_error_response(503, {
                'error': 'JIRA client module not available',
                'message': 'The jira_client.py module could not be loaded'
            })
            return

        base_url = data.get('base_url', '').strip().rstrip('/')
        username = data.get('username', '').strip()
        password = data.get('password', '')
        auth_type = data.get('auth_type', 'basic')
        test_only = data.get('test_only', False)

        if not base_url:
            self.send_error_response(400, {'error': 'Please provide JIRA URL'})
            return

        if not username or not password:
            self.send_error_response(400, {'error': 'Please provide username and password'})
            return

        # Create temporary config to test
        try:
            jira_auth_type = JiraAuthType.BASIC
            if auth_type == 'bearer':
                jira_auth_type = JiraAuthType.BEARER

            test_config = JiraConfig(
                base_url=base_url,
                auth_type=jira_auth_type,
                username=username,
                api_token=password if jira_auth_type == JiraAuthType.BASIC else '',
                personal_access_token=password if jira_auth_type == JiraAuthType.BEARER else '',
                verify_ssl=True
            )

            test_client = JiraClient(test_config)
            connected = test_client.test_connection()

            if connected:
                if not test_only:
                    # Save to runtime config
                    runtime_jira_config['base_url'] = base_url
                    runtime_jira_config['username'] = username
                    runtime_jira_config['password'] = password
                    runtime_jira_config['auth_type'] = auth_type
                    runtime_jira_config['connected'] = True

                    # Update global client
                    jira_client = test_client

                    print(f"✅ JIRA connected: {username} @ {base_url}")

                self.send_json_response({
                    'success': True,
                    'message': 'Connected successfully',
                    'user': username,
                    'base_url': base_url
                })
            else:
                self.send_error_response(401, {
                    'success': False,
                    'error': 'Authentication failed. Please check your credentials.'
                })

        except JiraClientError as e:
            self.send_error_response(401, {
                'success': False,
                'error': str(e)
            })
        except Exception as e:
            self.send_error_response(500, {
                'success': False,
                'error': f'Connection error: {str(e)}'
            })

    def handle_jira_logout(self):
        """Clear JIRA credentials"""
        global jira_client, runtime_jira_config

        runtime_jira_config = {
            'base_url': '',
            'username': '',
            'password': '',
            'auth_type': 'basic',
            'connected': False
        }
        jira_client = None

        self.send_json_response({
            'success': True,
            'message': 'Logged out from JIRA'
        })

    def handle_auto_estimate(self, data):
        """Auto-detect ticket type, break down if needed, and estimate"""
        title = data.get('title', '')
        description = data.get('description', '')
        ticket_type = data.get('ticket_type', 'auto')  # User-selected type

        if not title and not description:
            self.send_error_response(400, {'error': 'Please provide a title or description'})
            return

        try:
            from src.initiative_breakdown import auto_estimate_initiative
            result = auto_estimate_initiative(title, description, ticket_type)
            self.send_json_response(result)
        except Exception as e:
            self.send_error_response(500, {'error': f'Estimation failed: {str(e)}'})

    def handle_file_upload(self):
        """Handle file upload and parse document"""
        import cgi
        import tempfile
        import os as os_module

        content_type = self.headers.get('Content-Type', '')

        if 'multipart/form-data' not in content_type:
            self.send_error_response(400, {'error': 'Expected multipart/form-data'})
            return

        try:
            # Parse the multipart form data
            form = cgi.FieldStorage(
                fp=self.rfile,
                headers=self.headers,
                environ={
                    'REQUEST_METHOD': 'POST',
                    'CONTENT_TYPE': content_type,
                }
            )

            if 'file' not in form:
                self.send_error_response(400, {'error': 'No file uploaded'})
                return

            file_item = form['file']
            if not file_item.filename:
                self.send_error_response(400, {'error': 'No file selected'})
                return

            # Save to temp file
            ext = os_module.path.splitext(file_item.filename)[1].lower()

            with tempfile.NamedTemporaryFile(delete=False, suffix=ext) as tmp:
                tmp.write(file_item.file.read())
                tmp_path = tmp.name

            try:
                from src.document_parser import parse_uploaded_file
                result = parse_uploaded_file(tmp_path)
                self.send_json_response(result)
            finally:
                # Clean up temp file
                try:
                    os_module.unlink(tmp_path)
                except:
                    pass

        except Exception as e:
            self.send_error_response(500, {'error': f'File parsing failed: {str(e)}'})

    def handle_estimate_hierarchy(self, data):
        """
        Fetch JIRA hierarchy (Initiative -> Features -> Epics -> Stories)
        and estimate all stories
        """
        global jira_client

        if jira_client is None:
            self.send_error_response(503, {
                'error': 'Not connected to JIRA',
                'message': 'Please go to /login to connect to JIRA first'
            })
            return

        jira_id = data.get('jira_id', '').strip().upper()
        ticket_type = data.get('ticket_type', 'epic')  # initiative, feature, or epic

        if not jira_id:
            self.send_error_response(400, {'error': 'Please provide a JIRA ID'})
            return

        if ticket_type not in ['initiative', 'feature', 'epic']:
            self.send_error_response(400, {'error': 'Ticket type must be initiative, feature, or epic'})
            return

        try:
            # First, fetch the root ticket to validate type
            root_ticket = jira_client.get_ticket(jira_id)
            actual_type = root_ticket.issue_type.lower()

            # Type mismatch warning
            type_mismatch = False
            mismatch_warning = None

            # Map JIRA issue types to our categories
            story_types = ['story', 'bug', 'task', 'sub-task', 'subtask', 'technical task']
            epic_types = ['epic']
            feature_types = ['feature']
            initiative_types = ['initiative']

            if ticket_type == 'initiative' and actual_type not in initiative_types:
                type_mismatch = True
                mismatch_warning = f"You selected 'Initiative' but {jira_id} is a '{root_ticket.issue_type}'"
            elif ticket_type == 'feature' and actual_type in story_types:
                type_mismatch = True
                mismatch_warning = f"You selected 'Feature' but {jira_id} is a '{root_ticket.issue_type}'. This may inflate the estimate."
            elif ticket_type == 'epic' and actual_type in story_types:
                type_mismatch = True
                mismatch_warning = f"You selected 'Epic' but {jira_id} is a '{root_ticket.issue_type}'. Consider selecting 'Story' instead."

            # Fetch the full hierarchy
            hierarchy_data = jira_client.get_all_issues_in_hierarchy(jira_id, ticket_type)

            root = hierarchy_data['root']
            all_stories = hierarchy_data['all_stories']
            hierarchy = hierarchy_data['hierarchy']

            # Prepare response
            response = {
                'success': True,
                'root': {
                    'key': root.key,
                    'summary': root.summary,
                    'type': root.issue_type,
                    'status': root.status
                },
                'hierarchy': {
                    'features_count': len(hierarchy['features']),
                    'epics_count': len(hierarchy['epics']),
                    'stories_count': len(all_stories),
                    'features': [{'key': f.key, 'summary': f.summary} for f in hierarchy['features']],
                    'epics': [{'key': e.key, 'summary': e.summary} for e in hierarchy['epics']],
                },
                'type_mismatch': type_mismatch,
                'mismatch_warning': mismatch_warning
            }

            if all_stories:
                # Estimate each story
                from src.estimator import estimate_complexity
                from src.initiative_estimator import estimate_initiative

                # Prepare tickets for initiative estimation
                tickets = [
                    {
                        'title': f"{s.key}: {s.summary}",
                        'description': s.description or s.summary
                    }
                    for s in all_stories
                ]

                # Run estimation
                initiative_result = estimate_initiative(
                    tickets=tickets,
                    initiative_name=f"{root.key}: {root.summary}",
                    sprint_velocity=40,
                    team_size=6
                )

                response['estimation'] = {
                    'total_story_points': initiative_result.total_story_points,
                    'total_effort_days': round(initiative_result.total_effort_days, 1),
                    'estimated_sprints': initiative_result.estimated_sprints,
                    'confidence_level': initiative_result.confidence_level.value,
                    'effort_breakdown': {
                        'development': round(initiative_result.development_effort_days, 1),
                        'testing': round(initiative_result.testing_effort_days, 1),
                        'vendor_support': round(initiative_result.vendor_support_effort_days, 1)
                    },
                    'cost_aed': round(initiative_result.estimated_cost_aed, 0)
                }

                # Individual story estimates
                response['stories'] = []

                import re

                def remove_java_garbage(value):
                    """Completely remove all Java object strings from a value"""
                    if not value:
                        return ''
                    val_str = str(value)
                    # Remove entire Java object patterns like: com.atlassian.greenhopper.service.sprint.Sprint@267f0c09[id=62671,rapidViewId=25400,state=FUTURE,name
                    # Pattern matches: com.atlassian... followed by anything until we hit a clear boundary
                    val_str = re.sub(r'com\.atlassian[^\]]*\]?', '', val_str)
                    val_str = re.sub(r'Sprint@[a-f0-9]+\[[^\]]*\]?', '', val_str)
                    # Remove any remaining fragments
                    val_str = re.sub(r'\[id=\d+[^\]]*\]?', '', val_str)
                    val_str = re.sub(r'rapidViewId=\d+', '', val_str)
                    val_str = re.sub(r'state=[A-Z]+', '', val_str)
                    val_str = re.sub(r'name=', '', val_str)
                    # Clean up whitespace and newlines
                    val_str = re.sub(r'[\r\n]+', ' ', val_str)
                    val_str = re.sub(r'\s+', ' ', val_str)
                    val_str = re.sub(r',+', '', val_str)  # Remove orphan commas
                    return val_str.strip()

                def sanitize_jira_key(value, default='Unknown'):
                    """Extract valid JIRA key from potentially contaminated value"""
                    if not value:
                        return default
                    # First, remove all Java garbage
                    val_str = remove_java_garbage(str(value))
                    # Now try to find JIRA key pattern (PROJECT-NUMBER)
                    # The key might be split like "RESMYB-" ... "6846", so reconstruct it
                    key_match = re.search(r'([A-Z][A-Z0-9]*-)\s*(\d+)', val_str)
                    if key_match:
                        return key_match.group(1) + key_match.group(2)
                    # Try standard continuous pattern
                    key_match = re.search(r'([A-Z][A-Z0-9]*-\d+)', val_str)
                    if key_match:
                        return key_match.group(1)
                    return default

                def sanitize_jira_field(value, default=''):
                    """Remove raw Java object strings and clean up JIRA field values"""
                    if not value:
                        return default
                    val_str = remove_java_garbage(str(value))
                    return val_str if val_str else default

                for i, ticket_result in enumerate(initiative_result.ticket_results):
                    story = all_stories[i] if i < len(all_stories) else None

                    # Sanitize all fields aggressively
                    story_key = sanitize_jira_key(story.key if story else '', f'Story-{i+1}')
                    story_type = sanitize_jira_field(story.issue_type if story else '', 'Story')
                    story_summary = sanitize_jira_field(story.summary if story else '', '')


                    # Sanitize existing_sp - ensure it's a number, not a Sprint object
                    existing_sp = None
                    if story and story.story_points is not None:
                        sp = story.story_points
                        if isinstance(sp, (int, float)):
                            existing_sp = sp
                        elif isinstance(sp, str):
                            # Check if it's garbage (Sprint object)
                            if 'com.atlassian' not in sp and 'Sprint@' not in sp:
                                try:
                                    existing_sp = float(sp)
                                except ValueError:
                                    existing_sp = None

                    response['stories'].append({
                        'key': story_key,
                        'summary': story_summary,
                        'type': story_type,
                        'existing_sp': existing_sp,
                        'estimated_sp': ticket_result.recommended_story_points,
                        'effort_days': round(ticket_result.total_effort_days, 1),
                        'tshirt_size': ticket_result.tshirt_size.name
                    })

                # Calculate aggregate comparison metrics
                total_jira_sp = 0
                total_estimated_sp = 0
                stories_with_jira_sp = 0
                exact_matches = 0
                over_estimates = 0
                under_estimates = 0
                no_jira_estimate = 0

                for story_data in response['stories']:
                    estimated = story_data['estimated_sp']
                    existing = story_data['existing_sp']
                    total_estimated_sp += estimated

                    if existing is not None:
                        total_jira_sp += existing
                        stories_with_jira_sp += 1
                        diff = estimated - existing
                        if diff == 0:
                            exact_matches += 1
                        elif diff > 0:
                            over_estimates += 1
                        else:
                            under_estimates += 1
                    else:
                        no_jira_estimate += 1

                # Calculate variance
                variance_sp = total_estimated_sp - total_jira_sp
                variance_pct = round((variance_sp / total_jira_sp * 100), 1) if total_jira_sp > 0 else 0
                match_rate = round((exact_matches / stories_with_jira_sp * 100), 1) if stories_with_jira_sp > 0 else 0

                response['comparison'] = {
                    'total_jira_sp': total_jira_sp,
                    'total_estimated_sp': total_estimated_sp,
                    'variance_sp': variance_sp,
                    'variance_pct': variance_pct,
                    'stories_with_jira_sp': stories_with_jira_sp,
                    'stories_without_jira_sp': no_jira_estimate,
                    'exact_matches': exact_matches,
                    'over_estimates': over_estimates,
                    'under_estimates': under_estimates,
                    'match_rate': match_rate
                }

            else:
                # No stories found - fall back to text analysis
                response['estimation'] = None
                response['message'] = 'No child stories found. Use Manual Entry to estimate based on description.'

            self.send_json_response(response)

        except Exception as e:
            self.send_error_response(500, {'error': f'Hierarchy fetch failed: {str(e)}'})

    def handle_auto_train(self, data):
        """Handle auto-training request"""
        try:
            from src.auto_trainer import run_auto_training, load_config

            preview = data.get('preview', True)
            enable = data.get('enable', False)

            result = run_auto_training(force_preview=preview, force_enable=enable)

            self.send_json_response({
                'success': result.success,
                'dry_run': result.dry_run,
                'tickets_found': result.tickets_found,
                'tickets_added': result.tickets_added,
                'tickets_skipped': result.tickets_skipped,
                'errors': result.errors,
                'preview_data': result.preview_data[:20],  # Limit preview
                'message': result.message
            })
        except Exception as e:
            self.send_error_response(500, {'error': f'Auto-training failed: {str(e)}'})

    def handle_auto_train_status(self):
        """Get auto-training status"""
        try:
            from src.auto_trainer import get_status
            status = get_status()
            self.send_json_response(status)
        except Exception as e:
            self.send_error_response(500, {'error': f'Failed to get status: {str(e)}'})

    def handle_get_config(self):
        """Get current estimator configuration"""
        try:
            from src.config_loader import get_config
            config = get_config()
            self.send_json_response(config.get_summary())
        except Exception as e:
            self.send_error_response(500, {'error': f'Failed to get config: {str(e)}'})

    def initiative_to_dict(self, result):
        """Convert initiative result to JSON-serializable dict"""
        generator = ReportGenerator()

        return {
            'initiative': {
                'name': result.initiative_name,
                'id': result.initiative_id,
                'description': result.description,
                'created_at': result.created_at.isoformat()
            },
            'summary': {
                'total_tickets': result.total_tickets,
                'total_effort_days': round(result.total_effort_days, 1),
                'total_story_points': result.total_story_points,
                'estimated_sprints': result.estimated_sprints,
                'confidence_level': result.confidence_level.value,
                'average_confidence': round(result.average_confidence * 100, 1)
            },
            'complexity_breakdown': {
                'low': result.low_complexity_count,
                'medium': result.medium_complexity_count,
                'high': result.high_complexity_count
            },
            'effort_breakdown': {
                'development': round(result.development_effort_days, 1),
                'testing': round(result.testing_effort_days, 1),
                'vendor_support': round(result.vendor_support_effort_days, 1)
            },
            'tshirt_distribution': result.tshirt_distribution,
            'team_allocations': [
                {
                    'role': a.role,
                    'percentage': round(a.percentage, 1),
                    'effort_days': round(a.effort_days, 1),
                    'ftes_required': round(a.ftes_required, 2)
                }
                for a in result.team_allocations
            ],
            'sprint_plan': [
                {
                    'sprint': s.sprint_number,
                    'tickets': s.tickets,
                    'story_points': s.story_points,
                    'effort_days': round(s.effort_days, 1)
                }
                for s in result.sprint_plan
            ],
            'cost_estimate': {
                'total_aed': round(result.estimated_cost_aed, 2),
                'breakdown': {k: round(v, 2) for k, v in result.cost_breakdown.items()}
            },
            'risks': {
                'high_risk_tickets': result.high_risk_tickets,
                'overall_risks': result.overall_risks
            },
            'tickets': [
                generator.generate_json_report(t) for t in result.ticket_results
            ]
        }

    def serve_template(self, template_name):
        """Serve an HTML template"""
        template_path = os.path.join(
            os.path.dirname(os.path.abspath(__file__)),
            'templates',
            template_name
        )

        if os.path.exists(template_path):
            self.send_response(200)
            self.send_header('Content-type', 'text/html; charset=utf-8')
            self.end_headers()

            with open(template_path, 'rb') as f:
                self.wfile.write(f.read())
        else:
            self.send_error(404, f'Template not found: {template_name}')

    def serve_file(self, file_path):
        """Serve a static file"""
        full_path = os.path.join(
            os.path.dirname(os.path.abspath(__file__)),
            file_path
        )

        if os.path.exists(full_path):
            # Determine content type
            if file_path.endswith('.css'):
                content_type = 'text/css'
            elif file_path.endswith('.js'):
                content_type = 'application/javascript'
            elif file_path.endswith('.json'):
                content_type = 'application/json'
            else:
                content_type = 'application/octet-stream'

            self.send_response(200)
            self.send_header('Content-type', content_type)
            self.end_headers()

            with open(full_path, 'rb') as f:
                self.wfile.write(f.read())
        else:
            self.send_error(404, f'File not found: {file_path}')

    def send_json_response(self, data, status=200):
        """Send a JSON response"""
        self.send_response(status)
        self.send_header('Content-type', 'application/json')
        self.send_header('Access-Control-Allow-Origin', '*')
        self.end_headers()
        self.wfile.write(json.dumps(data).encode('utf-8'))

    def send_error_response(self, status, data):
        """Send an error JSON response"""
        self.send_json_response(data, status)

    def log_message(self, format, *args):
        """Custom log format"""
        print(f"[{self.log_date_time_string()}] {args[0]}")


def main():
    """Main entry point"""
    print("=" * 60)
    print("BUSLA Complexity Estimator - Web UI")
    print("=" * 60)
    print()
    print(f"Starting server on http://localhost:{PORT}")
    print()
    print("Available pages:")
    print(f"  - Home:       http://localhost:{PORT}/")
    print(f"  - Single:     http://localhost:{PORT}/single")
    print(f"  - Initiative: http://localhost:{PORT}/initiative")
    print(f"  - Upload:     http://localhost:{PORT}/upload")
    print(f"  - JIRA Login: http://localhost:{PORT}/login")
    print()
    print("API endpoints:")
    print(f"  - POST /api/config            - View current config")
    print(f"  - POST /api/auto-train        - Run auto-training")
    print(f"  - POST /api/auto-train-status - Get auto-train status")
    print()
    print("Press Ctrl+C to stop the server")
    print()

    with socketserver.TCPServer(("", PORT), ComplexityEstimatorHandler) as httpd:
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            print("\nServer stopped.")


if __name__ == "__main__":
    main()

