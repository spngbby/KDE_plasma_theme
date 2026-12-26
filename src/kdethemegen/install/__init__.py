"""Install a generated theme into Plasma user configuration."""

from .apply import InstallOutcome, execute_plan, install, sync_panel_opacity
from .plan import InstallCopy, InstallPlan, PlanCommand, build_plan
from .login import LoginPlan, build_login_plan, greeter_config

__all__ = [
    "InstallCopy",
    "InstallOutcome",
    "InstallPlan",
    "LoginPlan",
    "PlanCommand",
    "build_login_plan",
    "build_plan",
    "execute_plan",
    "greeter_config",
    "install",
    "sync_panel_opacity",
]
