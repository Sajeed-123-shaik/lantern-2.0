"""Honest AWS integration adapters (DynamoDB, Bedrock, Location Service, SNS).

Rule: Never pretend an AWS service is connected when credentials or resources are
absent. Probe actual environment configuration and boto3 credentials; when
unavailable, run explicitly labelled local fallback paths.
"""

from __future__ import annotations

import logging
import os
from datetime import datetime, timezone
from decimal import Decimal
from typing import Any, Dict, List, Optional

import boto3
from botocore.exceptions import BotoCoreError, ClientError, NoCredentialsError

logger = logging.getLogger("lantern.aws")


def _truthy(val: Optional[str]) -> bool:
    return (val or "").strip().lower() in ("1", "true", "yes", "on")


def _to_dynamo_safe(obj: Any) -> Any:
    if isinstance(obj, float):
        if obj == float("inf") or obj == float("-inf"):
            return "INF"
        return Decimal(str(round(obj, 4)))
    if isinstance(obj, dict):
        return {str(k): _to_dynamo_safe(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [_to_dynamo_safe(v) for v in obj]
    return obj


class AWSIntegrationManager:
    """Manages optional AWS SDK calls with graceful local fallback."""

    def __init__(self) -> None:
        self.enabled: bool = _truthy(os.getenv("LANTERN_ENABLE_AWS", "false"))
        self.region: str = os.getenv("AWS_REGION") or os.getenv("AWS_DEFAULT_REGION") or ""
        self.dynamodb_table: str = os.getenv("LANTERN_DYNAMODB_TABLE", "").strip()
        self.bedrock_model_id: str = os.getenv(
            "LANTERN_BEDROCK_MODEL_ID", "anthropic.claude-3-haiku-20240307-v1:0"
        ).strip()
        self.bedrock_enabled: bool = _truthy(os.getenv("LANTERN_ENABLE_BEDROCK", "false"))
        self.location_map_name: str = os.getenv("LANTERN_LOCATION_MAP_NAME", "").strip()
        self.location_calculator: str = os.getenv("LANTERN_LOCATION_ROUTE_CALCULATOR", "").strip()
        self.sns_topic_arn: str = os.getenv("LANTERN_SNS_TOPIC_ARN", "").strip()

        self._session = boto3.Session(region_name=self.region or None)
        self._has_credentials = self._detect_credentials()
        self._last_dynamo_error: Optional[str] = None
        self._last_bedrock_error: Optional[str] = None
        self._last_sns_error: Optional[str] = None

    def _detect_credentials(self) -> bool:
        try:
            creds = self._session.get_credentials()
            return creds is not None and bool(creds.access_key)
        except Exception:
            return False

    def get_status_report(self) -> List[Dict[str, Any]]:
        """Return accurate connection status for each AWS service."""
        has_region = bool(self.region)
        can_aws = self.enabled and self._has_credentials and has_region

        dynamo_connected = can_aws and bool(self.dynamodb_table) and self._last_dynamo_error is None
        bedrock_connected = can_aws and self.bedrock_enabled and bool(self.bedrock_model_id) and self._last_bedrock_error is None
        location_connected = can_aws and bool(self.location_map_name or self.location_calculator)
        sns_connected = can_aws and bool(self.sns_topic_arn) and self._last_sns_error is None

        reason_base = (
            "LANTERN_ENABLE_AWS is false"
            if not self.enabled
            else ("AWS credentials not found in environment/IAM" if not self._has_credentials else "AWS_REGION not configured")
        )

        return [
            {
                "service": "Amazon DynamoDB",
                "mode": "CONNECTED" if dynamo_connected else "LOCAL_FALLBACK",
                "configured": bool(self.dynamodb_table),
                "detail": (
                    f"Persisting decisions to table '{self.dynamodb_table}' ({self.region})."
                    if dynamo_connected
                    else (
                        self._last_dynamo_error
                        or (f"Using in-memory state store ({reason_base})." if not can_aws else "LANTERN_DYNAMODB_TABLE not set; using in-memory store.")
                    )
                ),
            },
            {
                "service": "Amazon Bedrock",
                "mode": "CONNECTED" if bedrock_connected else "LOCAL_FALLBACK",
                "configured": self.bedrock_enabled,
                "detail": (
                    f"Generating customer prose via model '{self.bedrock_model_id}' ({self.region})."
                    if bedrock_connected
                    else (
                        self._last_bedrock_error
                        or "Using deterministic local message template generator (Bedrock disabled or credentials absent)."
                    )
                ),
            },
            {
                "service": "Amazon Location Service",
                "mode": "CONNECTED" if location_connected else "LOCAL_FALLBACK",
                "configured": bool(self.location_map_name or self.location_calculator),
                "detail": (
                    f"Map '{self.location_map_name}' / Calculator '{self.location_calculator}' configured."
                    if location_connected
                    else "Using explicitly labelled local simulated Meridian Metro city map & corridor matrix."
                ),
            },
            {
                "service": "Amazon SNS",
                "mode": "CONNECTED" if sns_connected else "LOCAL_FALLBACK",
                "configured": bool(self.sns_topic_arn),
                "detail": (
                    f"Publishing alerts to SNS topic '{self.sns_topic_arn}'."
                    if sns_connected
                    else "Notifications generated in LOCAL_PREVIEW mode only (not transmitted externally)."
                ),
            },
        ]

    def persist_decision(self, decision_payload: Dict[str, Any]) -> Dict[str, Any]:
        """Persist an optimization decision to DynamoDB if configured, else no-op locally."""
        if not (self.enabled and self._has_credentials and self.region and self.dynamodb_table):
            return {"persisted": False, "backend": "LOCAL_MEMORY"}

        try:
            dynamodb = self._session.resource("dynamodb", region_name=self.region)
            table = dynamodb.Table(self.dynamodb_table)
            item = _to_dynamo_safe(
                {
                    "pk": f"DECISION#{decision_payload['decision_id']}",
                    "sk": datetime.now(timezone.utc).isoformat(),
                    **decision_payload,
                }
            )
            table.put_item(Item=item)
            self._last_dynamo_error = None
            return {"persisted": True, "backend": "DYNAMODB", "table": self.dynamodb_table}
        except (ClientError, BotoCoreError, NoCredentialsError) as exc:
            logger.warning("DynamoDB persistence failed, using local state: %s", exc)
            self._last_dynamo_error = f"DynamoDB error: {type(exc).__name__}"
            return {"persisted": False, "backend": "LOCAL_MEMORY", "error": str(exc)}

    def generate_notification_with_bedrock(
        self,
        parcel_id: str,
        customer_name: str,
        previous_eta_clock: str,
        updated_eta_clock: str,
        reason: str,
    ) -> Optional[str]:
        """Invoke Amazon Bedrock Converse API with strict fact-grounding guardrails."""
        if not (
            self.enabled
            and self.bedrock_enabled
            and self._has_credentials
            and self.region
            and self.bedrock_model_id
        ):
            return None

        prompt = (
            "Write a concise, polite 2-sentence customer delivery update SMS/email based ONLY on these verified facts. "
            "Do NOT change the parcel ID, customer name, or delivery times, and do NOT invent any extra details.\n"
            f"- Parcel ID: {parcel_id}\n"
            f"- Customer: {customer_name}\n"
            f"- Previous Estimated Arrival: {previous_eta_clock}\n"
            f"- Updated Estimated Arrival: {updated_eta_clock}\n"
            f"- Verified Reason: {reason}\n"
        )
        try:
            client = self._session.client("bedrock-runtime", region_name=self.region)
            response = client.converse(
                modelId=self.bedrock_model_id,
                messages=[{"role": "user", "content": [{"text": prompt}]}],
                inferenceConfig={"maxTokens": 140, "temperature": 0.2},
            )
            text = (
                response.get("output", {})
                .get("message", {})
                .get("content", [{}])[0]
                .get("text", "")
                .strip()
            )
            # Guardrail: verify Bedrock did not alter parcel_id or updated ETA
            if not text or parcel_id not in text or updated_eta_clock not in text:
                logger.warning(
                    "Bedrock response failed fact-grounding check for %s; falling back to verified template.",
                    parcel_id,
                )
                return None
            self._last_bedrock_error = None
            return text
        except (ClientError, BotoCoreError, NoCredentialsError) as exc:
            logger.warning("Bedrock invocation failed, falling back to local generator: %s", exc)
            self._last_bedrock_error = f"Bedrock error: {type(exc).__name__}"
            return None

    def publish_sns_notification(self, subject: str, message: str) -> bool:
        """Publish to Amazon SNS only when configured and explicitly requested."""
        if not (self.enabled and self._has_credentials and self.region and self.sns_topic_arn):
            return False
        try:
            sns = self._session.client("sns", region_name=self.region)
            sns.publish(TopicArn=self.sns_topic_arn, Subject=subject[:100], Message=message)
            self._last_sns_error = None
            return True
        except (ClientError, BotoCoreError, NoCredentialsError) as exc:
            logger.warning("SNS publish failed: %s", exc)
            self._last_sns_error = f"SNS error: {type(exc).__name__}"
            return False
