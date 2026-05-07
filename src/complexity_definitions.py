"""
BUSLA Complexity Definitions
Based on the Complexity Based Estimate Template v21 (18 March 2026)

This module contains all the standardized complexity definitions for:
- Development (Software Engineering)
- Testing (Quality Engineering)
- Vendor Support
"""

from dataclasses import dataclass
from enum import Enum
from typing import Dict, List, Optional


class ComplexityLevel(Enum):
    """Complexity scale as per BUSLA standards"""
    LOW = "L"       # Less than 3 man days
    MEDIUM = "M"    # 3 to 5 man days
    HIGH = "H"      # 6+ man days


class TShirtSize(Enum):
    """T-shirt sizing for rough estimates"""
    XS = 1
    S = 2
    M = 3
    L = 4
    XL = 5


@dataclass
class ComplexityDefinition:
    """Represents a single complexity definition entry"""
    code: str
    category: str
    description: str
    complexity: ComplexityLevel
    effort_days: float
    keywords: List[str]  # Keywords to identify this complexity in JIRA descriptions


# ============================================================================
# DEVELOPMENT COMPLEXITY DEFINITIONS
# ============================================================================

DEV_COMPLEXITY: Dict[str, ComplexityDefinition] = {
    # API Development
    "AP1": ComplexityDefinition(
        code="AP1",
        category="API",
        description="API - Simple/basic",
        complexity=ComplexityLevel.LOW,
        effort_days=1.5,
        keywords=["simple api", "basic api", "basic endpoint", "simple endpoint",
                  "crud api", "get endpoint", "single endpoint", "rest api basic"]
    ),
    "AP2": ComplexityDefinition(
        code="AP2",
        category="API",
        description="API - Medium",
        complexity=ComplexityLevel.MEDIUM,
        effort_days=3.0,
        keywords=["api integration", "multiple endpoints", "api with validation",
                  "api transformation", "rest api", "api service", "web service"]
    ),
    "AP3": ComplexityDefinition(
        code="AP3",
        category="API",
        description="API - Complex",
        complexity=ComplexityLevel.MEDIUM,
        effort_days=5.0,
        keywords=["complex api", "multiple integrations", "vendor api", "external api",
                  "api orchestration", "api aggregation", "complex transformation",
                  "dynamic mapping", "partner api"]
    ),

    # Application Logic
    "AL1": ComplexityDefinition(
        code="AL1",
        category="Application Logic",
        description="Application logic - Very simple / microservice and simple logic",
        complexity=ComplexityLevel.LOW,
        effort_days=1.0,
        keywords=["simple logic", "basic logic", "simple microservice", "utility",
                  "helper function", "simple function", "basic feature"]
    ),
    "AL2": ComplexityDefinition(
        code="AL2",
        category="Application Logic",
        description="Application logic - Simple / microservice and complex logic",
        complexity=ComplexityLevel.LOW,
        effort_days=2.0,
        keywords=["microservice", "service logic", "business logic simple",
                  "feature implementation", "module", "component logic"]
    ),
    "AL3": ComplexityDefinition(
        code="AL3",
        category="Application Logic",
        description="Application logic - Intermediate / microservice impacts many processes",
        complexity=ComplexityLevel.MEDIUM,
        effort_days=3.0,
        keywords=["intermediate logic", "cross-service", "multiple processes",
                  "workflow", "business process", "cross-module", "integration logic"]
    ),
    "AL4": ComplexityDefinition(
        code="AL4",
        category="Application Logic",
        description="Application logic - Advanced / monolith",
        complexity=ComplexityLevel.MEDIUM,
        effort_days=5.0,
        keywords=["advanced logic", "monolith", "complex workflow", "state machine",
                  "complex business rules", "orchestration", "saga pattern"]
    ),
    "AL5": ComplexityDefinition(
        code="AL5",
        category="Application Logic",
        description="Application logic - Very Complex - impacts multiple services",
        complexity=ComplexityLevel.HIGH,
        effort_days=10.0,
        keywords=["very complex", "enterprise logic", "cross-domain", "platform change",
                  "architecture change", "major refactor", "system-wide"]
    ),

    # Configuration
    "CF1": ComplexityDefinition(
        code="CF1",
        category="Configuration",
        description="Basic configuration change",
        complexity=ComplexityLevel.LOW,
        effort_days=2.0,
        keywords=["config change", "configuration", "property change", "yml change",
                  "environment variable", "feature flag", "toggle"]
    ),
    "CF2": ComplexityDefinition(
        code="CF2",
        category="Configuration",
        description="Complex configuration change",
        complexity=ComplexityLevel.MEDIUM,
        effort_days=4.0,
        keywords=["complex config", "infrastructure config", "deployment config",
                  "multi-environment", "security config", "ssl", "certificate"]
    ),

    # ReactJS/AngularJS Screens
    "SC1": ComplexityDefinition(
        code="SC1",
        category="UI Screen",
        description="View only screen with single data table",
        complexity=ComplexityLevel.LOW,
        effort_days=2.0,
        keywords=["view only", "display screen", "read only", "simple screen",
                  "data table", "list view", "basic ui"]
    ),
    "SC2": ComplexityDefinition(
        code="SC2",
        category="UI Screen",
        description="Screen with 1-5 simple UI components",
        complexity=ComplexityLevel.MEDIUM,
        effort_days=4.0,
        keywords=["form screen", "input form", "ui components", "simple form",
                  "data entry", "basic form", "edit screen"]
    ),
    "SC3": ComplexityDefinition(
        code="SC3",
        category="UI Screen",
        description="Screen with 1-2 complex components",
        complexity=ComplexityLevel.HIGH,
        effort_days=6.0,
        keywords=["complex screen", "multi-step form", "wizard", "dashboard",
                  "custom component", "interactive ui", "dynamic form"]
    ),
    "SC4": ComplexityDefinition(
        code="SC4",
        category="UI Screen",
        description="Screen with 3-5 complex components",
        complexity=ComplexityLevel.HIGH,
        effort_days=8.0,
        keywords=["complex ui", "multiple complex components", "advanced dashboard",
                  "complex workflow ui", "multi-screen", "complex interaction"]
    ),

    # Integration
    "IN1": ComplexityDefinition(
        code="IN1",
        category="Integration",
        description="Simple Integration",
        complexity=ComplexityLevel.MEDIUM,
        effort_days=3.0,
        keywords=["simple integration", "basic integration", "point-to-point",
                  "single system integration", "connect", "interface"]
    ),
    "IN2": ComplexityDefinition(
        code="IN2",
        category="Integration",
        description="Intermediate Integration",
        complexity=ComplexityLevel.MEDIUM,
        effort_days=5.0,
        keywords=["integration", "system integration", "middleware", "message queue",
                  "kafka", "rabbitmq", "event integration", "async integration"]
    ),
    "IN3": ComplexityDefinition(
        code="IN3",
        category="Integration",
        description="Complex Integration",
        complexity=ComplexityLevel.HIGH,
        effort_days=8.0,
        keywords=["complex integration", "multi-system", "enterprise integration",
                  "legacy integration", "cross-platform", "bi-directional sync",
                  "real-time sync", "data migration"]
    ),
}


