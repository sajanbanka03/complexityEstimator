# BUSLA Complexity Estimator

An automated tool for estimating JIRA ticket complexity and story points based on the **BUSLA (Complexity Based Measurement Method)** framework.

## Overview

This tool analyzes JIRA ticket descriptions to:
1. **Extract complexity indicators** from the description text
2. **Match against BUSLA complexity definitions** for Development, Testing, and Vendor Support
3. **Calculate effort** in person-days
4. **Generate story point estimates** using Fibonacci scale
5. **Produce detailed reports** in multiple formats
6. **Estimate complete initiatives** with sprint planning and cost analysis

## Features

### 🎫 Single Ticket Estimation
- Parse JIRA description to extract complexity indicators
- Match against 50+ BUSLA complexity codes
- Generate story point recommendations with confidence scores

### 🔗 JIRA Integration (NEW!)
- **Fetch tickets directly from JIRA** by ticket ID (e.g., TREX-1234)
- Compare estimated vs existing story points
- Supports JIRA Cloud and JIRA Server/Data Center
- Batch fetch multiple tickets at once

### 📊 Initiative/Project Estimation
- Estimate multiple tickets at once
- Sprint planning with velocity-based allocation
- Team resource allocation breakdown
- Cost estimation in AED
- Risk identification and analysis

### 🏗️ Hierarchy-Based Estimation (Features, Epics)

When you estimate a **Feature** or **Epic** from JIRA, the tool does the following:

1. **Fetches the parent ticket** (Feature or Epic) from JIRA
2. **Finds all child tickets** linked under it:
   - For an Initiative → finds all Features underneath
   - For a Feature → finds all Epics underneath  
   - For an Epic → finds all Stories, Tasks, and Bugs underneath
3. **Reads the description of each child ticket** from JIRA
4. **Estimates each child ticket individually** based on its description
5. **Aggregates all estimates** to give you the total for the parent

This means the Feature/Epic estimate is based on **real data from all its child tickets**, not just the parent's description.

### 📊 Understanding the Story Results Display

When viewing estimation results for a Feature or Epic, each story shows several badges:

| Badge | Color | Meaning |
|-------|-------|---------|
| **5** (first number) | Gray | **Existing Story Points** - The SP value already assigned in JIRA by someone |
| **5 SP** | Blue | **Our Estimated SP** - What our estimator calculated based on description |
| **✓** | Green | **Perfect Match** - Our estimate matches the existing JIRA estimate |
| **+3** | Yellow | **Higher Estimate** - We estimated 3 points more than JIRA has |
| **-2** | Light Blue | **Lower Estimate** - We estimated 2 points less than JIRA has |
| **M** | Info Blue | **T-Shirt Size** - XS, S, M, L, or XL based on effort days |

**Example:**
- `5` `5 SP` `✓` `M` → JIRA has 5 points, we estimated 5 points, perfect match, Medium size
- `3` `8 SP` `+5` `L` → JIRA has 3 points, we estimated 8 points, we think it's 5 points bigger, Large size

### 📈 Estimation Accuracy Comparison

The tool provides an **accuracy summary** comparing our estimates against existing JIRA estimates:

- **Total JIRA Estimate** - Sum of all existing story points in JIRA
- **Our Total Estimate** - Sum of all our calculated estimates
- **Variance** - The difference and percentage
- **Match Rate** - How many stories had matching estimates
- **Accuracy Breakdown** - Count of exact matches, over-estimates, and under-estimates

This helps you understand how well the estimator aligns with your team's actual estimates.

### 🌐 Web UI
- Modern, responsive web interface
- Real-time estimation results
- Visual charts and breakdowns
- No external dependencies (uses Python built-in http.server)

---

## Installation

```bash
# Navigate to the complexityEstimator directory
cd complexityEstimator

# No external dependencies required for CLI and Web UI
# Python 3.8+ recommended
```

### JIRA Integration Setup (Optional)

To enable fetching tickets directly from JIRA:

1. **Copy the example config:**
   ```bash
   cp jira_config.json.example jira_config.json
   ```

2. **Edit `jira_config.json` with your JIRA credentials:**
   ```json
   {
     "base_url": "https://jira.yourcompany.com",
     "auth_type": "basic",
     "username": "your.email@company.com",
     "api_token": "your-api-token-here"
   }
   ```

