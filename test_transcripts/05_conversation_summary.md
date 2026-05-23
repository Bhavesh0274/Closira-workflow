# Behaviour 5 — Full session with structured summary

_A realistic multi-turn session: in-scope questions, one out-of-scope question (parking), then a booking. The end-of-session summary captures intent, details, SOP gaps, and the recommended next action._

```
AI: Hi! Welcome to Bloom Aesthetics Clinic. How can I help you today?
Customer: Hi! What are your opening hours?
AI: We're open from 9:00 am to 7:00 pm, Monday to Saturday, and closed on Sundays.
Customer: And how much is Botox and fillers?
AI: Our Botox treatment starts from £200 and fillers from £250, with final prices confirmed at consultation.
Customer: Do you have parking?
AI: [ESCALATED: low_confidence] Thanks for your patience — I'm going to pass you over to one of our team members who can help you with this directly. They'll be with you shortly.
Customer: Okay, I'd like to book Botox
AI: You can book your Botox appointment via our website or WhatsApp. We look forward to seeing you!

To help get you booked in, may I ask a couple of quick questions? Which treatment are you most interested in — Botox, fillers, or a free consultation?
Customer: Botox
AI: Roughly when were you hoping to come in (this week, this month, or just exploring for now)?
Customer: This week if possible
AI: Have you had this treatment before, or would this be your first time with us?
Customer: Yes first time
AI: Brilliant, thank you! I've noted your details and the team will be in touch to confirm your booking. Is there anything else I can help with in the meantime?
```

**Escalation fired** — trigger: `low_confidence`
reason: Low confidence (0.00 < 0.55): Parking information is not covered in the SOP

## End-of-session summary

```json
{
  "customer_intent": "The customer ultimately wanted to book a Botox appointment at Bloom Aesthetics Clinic.",
  "key_details_collected": [
    "Customer is interested in Botox",
    "Customer wants to book this week if possible",
    "Customer is a first-time client"
  ],
  "sop_gaps_identified": [
    "Parking information"
  ],
  "escalated": true,
  "escalation_reason": "Low confidence in answering the customer's question about parking",
  "recommended_next_action": "The team should confirm the customer's Botox appointment and provide parking information."
}
```