# ============================================================================
# TESTING COMPLEXITY DEFINITIONS
# ============================================================================

TEST_COMPLEXITY: Dict[str, ComplexityDefinition] = {
    # API Testing
    "AP1": ComplexityDefinition(
        code="AP1",
        category="API Testing",
        description="API - Basic",
        complexity=ComplexityLevel.LOW,
        effort_days=1.0,
        keywords=["api test basic", "simple api test", "single endpoint test",
                  "basic contract test", "unit test api"]
    ),
    "AP2": ComplexityDefinition(
        code="AP2",
        category="API Testing",
        description="API - Simple",
        complexity=ComplexityLevel.LOW,
        effort_days=2.0,
        keywords=["api test", "api testing", "endpoint test", "contract test",
                  "component test", "integration test api"]
    ),
    "AP3": ComplexityDefinition(
        code="AP3",
        category="API Testing",
        description="API - Medium",
        complexity=ComplexityLevel.MEDIUM,
        effort_days=3.0,
        keywords=["api test medium", "multiple api test", "api automation",
                  "test automation api", "regression test api"]
    ),
    "AP4": ComplexityDefinition(
        code="AP4",
        category="API Testing",
        description="API - Complex",
        complexity=ComplexityLevel.MEDIUM,
        effort_days=5.0,
        keywords=["complex api test", "e2e api test", "api performance test",
                  "load test api", "api security test"]
    ),

    # UI Testing
    "UI1": ComplexityDefinition(
        code="UI1",
        category="UI Testing",
        description="UI - Basic (Within 1 Screen elements)",
        complexity=ComplexityLevel.LOW,
        effort_days=1.5,
        keywords=["ui test basic", "simple ui test", "single screen test",
                  "basic selenium", "basic playwright"]
    ),
    "UI2": ComplexityDefinition(
        code="UI2",
        category="UI Testing",
        description="UI - Simple (1 Screen with UI components)",
        complexity=ComplexityLevel.LOW,
        effort_days=2.0,
        keywords=["ui test", "ui testing", "screen test", "form test",
                  "selenium test", "playwright test", "cypress test"]
    ),
    "UI3": ComplexityDefinition(
        code="UI3",
        category="UI Testing",
        description="UI - Medium (2-3 Screens & UI Flow)",
        complexity=ComplexityLevel.MEDIUM,
        effort_days=3.0,
        keywords=["ui flow test", "multi-screen test", "user journey test",
                  "workflow test ui", "e2e ui test"]
    ),
    "UI4": ComplexityDefinition(
        code="UI4",
        category="UI Testing",
        description="UI - Complex (Multiple Screens & test isolation)",
        complexity=ComplexityLevel.HIGH,
        effort_days=8.0,
        keywords=["complex ui test", "full regression ui", "cross-browser test",
                  "accessibility test", "visual regression"]
    ),

    # Hybrid Testing
    "HD1": ComplexityDefinition(
        code="HD1",
        category="Hybrid Testing",
        description="Hybrid Basic",
        complexity=ComplexityLevel.MEDIUM,
        effort_days=2.5,
        keywords=["hybrid test basic", "ui api test", "integration test basic"]
    ),
    "HD2": ComplexityDefinition(
        code="HD2",
        category="Hybrid Testing",
        description="Hybrid Simple",
        complexity=ComplexityLevel.MEDIUM,
        effort_days=5.0,
        keywords=["hybrid test", "end-to-end test", "e2e test", "full stack test"]
    ),
    "HD3": ComplexityDefinition(
        code="HD3",
        category="Hybrid Testing",
        description="Hybrid Medium",
        complexity=ComplexityLevel.HIGH,
        effort_days=8.0,
        keywords=["complex e2e", "vendor integration test", "external system test"]
    ),
    "HD4": ComplexityDefinition(
        code="HD4",
        category="Hybrid Testing",
        description="Hybrid Complex",
        complexity=ComplexityLevel.HIGH,
        effort_days=13.0,
        keywords=["full system test", "production integration test", "uat automation"]
    ),

    # Database Testing
    "DB1": ComplexityDefinition(
        code="DB1",
        category="Database Testing",
        description="Database Basic",
        complexity=ComplexityLevel.LOW,
        effort_days=1.5,
        keywords=["db test basic", "simple query test", "data validation basic"]
    ),
    "DB2": ComplexityDefinition(
        code="DB2",
        category="Database Testing",
        description="Database Simple",
        complexity=ComplexityLevel.LOW,
        effort_days=2.0,
        keywords=["database test", "sql test", "data test", "plsql test"]
    ),
    "DB3": ComplexityDefinition(
        code="DB3",
        category="Database Testing",
        description="Database Medium",
        complexity=ComplexityLevel.MEDIUM,
        effort_days=3.0,
        keywords=["data migration test", "etl test", "data integrity test"]
    ),
    "DB4": ComplexityDefinition(
        code="DB4",
        category="Database Testing",
        description="Database Complex",
        complexity=ComplexityLevel.HIGH,
        effort_days=8.0,
        keywords=["complex data test", "large data migration", "data warehouse test"]
    ),

    # Mobile Testing
    "MB1": ComplexityDefinition(
        code="MB1",
        category="Mobile Testing",
        description="Mobile Basic",
        complexity=ComplexityLevel.LOW,
        effort_days=2.0,
        keywords=["mobile test basic", "simple app test", "single platform test"]
    ),
    "MB2": ComplexityDefinition(
        code="MB2",
        category="Mobile Testing",
        description="Mobile Simple",
        complexity=ComplexityLevel.MEDIUM,
        effort_days=2.5,
        keywords=["mobile test", "app test", "appium test", "mobile automation"]
    ),
    "MB3": ComplexityDefinition(
        code="MB3",
        category="Mobile Testing",
        description="Mobile Medium",
        complexity=ComplexityLevel.MEDIUM,
        effort_days=5.0,
        keywords=["cross-platform test", "ios android test", "device testing"]
    ),
    "MB4": ComplexityDefinition(
        code="MB4",
        category="Mobile Testing",
        description="Mobile Complex",
        complexity=ComplexityLevel.HIGH,
        effort_days=8.5,
        keywords=["complex mobile test", "device farm", "saucelabs", "browserstack"]
    ),

    # Infrastructure Testing
    "IL1": ComplexityDefinition(
        code="IL1",
        category="Infrastructure Testing",
        description="Infrastructure Basic",
        complexity=ComplexityLevel.LOW,
        effort_days=2.0,
        keywords=["infra test basic", "deployment test basic", "smoke test"]
    ),
    "IL2": ComplexityDefinition(
        code="IL2",
        category="Infrastructure Testing",
        description="Infrastructure Simple",
        complexity=ComplexityLevel.MEDIUM,
        effort_days=3.0,
        keywords=["deployment test", "infra test", "devops test", "pipeline test"]
    ),
    "IL3": ComplexityDefinition(
        code="IL3",
        category="Infrastructure Testing",
        description="Infrastructure Medium",
        complexity=ComplexityLevel.MEDIUM,
        effort_days=5.0,
        keywords=["chaos test", "resilience test", "dr test", "failover test"]
    ),
    "IL4": ComplexityDefinition(
        code="IL4",
        category="Infrastructure Testing",
        description="Infrastructure Complex",
        complexity=ComplexityLevel.HIGH,
        effort_days=8.0,
        keywords=["full infra test", "multi-region test", "disaster recovery test"]
    ),

    # Performance Testing
    "ST1": ComplexityDefinition(
        code="ST1",
        category="Performance Testing",
        description="Performance Basic",
        complexity=ComplexityLevel.LOW,
        effort_days=2.0,
        keywords=["perf test basic", "load test basic", "simple benchmark"]
    ),
    "ST2": ComplexityDefinition(
        code="ST2",
        category="Performance Testing",
        description="Performance Simple",
        complexity=ComplexityLevel.MEDIUM,
        effort_days=3.0,
        keywords=["performance test", "load test", "jmeter", "gatling", "k6"]
    ),
    "ST3": ComplexityDefinition(
        code="ST3",
        category="Performance Testing",
        description="Performance Medium",
        complexity=ComplexityLevel.MEDIUM,
        effort_days=5.0,
        keywords=["stress test", "soak test", "performance optimization"]
    ),
}


