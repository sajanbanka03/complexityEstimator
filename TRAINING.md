# Training & Calibrating the Complexity Estimator

This guide explains how to improve the estimation accuracy by training the model with your team's historical data.

## Why Calibration is Needed

The default estimation is based on generic BUSLA complexity definitions. Your team may:
- Work faster or slower on certain types of tasks
- Have domain-specific integrations (FLX, CCAvenue, etc.) not in the default model
- Use different story point scales

## How to Train the Model

### Step 1: Add Historical Data

Edit `calibration_data.json` and add your completed tickets:

```json
{
    "historical_tickets": [
        {
            "jira_id": "TREX-1234",
            "title": "Implement EMI payment with CCAvenue",
            "description": "Full description of the ticket...",
            "actual_story_points": 8,
            "actual_effort_days": 10.5,
            "ticket_type": "story",
            "category": "api_integration",
            "completed_date": "2026-03-15",
            "notes": "Vendor delays added 2 days"
        }
    ]
}
```

**Categories to use:**
- `api_integration` - API/REST service work
- `ui_frontend` - UI/React/Angular work
- `backend_logic` - Business logic, processing
- `database` - DB changes, migrations
- `configuration` - Config, feature flags
- `testing` - Test automation
- `mobile` - iOS/Android work
- `infrastructure` - DevOps, deployment

### Step 2: Run Calibration

```bash
cd complexityEstimator
python -c "from src.calibration import get_calibration_manager; m = get_calibration_manager(); r = m.calibrate(); print(r)"
```

This will analyze your historical data and suggest:
- **Overall multiplier** - Apply to all estimates
- **Category multipliers** - Per-category adjustments
- **Recommendations** - Specific advice

### Step 3: Add Domain-Specific Keywords

Edit `custom_complexity.json` to add your domain terms:

```json
{
    "keywords": {
        "ccavenue": {"category": "Payment Gateway", "complexity_code": "PAY3", "effort_boost": 2.0},
        "flx": {"category": "FLX Integration", "complexity_code": "IN2", "effort_boost": 1.5}
    }
}
```

When these keywords appear in a description, the system will:
1. Recognize the domain context
2. Apply the appropriate complexity code
3. Boost effort by the specified multiplier

### Step 4: Add Custom Complexity Definitions

For work types not in the default model:

```json
{
    "definitions": {
        "PAY3": {
            "code": "PAY3",
            "category": "Payment Integration",
            "description": "Payment gateway - Complex (3DS, EMI)",
            "complexity": "H",
            "effort_days": 8.0,
            "keywords": ["payment gateway", "ccavenue", "emi", "3ds"]
        }
    }
}
```

## Best Practices for Better Estimates

### 1. Provide Detailed Descriptions
The estimator uses keyword matching. More detail = better estimates.

❌ Bad: "Add EMI payment"
✅ Good: "Integrate CCAvenue EMI payment gateway. Implement BIN check API, fetch EMI plans, display tenure options, handle 3DS authentication, process authorization with EMI parameters."

### 2. Use Consistent Terminology
Add your standard terms to `custom_complexity.json` so the system recognizes them.

### 3. Regularly Add Completed Tickets
After each sprint, add completed tickets to `calibration_data.json` with actual effort.

### 4. Re-calibrate Monthly
Run calibration after adding new data to keep estimates accurate.

### 5. Review Anomalies
When an estimate seems wrong, check:
- Did the description include relevant keywords?
- Is the ticket type correctly selected?
- Should new keywords be added to custom_complexity.json?

## Files Overview

| File | Purpose |
|------|---------|
| `calibration_data.json` | Historical tickets for learning |
| `custom_complexity.json` | Domain-specific keywords and definitions |
| `src/calibration.py` | Calibration logic |
| `src/complexity_definitions.py` | Default BUSLA definitions |
| `src/estimator.py` | Main estimation engine |

## Minimum Data for Good Calibration

- **5 tickets** - Minimum for basic calibration
- **20 tickets** - Good for reliable estimates
- **50+ tickets** - Excellent, category-level calibration possible

## API for Programmatic Calibration

```python
from src.calibration import get_calibration_manager, HistoricalTicket

manager = get_calibration_manager()

# Add a completed ticket
manager.add_historical_ticket(HistoricalTicket(
    jira_id="TREX-1234",
    title="EMI Integration",
    description="...",
    actual_story_points=8,
    actual_effort_days=10.5,
    ticket_type="story",
    category="api_integration",
    completed_date="2026-03-15"
))

# Run calibration
result = manager.calibrate()
print(f"Suggested multiplier: {result.suggested_multiplier}")
print(f"Recommendations: {result.recommendations}")

# Apply calibration
manager.apply_calibration(result)
```

## Future Improvements

The calibration system can be extended with:
1. **Machine Learning** - Train a model on historical data
2. **JIRA Integration** - Auto-import completed tickets
3. **Team Profiles** - Different calibrations per team
4. **Confidence Intervals** - Range estimates based on historical variance

