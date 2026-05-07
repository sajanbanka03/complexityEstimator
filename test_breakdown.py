#!/usr/bin/env python3
"""
Test script for initiative breakdown
"""
import sys
import json
sys.path.insert(0, '.')

from src.initiative_breakdown import auto_estimate_initiative, detect_ticket_type

# Read the original initiative
with open('examples/emi_ticket.json', 'r') as f:
    data = json.load(f)[0]

title = data['title']
description = data['description']

print('=' * 70)
print('AUTO-ESTIMATION TEST')
print('=' * 70)
print(f'Input: {title}')
print(f'Description length: {len(description)} chars')
print()

result = auto_estimate_initiative(title, description)

print('DETECTION:')
print(f'  Type: {result["detection"]["type"].upper()}')
print(f'  Confidence: {result["detection"]["confidence"]}%')
print(f'  Needs Breakdown: {result["detection"]["needs_breakdown"]}')
print()
print('Indicators found:')
for ind in result['detection']['indicators'][:10]:
    print(f'  - {ind}')
print()

if 'breakdown' in result:
    print('AUTO-GENERATED STORIES:')
    print('-' * 70)
    for story in result['breakdown']['stories']:
        print(f'  [{story["complexity"]}] {story["title"]}')
    print()
    print(f'Total: {result["breakdown"]["story_count"]} stories generated')
    print()

print('ESTIMATION:')
if 'total_story_points' in result.get('estimation', {}):
    est = result['estimation']
    print(f'  Total Story Points: {est["total_story_points"]}')
    print(f'  Total Effort: {est["total_effort_days"]} days')
    print(f'  Sprints: {est["estimated_sprints"]}')
    print(f'  Cost: {est["cost_aed"]:,.0f} AED')
    print()
    print('STORY DETAILS:')
    print('-' * 70)
    for s in result.get('story_estimates', []):
        print(f'  {s["story_points"]:2d} SP | {s["tshirt_size"]:2s} | {s["title"]}')
else:
    est = result['estimation']
    print(f'  Story Points: {est["story_points"]}')
    print(f'  Effort: {est["effort_days"]} days')
    print(f'  T-Shirt: {est["tshirt_size"]}')