# ============================================================================
# VENDOR SUPPORT COMPLEXITY DEFINITIONS
# ============================================================================

VENDOR_COMPLEXITY: Dict[str, ComplexityDefinition] = {
    "ACC1": ComplexityDefinition(
        code="ACC1",
        category="Access Management",
        description="Access provisioning",
        complexity=ComplexityLevel.MEDIUM,
        effort_days=3.0,
        keywords=["access", "provisioning", "permissions", "rbac", "iam"]
    ),
    "INF1": ComplexityDefinition(
        code="INF1",
        category="Infrastructure Setup",
        description="Infrastructure support - Simple",
        complexity=ComplexityLevel.MEDIUM,
        effort_days=3.0,
        keywords=["infra setup simple", "environment setup", "basic infrastructure"]
    ),
    "INF2": ComplexityDefinition(
        code="INF2",
        category="Infrastructure Setup",
        description="Infrastructure support - Hybrid",
        complexity=ComplexityLevel.MEDIUM,
        effort_days=5.0,
        keywords=["hybrid infra", "cloud setup", "hybrid environment"]
    ),
    "INF3": ComplexityDefinition(
        code="INF3",
        category="Infrastructure Setup",
        description="Infrastructure support - Complex",
        complexity=ComplexityLevel.HIGH,
        effort_days=8.0,
        keywords=["complex infra", "multi-cloud", "kubernetes setup", "platform setup"]
    ),
    "COOR1": ComplexityDefinition(
        code="COOR1",
        category="Vendor Coordination",
        description="Coordinate with vendor - Light",
        complexity=ComplexityLevel.LOW,
        effort_days=2.0,
        keywords=["vendor call", "vendor meeting", "coordination light"]
    ),
    "COOR2": ComplexityDefinition(
        code="COOR2",
        category="Vendor Coordination",
        description="Coordinate with vendor - Medium",
        complexity=ComplexityLevel.MEDIUM,
        effort_days=3.0,
        keywords=["vendor coordination", "vendor support", "external coordination"]
    ),
    "SIT1": ComplexityDefinition(
        code="SIT1",
        category="SIT Support",
        description="Support during internal SIT - Light",
        complexity=ComplexityLevel.MEDIUM,
        effort_days=5.0,
        keywords=["sit support", "system integration support", "sit testing"]
    ),
    "UAT1": ComplexityDefinition(
        code="UAT1",
        category="UAT Support",
        description="Support during internal UAT - Light",
        complexity=ComplexityLevel.LOW,
        effort_days=2.0,
        keywords=["uat support", "user acceptance support", "uat testing"]
    ),
}


# ============================================================================
# STORY POINT MAPPING
# ============================================================================

# Fibonacci-based story point mapping from effort days
EFFORT_TO_STORY_POINTS = {
    (0, 0.5): 1,
    (0.5, 1): 1,
    (1, 2): 2,
    (2, 3): 3,
    (3, 5): 5,
    (5, 8): 8,
    (8, 13): 13,
    (13, 21): 21,
    (21, float('inf')): 21,  # Cap at 21
}


def get_story_points(effort_days: float) -> int:
    """Convert effort in person days to story points using Fibonacci scale"""
    for (low, high), points in EFFORT_TO_STORY_POINTS.items():
        if low <= effort_days < high:
            return points
    return 21  # Default to max


# Team effort split ratios (as per BUSLA standard)
TEAM_EFFORT_SPLIT = {
    "software_engineering": 0.6067,  # 60.67%
    "quality_engineering": 0.2022,   # 20.22%
    "others": 0.1911,                # 19.11% (Delivery, Product, Architecture)
}

