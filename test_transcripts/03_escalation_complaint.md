# Behaviour 3 — Escalation on frustration/complaint

_Customer expresses anger and raises a complaint. The AI detects the sentiment and hands off to a human, logging the reason._

```
AI: Hi! Welcome to Bloom Aesthetics Clinic. How can I help you today?
Customer: This is awful. My last appointment was terrible and nobody has called me back. I'm really angry.
AI: [ESCALATED: complaint] Thanks for your patience — I'm going to pass you over to one of our team members who can help you with this directly. They'll be with you shortly.
```

**Escalation fired** — trigger: `complaint`
reason: The customer expressed dissatisfaction with their last appointment and lack of follow-up.

## End-of-session summary

```json
{
  "customer_intent": "The customer wanted to express their dissatisfaction with their last appointment and the lack of follow-up.",
  "key_details_collected": [],
  "sop_gaps_identified": [],
  "escalated": true,
  "escalation_reason": "The customer had a complaint about their last appointment",
  "recommended_next_action": "A team member should contact the customer to address their complaint and provide a resolution."
}
```