3. **Getting your API token:**
   - **JIRA Cloud:** Go to https://id.atlassian.com/manage-profile/security/api-tokens
   - **JIRA Server:** Use your password or create a Personal Access Token (PAT)

4. **Alternative: Environment Variables**
   ```bash
   export JIRA_BASE_URL=https://jira.yourcompany.com
   export JIRA_USERNAME=your.email@company.com
   export JIRA_API_TOKEN=your-api-token
   ```

---

## Usage

### 1. Web UI (Recommended)

```bash
# Start the web server
python server.py

# Open in browser: http://localhost:5000
```

**Available Pages:**
- **Home** (`/`) - Overview and navigation
- **Single Ticket** (`/single`) - Estimate individual JIRA tickets
- **Initiative** (`/initiative`) - Estimate complete projects with multiple tickets

### 2. Command Line Interface

```bash
# Basic estimation with inline text
python cli.py --title "Add new API endpoint" --description "Create REST API..."

# Fetch from JIRA and estimate (requires jira_config.json)
python cli.py --jira TREX-1234

# Fetch multiple JIRA tickets at once
python cli.py --jira TREX-1234 TREX-1235 TREX-1236 --output results.csv

# Read from a file
python cli.py --file jira_ticket.txt

# Output as markdown (for JIRA/Confluence)
python cli.py --title "Feature" --description "..." --format markdown

# Quick story points only
python cli.py -t "Title" -d "Description" --quiet

# Interactive mode
python cli.py --interactive

# Batch process multiple tickets
python cli.py --batch tickets.json --output results.csv
```

### 3. Python API

```python
from src.estimator import estimate_complexity
from src.initiative_estimator import estimate_initiative
from src.report_generator import generate_report

# Single ticket estimation
result = estimate_complexity(
    "Implement REST API endpoint with FLX integration...",
    "TREX-1234: Add Baggage Pricing API"
)

print(f"Story Points: {result.recommended_story_points}")
print(f"Effort: {result.total_effort_days} days")
print(f"Complexity: {result.overall_complexity.value}")

# Initiative estimation
tickets = [
    {"title": "Ticket 1", "description": "..."},
    {"title": "Ticket 2", "description": "..."},
]

initiative = estimate_initiative(
    tickets=tickets,
    initiative_name="Q4 Release",
    sprint_velocity=40,
    team_size=6
)

print(f"Total Story Points: {initiative.total_story_points}")
print(f"Estimated Sprints: {initiative.estimated_sprints}")
print(f"Cost: {initiative.estimated_cost_aed:,.2f} AED")
```

---

## Complexity Definitions

Based on the BUSLA framework (Template v21 - March 2026):

### Complexity Scale

| Level | Label | Effort |
|-------|-------|--------|
| **L** | Low | Less than 3 person-days |
| **M** | Medium | 3 to 5 person-days |
| **H** | High | 6+ person-days |

### Development Complexity Codes

| Code | Description | Complexity | Days |
|------|-------------|------------|------|
| AP1 | API - Simple/basic | L | 1.5 |
| AP2 | API - Medium | M | 3 |
| AP3 | API - Complex | M | 5 |
| AL1-AL5 | Application Logic | L-H | 1-10 |
| SC1-SC4 | UI Screens | L-H | 2-8 |
| IN1-IN3 | Integration | M-H | 3-8 |
| CF1-CF2 | Configuration | L-M | 2-4 |

### Testing Complexity Codes

| Code | Description | Complexity | Days |
|------|-------------|------------|------|
| AP1-AP4 | API Testing | L-M | 1-5 |
| UI1-UI4 | UI Testing | L-H | 1.5-8 |
| HD1-HD4 | Hybrid (E2E) | M-H | 2.5-13 |
| DB1-DB4 | Database Testing | L-H | 1.5-8 |
| MB1-MB4 | Mobile Testing | L-H | 2-8.5 |

---

## Story Point Mapping

Effort days are converted to Fibonacci story points:

| Effort (Days) | Story Points |
|---------------|--------------|
| 0 - 1 | 1 |
| 1 - 2 | 2 |
| 2 - 3 | 3 |
| 3 - 5 | 5 |
| 5 - 8 | 8 |
| 8 - 13 | 13 |
| 13+ | 21 |

---

## Initiative Estimation Features

When estimating a complete initiative, the tool provides:

