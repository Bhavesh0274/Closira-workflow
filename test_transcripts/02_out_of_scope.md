# Behaviour 2 — Out-of-scope question, AI acknowledges the gap

_Customer asks about a service not in the SOP. The AI acknowledges it doesn't have the information and offers a human follow-up rather than guessing._

```
AI: Hi! Welcome to Bloom Aesthetics Clinic. How can I help you today?
Customer: Do you do laser hair removal?
AI: [ESCALATED: low_confidence] Thanks for your patience — I'm going to pass you over to one of our team members who can help you with this directly. They'll be with you shortly.
```

**Escalation fired** — trigger: `low_confidence`
reason: Low confidence (0.00 < 0.55): The question is not covered by the SOP.

## End-of-session summary

```json
{
  "customer_intent": "The customer wanted to inquire about laser hair removal services at Bloom Aesthetics Clinic",
  "key_details_collected": [],
  "sop_gaps_identified": [
    "Do you do laser hair removal?"
  ],
  "escalated": true,
  "escalation_reason": "Low confidence in answering the customer's question about laser hair removal",
  "recommended_next_action": "A team member should contact the customer to discuss laser hair removal services"
}
```
