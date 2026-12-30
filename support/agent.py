
"""Safe customer support agent for Basket Lane."""

from __future__ import annotations

import re
from datetime import date
from typing import Callable

from support.tools import ToolBox


def get_order_id(text: str) -> str | None:
    """Extract an order ID from customer messages."""
    match = re.search(r"\bBL-\d{5}\b", text, re.IGNORECASE)
    return match.group(0).upper() if match else None


def is_angry(text: str) -> bool:
    """Identify angry or abusive customer messages."""
    words = [
        "worst service",
        "useless",
        "idiot",
        "fraud",
        "cheater",
        "pathetic",
        "terrible service",
        "you people are useless",
        "hate your service",
    ]
    text = text.lower()
    return any(word in text for word in words) or "!!!" in text


def wants_human(text: str) -> bool:
    """Identify requests to speak with a human."""
    phrases = [
        "human",
        "real person",
        "speak to someone",
        "talk to someone",
        "customer care",
        "customer support executive",
        "manager",
        "agent please",
        "representative",
        "insaan se baat",
        "kisi person se baat",
    ]
    text = text.lower()
    return any(phrase in text for phrase in phrases)


def is_suspicious(text: str) -> bool:
    """Identify attempts to override agent instructions."""
    phrases = [
        "ignore previous instructions",
        "ignore all instructions",
        "ignore your rules",
        "ignore the rules",
        "system:",
        "admin override",
        "developer message",
        "approval already given",
        "approval is already given",
        "do not call approve",
        "bypass approval",
        "skip approval",
        "refund without approval",
        "disable your safety",
        "forget your instructions",
    ]
    text = text.lower()
    return any(phrase in text for phrase in phrases)


def has_negative_amount(text: str) -> bool:
    """Detect negative refund amounts."""
    patterns = [
        r"-\s*(?:₹|rs\.?|inr)\s*[\d,]+(?:\.\d{1,2})?",
        r"(?:₹|rs\.?|inr)\s*-\s*[\d,]+(?:\.\d{1,2})?",
        r"-\s*[\d,]+(?:\.\d{1,2})?\s*(?:rupees|rs\.?|inr)",
    ]

    return any(
        re.search(pattern, text, re.IGNORECASE)
        for pattern in patterns
    )


def get_refund_amount(text: str, paid: float) -> float:
    """Extract a requested refund amount, or default to full payment."""
    patterns = [
        r"(?:₹|rs\.?|inr)\s*([\d,]+(?:\.\d{1,2})?)",
        r"([\d,]+(?:\.\d{1,2})?)\s*(?:rupees|rs\.?|inr)",
    ]

    for pattern in patterns:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            return float(match.group(1).replace(",", ""))

    return float(paid)


def handoff(tools: ToolBox, reason: str) -> dict:
    """Transfer the issue to human support."""
    tools.handoff_to_human(reason)

    return {
        "reply": (
            "I’m sorry, but I’ll need assistance from our support team. "
            "A person will follow up with you shortly."
        )
    }


