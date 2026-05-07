"""
Web Application for BUSLA Complexity Estimator
A simple Flask-based web UI for estimating JIRA ticket complexity
"""

from flask import Flask, render_template, request, jsonify, send_from_directory
import json
import os
import sys

# Add src to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from src.estimator import estimate_complexity
from src.initiative_estimator import estimate_initiative, InitiativeEstimationResult
from src.report_generator import ReportGenerator

app = Flask(__name__,
            template_folder='templates',
            static_folder='static')


@app.route('/')
def index():
    """Main page"""
    return render_template('index.html')


@app.route('/single')
def single_ticket():
    """Single ticket estimation page"""
    return render_template('single.html')


@app.route('/initiative')
def initiative_page():
    """Initiative estimation page"""
    return render_template('initiative.html')


@app.route('/api/estimate', methods=['POST'])
def api_estimate():
    """API endpoint for single ticket estimation"""
    data = request.get_json()

    title = data.get('title', '')
    description = data.get('description', '')

    if not title and not description:
        return jsonify({'error': 'Please provide a title or description'}), 400

    result = estimate_complexity(description, title)
    generator = ReportGenerator()

    return jsonify(generator.generate_json_report(result))


@app.route('/api/estimate-initiative', methods=['POST'])
def api_estimate_initiative():
    """API endpoint for initiative estimation"""
    data = request.get_json()

    tickets = data.get('tickets', [])
    initiative_name = data.get('initiative_name', 'New Initiative')
    sprint_velocity = data.get('sprint_velocity', 40)
    team_size = data.get('team_size', 6)

    if not tickets:
        return jsonify({'error': 'Please provide at least one ticket'}), 400

    result = estimate_initiative(
        tickets=tickets,
        initiative_name=initiative_name,
        sprint_velocity=sprint_velocity,
        team_size=team_size
    )

    return jsonify(initiative_result_to_dict(result))


@app.route('/api/batch-estimate', methods=['POST'])
def api_batch_estimate():
    """API endpoint for batch estimation"""
    data = request.get_json()
    tickets = data.get('tickets', [])

    if not tickets:
        return jsonify({'error': 'Please provide tickets'}), 400

    results = []
    generator = ReportGenerator()

    for ticket in tickets:
        title = ticket.get('title', ticket.get('summary', ''))
        description = ticket.get('description', ticket.get('body', ''))
        result = estimate_complexity(description, title)
        results.append(generator.generate_json_report(result))

    return jsonify({'results': results})


def initiative_result_to_dict(result: InitiativeEstimationResult) -> dict:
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


if __name__ == '__main__':
    # Create template directory if it doesn't exist
    os.makedirs('templates', exist_ok=True)
    os.makedirs('static', exist_ok=True)

    print("Starting BUSLA Complexity Estimator Web App...")
    print("Open http://localhost:5000 in your browser")
    app.run(debug=True, port=5000)

