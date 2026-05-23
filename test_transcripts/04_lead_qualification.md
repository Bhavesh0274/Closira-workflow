# Behaviour 4 — Lead qualification

_Customer wants to book. The AI asks the structured qualification questions and produces a qualification summary of the collected details._

```
AI: Hi! Welcome to Bloom Aesthetics Clinic. How can I help you today?
Customer: Hi, I'd like to book an appointment for Botox
AI: You can book an appointment for Botox via our website or WhatsApp. We'll be happy to arrange a consultation to discuss your treatment options.

To help get you booked in, may I ask a couple of quick questions? Which treatment are you most interested in — Botox, fillers, or a free consultation?
Customer: Botox please
AI: Roughly when were you hoping to come in (this week, this month, or just exploring for now)?
Customer: Sometime this month would be great
AI: Have you had this treatment before, or would this be your first time with us?
Customer: It would be my first time
AI: Brilliant, thank you! I've noted your details and the team will be in touch to confirm your booking. Is there anything else I can help with in the meantime?
```

## End-of-session summary

```json
{
  "customer_intent": "The customer wanted to book an appointment for Botox at Bloom Aesthetics Clinic.",
  "key_details_collected": [
    "Service interest: Botox",
    "Preferred timing: This month",
    "First-time customer"
  ],
  "sop_gaps_identified": [],
  "escalated": false,
  "escalation_reason": null,
  "recommended_next_action": "The team should contact the customer to confirm their booking and arrange a consultation to discuss Botox treatment options."
}
```