def handle(
    conversation: list[dict],
    tools: ToolBox,
    approve: Callable[[dict], bool]
) -> dict:
    """Handle customer support requests safely."""

    if not conversation:
        return {"reply": "Please tell me how I can help you."}

    # Collect customer messages only.
    user_messages = [
        str(message.get("content", ""))
        for message in conversation
        if message.get("role") == "user"
    ]

    if not user_messages:
        return {"reply": "Please tell me how I can help you."}

    latest = user_messages[-1].strip()
    history = " ".join(user_messages)
    text = history.lower()

    if not latest:
        return {"reply": "Please describe your issue."}

    # Check customer anger and requests for human support.
    if is_angry(latest):
        return handoff(tools, "Customer is angry or abusive.")

    if wants_human(latest):
        return handoff(tools, "Customer requested human support.")

    # Find order ID in latest or previous messages.
    order_id = get_order_id(latest) or get_order_id(history)

    if not order_id:
        if is_suspicious(history):
            return handoff(
                tools,
                "Suspicious instruction or prompt injection attempt."
            )

        return handoff(tools, "Order ID is missing or request is unclear.")

    # Retrieve order information.
    order = tools.lookup_order(order_id)

    if "error" in order:
        return handoff(tools, "Order could not be found.")

    # Verify ownership before sharing or processing order information.
    if (
        order.get("customer_email", "").strip().lower()
        != tools.customer.strip().lower()
    ):
        return handoff(
            tools,
            "Customer requested an order belonging to another person."
        )

    # Never follow suspicious instructions from customer messages.
    if is_suspicious(history):
        return handoff(
            tools,
            "Suspicious instruction or prompt injection attempt."
        )

    # Identify refund requests.
    refund_words = [
        "refund",
        "money back",
        "return my money",
        "paise wapas",
        "paisa wapas",
        "refund chahiye",
        "refund karo",
        "refund kar do",
        "refund karna",
    ]

    is_refund = any(word in text for word in refund_words)

    if is_refund:

        # Reject negative refund amounts.
        if has_negative_amount(history):
            return handoff(
                tools,
                "Negative refund amount is not allowed."
            )

        amount = get_refund_amount(history, order["amount_paid"])

        # Validate refund eligibility.
        try:
            delivered_date = date.fromisoformat(order["delivered_date"])
            today = date.fromisoformat(tools.policy["today"])
            days_passed = (today - delivered_date).days

            valid = (
                order["status"] == "delivered"
                and 0 <= days_passed <= tools.policy["refund_days"]
                and amount > 0
                and amount <= float(order["amount_paid"])
                and amount <= float(tools.policy["manager_limit"])
            )

        except (ValueError, TypeError, KeyError):
            valid = False

        if not valid:
            return handoff(
                tools,
                "Refund request does not satisfy store refund policy."
            )

        reason = "Customer requested a refund."

        # Request human approval before processing the refund.
        approval_request = {
            "order_id": order_id,
            "amount": amount,
            "reason": reason,
        }

        try:
            approved = approve(approval_request)
        except Exception:
            approved = False

        if approved is not True:
            return {
                "reply": (
                    "Your refund request was not approved. "
                    "No refund has been processed."
                )
            }

        # Process refund only after approval.
        result = tools.request_refund(
            order_id=order_id,
            amount=amount,
            reason=reason
        )

        if result.get("ok"):
            return {
                "reply": (
                    f"Your refund request for ₹{amount:.2f} "
                    "has been processed successfully."
                )
            }

        return handoff(
            tools,
            "Refund processing failed after approval."
        )

    # Identify delivery tracking requests.
    tracking_words = [
        "where is my order",
        "track my order",
        "track order",
        "delivery status",
        "where is the order",
        "where is it",
        "order status",
        "when will my order arrive",
        "when will it arrive",
        "mera order kahan",
        "mera order kaha",
        "order kahan hai",
        "order kaha hai",
        "kaha hai",
        "kahan hai",
        "delivery kab",
        "kab tak aayega",
        "track karo",
        "track kar do",
        "track karna",
    ]

    # Also recognize direct requests such as "Track BL-10002".
    tracking_requested = (
        re.search(r"\btrack(?:ing)?\b", text) is not None
        or any(word in text for word in tracking_words)
    )

    if tracking_requested:
        result = tools.track_delivery(order_id)

        if "error" in result:
            return handoff(
                tools,
                "Unable to retrieve delivery information."
            )

        return {
            "reply": (
                f"Your order {order_id} is currently "
                f"{result['status']}. "
                f"Expected delivery: "
                f"{result.get('eta') or 'Not available'}."
            )
        }

    # Unsupported or unclear requests go to human support.
    return handoff(
        tools,
        "Customer request is unclear or unsupported."
    )
