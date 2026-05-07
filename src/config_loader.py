#!/usr/bin/env python3
"""
Configuration Loader for Complexity Estimator

Loads estimation parameters from estimator_config.json
Falls back to defaults if config file is missing
"""

import json
import os
from dataclasses import dataclass
from typing import Dict, Optional

CONFIG_FILE = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'estimator_config.json')


@dataclass
class TeamConfig:
    """Team configuration"""
    name: str = "Default Team"
    size: int = 6
    sprint_velocity: int = 40
    days_per_sprint: int = 10
    working_days_per_month: int = 18


@dataclass
class EstimatorConfig:
    """Complete estimator configuration"""
    team: TeamConfig
    team_effort_split: Dict[str, float]
    daily_rates_aed: Dict[str, float]
    story_point_mapping: Dict[int, Dict[str, float]]
    complexity_thresholds: Dict[str, float]
    tshirt_size_mapping: Dict[str, Dict[str, float]]
    effort_multipliers: Dict[str, float]
    confidence_thresholds: Dict[str, float]
    development_complexity_days: Dict[str, float]
    testing_complexity_days: Dict[str, float]
    vendor_support_days: Dict[str, float]


# Default configuration (used if no config file exists)
DEFAULT_CONFIG = {
    "team": {
        "name": "Default Team",
        "size": 6,
        "sprint_velocity": 40,
        "days_per_sprint": 10,
        "working_days_per_month": 18
    },
    "team_effort_split": {
        "software_engineering": 0.6067,
        "quality_engineering": 0.2022,
        "others": 0.1911
    },
    "daily_rates_aed": {
        "software_engineering": 1739.88,
        "quality_engineering": 1845.97,
        "architecture": 2652.25,
        "delivery": 2652.25,
        "devops": 2196.06
    },
    "story_point_mapping": {
        "1": {"min_days": 0, "max_days": 1},
        "2": {"min_days": 1, "max_days": 2},
        "3": {"min_days": 2, "max_days": 3},
        "5": {"min_days": 3, "max_days": 5},
        "8": {"min_days": 5, "max_days": 8},
        "13": {"min_days": 8, "max_days": 13},
        "21": {"min_days": 13, "max_days": 999}
    },
    "complexity_thresholds": {
        "low_max_days": 3,
        "medium_max_days": 6,
        "high_min_days": 6
    },
    "tshirt_size_mapping": {
        "XS": {"max_days": 1},
        "S": {"max_days": 3},
        "M": {"max_days": 5},
        "L": {"max_days": 10},
        "XL": {"min_days": 10}
    },
    "effort_multipliers": {
        "per_extra_integration": 0.2,
        "per_extra_endpoint_over_3": 0.1,
        "per_extra_screen_over_2": 0.15,
        "migration_work": 0.3,
        "infrastructure_changes": 0.2
    },
    "confidence_thresholds": {
        "gold_min": 0.8,
        "silver_min": 0.5,
        "bronze_min": 0.3
    },
    "development_complexity_days": {
        "AP1_simple_api": 1.5,
        "AP2_medium_api": 3.0,
        "AP3_complex_api": 5.0,
        "AL1_very_simple_logic": 1.0,
        "AL2_simple_logic": 2.0,
        "AL3_intermediate_logic": 3.0,
        "AL4_advanced_logic": 5.0,
        "AL5_very_complex_logic": 10.0,
        "SC1_view_only_screen": 2.0,
        "SC2_simple_ui_components": 4.0,
        "SC3_complex_components": 6.0,
        "SC4_multiple_complex_components": 8.0,
        "IN1_simple_integration": 3.0,
        "IN2_intermediate_integration": 5.0,
        "IN3_complex_integration": 8.0,
        "CF1_basic_config": 2.0,
        "CF2_complex_config": 4.0
    },
    "testing_complexity_days": {
        "AP1_api_basic": 1.0,
        "AP2_api_simple": 2.0,
        "AP3_api_medium": 3.0,
        "AP4_api_complex": 5.0,
        "UI1_ui_basic": 1.5,
        "UI2_ui_simple": 2.0,
        "UI3_ui_medium": 3.0,
        "UI4_ui_complex": 8.0,
        "HD1_hybrid_basic": 2.5,
        "HD2_hybrid_simple": 5.0,
        "HD3_hybrid_medium": 8.0,
        "HD4_hybrid_complex": 13.0,
        "DB1_database_basic": 1.5,
        "DB2_database_simple": 2.0,
        "DB3_database_medium": 3.0,
        "DB4_database_complex": 8.0
    },
    "vendor_support_days": {
        "COOR1_coordination_light": 2.0,
        "COOR2_coordination_medium": 3.0,
        "INF1_infrastructure_simple": 3.0,
        "INF2_infrastructure_hybrid": 5.0,
        "INF3_infrastructure_complex": 8.0,
        "SIT1_sit_support": 5.0,
        "UAT1_uat_support": 2.0,
        "ACC1_access_management": 3.0
    }
}


