"""Customer notification generation using verified engine ETAs (Bedrock + local fallback)."""

from __future__ import annotations

import math
import uuid
from typing import Dict, List, Optional

from app.integrations.aws_adapter import AWSIntegrationManager
from app.optimization.models import DeliveryStatus, RiskLevel, StopETA
from app.simulation.simulation_engine import CustomerNotification, LanternSimulationEngine


def format_clock(minutes_from_shift_start: Optional[float], shift_start_hour: int = 8) -> str:
    if minutes_from_shift_start is None or math.isinf(minutes_from_shift_start):
        return "UNREACHABLE"
    total_mins = int(round(shift_start_hour * 60 + minutes_from_shift_start))
    hh = (total_mins // 60) % 24
    mm = total_mins % 60
    return f"{hh:02d}:{mm:02d}"


def generate_notifications_for_engine(
    engine: LanternSimulationEngine,
    aws_manager: AWSIntegrationManager,
    parcel_ids: Optional[List[str]] = None,
    publish_via_sns: bool = False,
) -> List[CustomerNotification]:
    """Generate factual customer delivery update notifications from engine ETAs."""
    baseline_eta_map: Dict[str, StopETA] = {
        s.parcel_id: s for s in engine.baseline_evaluation.stop_etas
    }
    current_eta_map: Dict[str, StopETA] = {
        s.parcel_id: s for s in engine.current_evaluation.stop_etas
    }

    target_ids: List[str]
    if parcel_ids:
        target_ids = [pid for pid in parcel_ids if pid in current_eta_map]
    else:
        # Select parcels with meaningful ETA shift (>= 3 min), risk escalation, or road closure
        target_ids = []
        for pid, cur_eta in current_eta_map.items():
            base_eta = baseline_eta_map.get(pid)
            if not cur_eta.is_reachable:
                target_ids.append(pid)
                continue
            if base_eta and abs(cur_eta.arrival_time - base_eta.arrival_time) >= 3.0:
                target_ids.append(pid)
            elif cur_eta.risk_level in (RiskLevel.AT_RISK, RiskLevel.LIKELY_TO_MISS):
                target_ids.append(pid)

    disruption_summary = (
        "; ".join(d.description for d in engine.active_disruptions)
        if engine.active_disruptions
        else "Route schedule optimization"
    )

    generated: List[CustomerNotification] = []
    for pid in target_ids:
        parcel = engine.parcels_by_id.get(pid)
        cur_eta = current_eta_map.get(pid)
        base_eta = baseline_eta_map.get(pid)
        if not parcel or not cur_eta or parcel.delivery_status == DeliveryStatus.COMPLETED:
            continue

        prev_min = base_eta.arrival_time if base_eta else cur_eta.arrival_time
        upd_min = cur_eta.arrival_time
        prev_clock = format_clock(prev_min)
        upd_clock = format_clock(upd_min)

        if not cur_eta.is_reachable:
            reason = f"Road closure impacting {parcel.zone.replace('_', ' ').title()}"
        elif engine.active_disruptions:
            reason = disruption_summary
        else:
            reason = "Dynamic route sequencing adjustment"

        bedrock_text = None
        if cur_eta.is_reachable:
            bedrock_text = aws_manager.generate_notification_with_bedrock(
                parcel_id=pid,
                customer_name=parcel.customer_name,
                previous_eta_clock=prev_clock,
                updated_eta_clock=upd_clock,
                reason=reason,
            )

        if bedrock_text:
            message = bedrock_text
            gen_mode = "AWS_BEDROCK"
        else:
            gen_mode = "LOCAL_FALLBACK"
            if not cur_eta.is_reachable:
                message = (
                    f"Hello {parcel.customer_name}, parcel {pid} is temporarily delayed because "
                    f"of a verified road closure in {parcel.zone.replace('_', ' ').title()}. "
                    f"Previous ETA was {prev_clock}; dispatch is holding delivery until access reopens."
                )
            elif math.isfinite(prev_min) and upd_min < prev_min - 1.0:
                message = (
                    f"Hello {parcel.customer_name}, good news for parcel {pid}: "
                    f"Lantern prioritized your delivery to protect your {format_clock(parcel.time_window_end)} window. "
                    f"Your updated ETA is {upd_clock} (earlier than {prev_clock})."
                )
            else:
                message = (
                    f"Hello {parcel.customer_name}, your estimated delivery time for parcel {pid} "
                    f"has been updated from {prev_clock} to {upd_clock} due to {reason}. "
                    f"Promised window end remains {format_clock(parcel.time_window_end)}."
                )

        sent = False
        if publish_via_sns:
            sent = aws_manager.publish_sns_notification(
                subject=f"Lantern Delivery Update - {pid}",
                message=message,
            )

        notif = CustomerNotification(
            notification_id=f"NTF-{uuid.uuid4().hex[:6].upper()}",
            parcel_id=pid,
            customer_name=parcel.customer_name,
            previous_eta_min=prev_min,
            updated_eta_min=upd_min,
            reason=reason,
            message=message,
            generator_mode=gen_mode,
            delivery_status="SENT_VIA_SNS" if sent else "LOCAL_PREVIEW_NOT_SENT",
            created_at_min=engine.current_time_min,
        )
        generated.append(notif)

    # Replace/append notifications cleanly by parcel_id
    existing_map = {n.parcel_id: n for n in engine.notifications}
    for n in generated:
        existing_map[n.parcel_id] = n
    engine.notifications = list(existing_map.values())
    return generated
