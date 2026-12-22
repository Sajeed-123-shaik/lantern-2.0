"""Risk classification engine derived strictly from calculated ETAs."""

from __future__ import annotations

import math

from app.optimization.models import RiskLevel


def classify_parcel_risk(
    arrival_time: float,
    time_window_end: float,
    risk_threshold_min: float = 12.0,
) -> RiskLevel:
    """Classify parcel delivery risk using predicted arrival vs promised deadline.

    - LIKELY-TO-MISS: predicted arrival is infinite (unreachable) or exceeds deadline.
    - AT-RISK: predicted arrival is within `risk_threshold_min` of deadline.
    - ON-TRACK: predicted arrival leaves strictly more slack than `risk_threshold_min`.
    """
    if math.isinf(arrival_time) or arrival_time > time_window_end:
        return RiskLevel.LIKELY_TO_MISS

    slack = time_window_end - arrival_time
    if slack <= risk_threshold_min:
        return RiskLevel.AT_RISK

    return RiskLevel.ON_TRACK