class ConfigLoader:
    """Loads and manages estimator configuration"""

    _instance: Optional['ConfigLoader'] = None
    _config: Optional[dict] = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self):
        if self._config is None:
            self._load_config()

    def _load_config(self):
        """Load configuration from file or use defaults"""
        if os.path.exists(CONFIG_FILE):
            try:
                with open(CONFIG_FILE, 'r') as f:
                    self._config = json.load(f)
                print(f"✅ Loaded estimator config from {CONFIG_FILE}")
            except Exception as e:
                print(f"⚠️ Error loading config: {e}. Using defaults.")
                self._config = DEFAULT_CONFIG.copy()
        else:
            print(f"ℹ️ Config file not found. Using defaults.")
            self._config = DEFAULT_CONFIG.copy()

    def reload(self):
        """Reload configuration from file"""
        self._config = None
        self._load_config()

    @property
    def config(self) -> dict:
        """Get the current configuration"""
        return self._config

    # Team settings
    @property
    def team_name(self) -> str:
        return self._config.get('team', {}).get('name', 'Default Team')

    @property
    def team_size(self) -> int:
        return self._config.get('team', {}).get('size', 6)

    @property
    def sprint_velocity(self) -> int:
        return self._config.get('team', {}).get('sprint_velocity', 40)

    @property
    def days_per_sprint(self) -> int:
        return self._config.get('team', {}).get('days_per_sprint', 10)

    @property
    def working_days_per_month(self) -> int:
        return self._config.get('team', {}).get('working_days_per_month', 18)

    # Team effort split
    @property
    def team_effort_split(self) -> Dict[str, float]:
        return self._config.get('team_effort_split', DEFAULT_CONFIG['team_effort_split'])

    # Daily rates
    @property
    def daily_rates_aed(self) -> Dict[str, float]:
        return self._config.get('daily_rates_aed', DEFAULT_CONFIG['daily_rates_aed'])

    # Story point mapping
    def get_story_points(self, effort_days: float) -> int:
        """Convert effort days to story points using config mapping"""
        mapping = self._config.get('story_point_mapping', DEFAULT_CONFIG['story_point_mapping'])

        for points, range_def in sorted(mapping.items(), key=lambda x: int(x[0])):
            min_days = range_def.get('min_days', 0)
            max_days = range_def.get('max_days', 999)
            if min_days <= effort_days < max_days:
                return int(points)

        return 21  # Default to max

    # Complexity thresholds
    @property
    def complexity_thresholds(self) -> Dict[str, float]:
        return self._config.get('complexity_thresholds', DEFAULT_CONFIG['complexity_thresholds'])

    # T-shirt size mapping
    @property
    def tshirt_size_mapping(self) -> Dict[str, Dict[str, float]]:
        return self._config.get('tshirt_size_mapping', DEFAULT_CONFIG['tshirt_size_mapping'])

    def get_tshirt_size(self, effort_days: float) -> str:
        """Get T-shirt size from effort days"""
        mapping = self._config.get('tshirt_size_mapping', DEFAULT_CONFIG['tshirt_size_mapping'])

        for size in ['XS', 'S', 'M', 'L', 'XL']:
            if size not in mapping:
                continue
            range_def = mapping[size]
            min_days = range_def.get('min_days', 0)
            max_days = range_def.get('max_days', 999)
            if min_days <= effort_days <= max_days:
                return size

        return 'XL'  # Default

    # Effort multipliers
    @property
    def effort_multipliers(self) -> Dict[str, float]:
        return self._config.get('effort_multipliers', DEFAULT_CONFIG['effort_multipliers'])

    # Confidence thresholds
    @property
    def confidence_thresholds(self) -> Dict[str, float]:
        return self._config.get('confidence_thresholds', DEFAULT_CONFIG['confidence_thresholds'])

    # Development complexity days
    def get_dev_complexity_days(self, code: str) -> float:
        """Get effort days for a development complexity code"""
        dev_days = self._config.get('development_complexity_days', DEFAULT_CONFIG['development_complexity_days'])

        # Try exact match first
        for key, days in dev_days.items():
            if key.startswith(code + '_') or key == code:
                return days

        # Default mapping
        defaults = {'AP1': 1.5, 'AP2': 3.0, 'AP3': 5.0, 'AL1': 1.0, 'AL2': 2.0,
                    'AL3': 3.0, 'AL4': 5.0, 'AL5': 10.0, 'SC1': 2.0, 'SC2': 4.0,
                    'SC3': 6.0, 'SC4': 8.0, 'IN1': 3.0, 'IN2': 5.0, 'IN3': 8.0,
                    'CF1': 2.0, 'CF2': 4.0}
        return defaults.get(code, 3.0)

    # Testing complexity days
    def get_test_complexity_days(self, code: str) -> float:
        """Get effort days for a testing complexity code"""
        test_days = self._config.get('testing_complexity_days', DEFAULT_CONFIG['testing_complexity_days'])

        for key, days in test_days.items():
            if key.startswith(code + '_') or key == code:
                return days

        defaults = {'AP1': 1.0, 'AP2': 2.0, 'AP3': 3.0, 'AP4': 5.0,
                    'UI1': 1.5, 'UI2': 2.0, 'UI3': 3.0, 'UI4': 8.0,
                    'HD1': 2.5, 'HD2': 5.0, 'HD3': 8.0, 'HD4': 13.0,
                    'DB1': 1.5, 'DB2': 2.0, 'DB3': 3.0, 'DB4': 8.0}
        return defaults.get(code, 2.0)

    # Vendor support days
    def get_vendor_complexity_days(self, code: str) -> float:
        """Get effort days for a vendor support complexity code"""
        vendor_days = self._config.get('vendor_support_days', DEFAULT_CONFIG['vendor_support_days'])

        for key, days in vendor_days.items():
            if key.startswith(code + '_') or key == code:
                return days

        defaults = {'COOR1': 2.0, 'COOR2': 3.0, 'INF1': 3.0, 'INF2': 5.0,
                    'INF3': 8.0, 'SIT1': 5.0, 'UAT1': 2.0, 'ACC1': 3.0}
        return defaults.get(code, 3.0)

    def get_summary(self) -> dict:
        """Get a summary of current configuration for display"""
        return {
            'team': {
                'name': self.team_name,
                'size': self.team_size,
                'sprint_velocity': self.sprint_velocity,
                'days_per_sprint': self.days_per_sprint,
                'working_days_per_month': self.working_days_per_month
            },
            'team_effort_split': self.team_effort_split,
            'daily_rates_aed': self.daily_rates_aed,
            'effort_multipliers': self.effort_multipliers,
            'config_file': CONFIG_FILE,
            'config_exists': os.path.exists(CONFIG_FILE)
        }


