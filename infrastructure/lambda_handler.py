"""AWS Lambda handler exposing the Lantern 2.0 optimization engine for event-driven runs."""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any, Dict

# Ensure backend/app is importable when packaged at repository root
BACKEND_DIR = Path(__file__).resolve().parent.parent / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.optimization.models import DisruptionType  # noqa: E402
from app.services.simulation_service import LanternServiceContainer  # noqa: E402


def handler(event: Dict[str, Any], _context: Any) -> Dict[str, Any]:
    """Handle EventBridge or API Gateway invocation for disruption optimization."""
    container = LanternServiceContainer()
    scenario_id = str(event.get("scenario_id", "SEVERE_FOG"))
    container.engine.reset(scenario_id=scenario_id)

    custom_disruption = event.get("disruption")
    if isinstance(custom_disruption, dict) and "disruption_type" in custom_disruption:
        container.engine.inject_disruption(
            disruption_type=DisruptionType(custom_disruption["disruption_type"]),
            affected_corridors=custom_disruption.get("affected_corridors"),
            speed_multiplier=custom_disruption.get("speed_multiplier"),
            description=custom_disruption.get("description"),
        )

    decision = container.optimize_and_persist(
        trigger_reason=str(event.get("trigger_reason", "AWS Lambda event trigger"))
    )
    return {
        "statusCode": 200,
        "headers": {"Content-Type": "application/json"},
        "body": json.dumps(decision.model_dump()),
    }
