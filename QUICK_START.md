# ComplexityEstimator - Quick Reference Guide
**Created:** April 2026  
**Location:** `C:\Automation_MYB\postpaymentFulfilment\ancillaryfulfilment-baggage-service\complexityEstimator`

---

## 🚀 Quick Start

### Start the Server
```powershell
cd C:\Automation_MYB\postpaymentFulfilment\ancillaryfulfilment-baggage-service\complexityEstimator
python server.py
```

### Open in Browser
- **Home:** http://localhost:5000/
- **JIRA Login:** http://localhost:5000/login
- **Single Ticket:** http://localhost:5000/single
- **Initiative:** http://localhost:5000/initiative

---

## 📋 Features

### 1. Manual Entry (No JIRA Login Required)
1. Go to http://localhost:5000/single
2. Click **"Manual Entry"** tab
3. Enter ticket title (e.g., `TREX-1234: Add new API`)
4. Paste description
5. Click **Estimate Complexity**

### 2. Fetch from JIRA (Requires Login)
1. Go to http://localhost:5000/login
2. Enter:
   - **URL:** `https://jiraagile.emirates.com`
   - **Username:** Your email (e.g., `S496990@emirates.com`)
   - **Password:** Your network password
3. Click **Connect to JIRA**
4. Go to http://localhost:5000/single
5. Enter JIRA ticket ID (e.g., `TREX-1234`)
6. Click **Fetch** → **Estimate This Ticket**

### 3. Command Line
```powershell
cd C:\Automation_MYB\postpaymentFulfilment\ancillaryfulfilment-baggage-service\complexityEstimator

# Manual estimation
python cli.py --title "TREX-1234: Add API" --description "Create REST endpoint..."

# From JIRA (requires jira_config.json)
python cli.py --jira TREX-1234

# Multiple tickets
python cli.py --jira TREX-1234 TREX-1235 TREX-1236 --output results.csv

# Batch from file
python cli.py --batch examples/sample_tickets.json
```

---

## 📁 Key Files

| File | Purpose |
|------|---------|
| `server.py` | Web server (run this to start) |
| `cli.py` | Command line interface |
| `jira_config.json` | JIRA credentials (optional) |
| `src/jira_client.py` | JIRA API client |
| `src/estimator.py` | Complexity estimation logic |
| `templates/login.html` | JIRA login page |
| `templates/single.html` | Single ticket page |
| `examples/sample_tickets.json` | Sample tickets for testing |

---

## 🔐 JIRA Configuration (Optional)

If you want JIRA to auto-connect on startup, create `jira_config.json`:

```json
{
  "base_url": "https://jiraagile.emirates.com",
  "auth_type": "basic",
  "username": "S496990@emirates.com",
  "api_token": "your-password-here",
  "verify_ssl": true
}
```

**Note:** For SSO, use the `/login` page at runtime instead of storing credentials.

---

## 📊 What It Estimates

Based on BUSLA framework:
- **Story Points** (Fibonacci: 1, 2, 3, 5, 8, 13, 21)
- **Effort Days** (Development + Testing)
- **Complexity Level** (Low / Medium / High)
- **T-Shirt Size** (XS, S, M, L, XL)

---

## 🛠 Troubleshooting

### Port already in use
```powershell
Get-Process python | Stop-Process -Force
python server.py
```

### JIRA connection failed
- Check your password
- Try `/login` page instead of config file
- Verify JIRA URL is accessible

---

## 💡 Tips

1. **Use Manual Entry** for quick estimates without JIRA setup
2. **Use JIRA Login** when you need to fetch multiple tickets
3. **Credentials are NOT saved to disk** when using the login page (memory only)
4. **Server must be running** to use the web UI

---

*This guide was auto-generated. For issues, check the README.md file.*