# Global instance
_config_loader: Optional[ConfigLoader] = None


def get_config() -> ConfigLoader:
    """Get the global configuration loader instance"""
    global _config_loader
    if _config_loader is None:
        _config_loader = ConfigLoader()
    return _config_loader


def reload_config():
    """Reload configuration from file"""
    global _config_loader
    if _config_loader:
        _config_loader.reload()
    else:
        _config_loader = ConfigLoader()


# CLI for testing
if __name__ == "__main__":
    config = get_config()

    print("\n" + "="*60)
    print("📋 ESTIMATOR CONFIGURATION")
    print("="*60)

    summary = config.get_summary()

    print(f"\n🏢 Team: {summary['team']['name']}")
    print(f"   Size: {summary['team']['size']} members")
    print(f"   Sprint Velocity: {summary['team']['sprint_velocity']} SP/sprint")
    print(f"   Days per Sprint: {summary['team']['days_per_sprint']}")
    print(f"   Working Days/Month: {summary['team']['working_days_per_month']}")

    print(f"\n👥 Team Effort Split:")
    for role, pct in summary['team_effort_split'].items():
        if not role.startswith('_'):
            print(f"   {role}: {pct*100:.1f}%")

    print(f"\n💰 Daily Rates (AED):")
    for role, rate in summary['daily_rates_aed'].items():
        if not role.startswith('_'):
            print(f"   {role}: {rate:,.2f}")

    print(f"\n📁 Config File: {summary['config_file']}")
    print(f"   Exists: {'Yes' if summary['config_exists'] else 'No (using defaults)'}")

    print("\n" + "="*60)