### 📈 Summary Metrics
- Total story points across all tickets
- Total effort in person-days
- Number of sprints required
- Confidence level (Gold/Silver/Bronze)

### 👥 Team Allocation
- Software Engineering percentage and FTEs
- Quality Engineering percentage and FTEs
- Other roles (Delivery, Architecture)

### 🗓️ Sprint Planning
- Automatic sprint assignment based on velocity
- Story point distribution per sprint
- Ticket allocation visualization

### 💰 Cost Estimation
- Based on BUSLA daily rates (AED)
- Breakdown by capability (SWE, QA, etc.)
- Total initiative cost

### ⚠️ Risk Analysis
- High-risk ticket identification
- Overall initiative risks
- Recommendations for mitigation

---

## Project Structure

```
complexityEstimator/
├── server.py                 # Web server (main entry point)
├── cli.py                    # Command line interface
├── requirements.txt          # Python dependencies
├── README.md                 # This file
├── QUICK_START.md            # Quick start guide
├── TRAINING.md               # Training documentation
│
├── jira_config.json.example  # JIRA config template
├── estimator_config.json     # Estimator configuration
├── calibration_data.json     # Historical calibration data
├── custom_complexity.json    # Custom complexity definitions
│
├── src/
│   ├── __init__.py               # Package exports
│   ├── estimator.py              # Single ticket estimation
│   ├── initiative_estimator.py   # Project estimation
│   ├── initiative_breakdown.py   # Auto story breakdown
│   ├── complexity_definitions.py # BUSLA complexity codes
│   ├── jira_client.py            # JIRA API client
│   ├── jira_parser.py            # JIRA description parser
│   ├── report_generator.py       # Report formatting
│   ├── config_loader.py          # Configuration loader
│   ├── calibration.py            # Model calibration
│   ├── auto_trainer.py           # Auto-training module
│   └── document_parser.py        # File upload parser
│
├── templates/
│   ├── index.html            # Home page
│   ├── single.html           # Single ticket estimation
│   ├── initiative.html       # Initiative estimation
│   ├── login.html            # JIRA login page
│   └── upload.html           # File upload page
│
├── static/
│   └── styles.css            # CSS styles
│
├── examples/
│   └── sample_tickets.json   # Sample JIRA tickets
│
└── docs/                     # Reference documents
    ├── *.pdf                 # ERB & Estimation guidelines
    ├── *.xlsx                # BUSLA template
    └── *.pptx                # Process overview
```

---

## API Endpoints

When running the web server (`server.py`):

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/` | GET | Home page |
| `/single` | GET | Single ticket estimation page |
| `/initiative` | GET | Initiative estimation page |
| `/api/estimate` | POST | Estimate single ticket |
| `/api/estimate-initiative` | POST | Estimate initiative |
| `/api/batch-estimate` | POST | Batch estimate tickets |

### API Request Examples

**Single Ticket:**
```json
POST /api/estimate
{
    "title": "TREX-1234: Add API",
    "description": "Create REST endpoint..."
}
```

**Initiative:**
```json
POST /api/estimate-initiative
{
    "initiative_name": "Q4 Release",
    "sprint_velocity": 40,
    "team_size": 6,
    "tickets": [
        {"title": "Ticket 1", "description": "..."},
        {"title": "Ticket 2", "description": "..."}
    ]
}
```

---

## Training the Model

To improve estimation accuracy, you can add more use cases:

1. **Update Keywords** in `src/complexity_definitions.py`:
   - Add domain-specific keywords to each complexity definition
   - Improve pattern matching for your technology stack

2. **Add New Complexity Codes**:
   - Follow the existing pattern in `DEV_COMPLEXITY`, `TEST_COMPLEXITY`
   - Include relevant keywords for detection

3. **Tune Multipliers** in `src/estimator.py`:
   - Adjust effort multipliers for your team's velocity
   - Customize integration and complexity factors

---

## References

- BUSLA Complexity Based Estimate Template v21 (18 March 2026)
- ERB Terms of Reference v3.1
- Estimation Guidelines: https://confluence.emirates.com/display/LACE/Estimation+Guidelines+and+Techniques

---

## Quick Start

```bash
# 1. Start the web server
cd complexityEstimator
python server.py

# 2. Open browser
# Navigate to http://localhost:5000

# 3. Try single ticket estimation
# Go to /single and paste a JIRA description

# 4. Try initiative estimation
# Go to /initiative and load sample data
```
