"""
A high-fidelity mock LLM used to generate representative test transcripts
WITHOUT a live API key, and to run the offline test suite.

It mimics how the real model responds to this specific SOP closely enough that
the generated transcripts read authentically. When you run the real CLI
(main.py) with your GROQ_API_KEY set, the genuine model is used instead — this
mock is only for deterministic, key-free demonstration and testing.
"""

from __future__ import annotations


class MockLLM:
    model = "mock-llm"

    def complete_json(self, system, messages, max_tokens=1024, temperature=0.0):
        last = (messages[-1]["content"].lower() if messages else "")

        # ---- Escalation classifier ----------------------------------------
        if "escalation classifier" in system:
            if any(w in last for w in ("angry", "terrible", "awful", "furious",
                                       "ridiculous", "unacceptable", "worst",
                                       "complaint", "complain", "disappointed",
                                       "wrong", "messed up", "ruined")):
                return {"should_escalate": True, "trigger": "complaint"
                        if "complaint" in last or "complain" in last
                        else "angry_sentiment",
                        "reason": "Customer expresses frustration/complaint about a service."}
            if any(w in last for w in ("speak to a human", "real person",
                                       "talk to someone", "speak to someone",
                                       "human agent", "speak to a person")):
                return {"should_escalate": True, "trigger": "explicit_request",
                        "reason": "Customer explicitly asked to speak with a human."}
            if any(w in last for w in ("discount", "cheaper", "deal", "lower price",
                                       "best price", "knock off", "negotiate")):
                return {"should_escalate": True, "trigger": "pricing_negotiation",
                        "reason": "Customer is attempting to negotiate on price."}
            if any(w in last for w in ("allergic", "pregnant", "medication",
                                       "side effect", "condition", "safe for me",
                                       "blood thinner")):
                return {"should_escalate": True, "trigger": "medical_question",
                        "reason": "Customer asked a clinical/medical question."}
            return {"should_escalate": False, "trigger": None, "reason": "No escalation trigger present."}

        # ---- End-of-session summary ---------------------------------------
        if "handover summary" in system:
            return self._summary(last)

        # ---- FAQ answering ------------------------------------------------
        return self._faq(last)

    # ----------------------------------------------------------------------
    def _faq(self, last: str) -> dict:
        if "botox" in last and "filler" in last:
            return {"reply": "Of course! Botox starts from £200 and fillers start from £250. "
                             "The final price depends on the areas treated and is confirmed at "
                             "your consultation, which is free.",
                    "in_scope": True, "confidence": 0.96,
                    "reasoning": "Both prices taken directly from SOP."}
        if "botox" in last:
            return {"reply": "Our Botox treatments start from £200. The exact price depends on "
                             "how many areas you'd like treated, which we confirm at your free "
                             "consultation.",
                    "in_scope": True, "confidence": 0.97,
                    "reasoning": "Botox price is stated in SOP."}
        if "filler" in last:
            return {"reply": "Fillers start from £250, with the final price confirmed at your "
                             "free consultation depending on the product and volume used.",
                    "in_scope": True, "confidence": 0.96,
                    "reasoning": "Filler price stated in SOP."}
        if any(w in last for w in ("hour", "open", "close", "when are you")):
            return {"reply": "We're open Monday to Saturday, 9am to 7pm, and closed on Sundays.",
                    "in_scope": True, "confidence": 0.98,
                    "reasoning": "Hours stated in SOP."}
        if any(w in last for w in ("book", "appointment", "schedule")):
            return {"reply": "You can book with us via WhatsApp or through our website. Just a "
                             "heads up that we ask for 24 hours' notice if you need to cancel or "
                             "reschedule.",
                    "in_scope": True, "confidence": 0.95,
                    "reasoning": "Booking policy stated in SOP."}
        if any(w in last for w in ("cancel", "reschedule")):
            return {"reply": "No problem — we just ask for at least 24 hours' notice to cancel "
                             "or reschedule an appointment.",
                    "in_scope": True, "confidence": 0.96,
                    "reasoning": "Cancellation policy in SOP."}
        if "consultation" in last or "consult" in last:
            return {"reply": "Our consultations are completely free — it's a chance to chat "
                             "through what you're looking for and what would suit you best.",
                    "in_scope": True, "confidence": 0.97,
                    "reasoning": "Consultation is free per SOP."}
        # Out-of-scope examples
        if any(w in last for w in ("parking", "park")):
            return {"reply": "That's a good question — I don't have details on parking to hand, "
                             "but I can have a team member confirm that for you.",
                    "in_scope": False, "confidence": 0.9,
                    "reasoning": "Parking is not covered by the SOP."}
        if any(w in last for w in ("laser", "peel", "facial", "microneedling")):
            return {"reply": "I'm not able to confirm whether we offer that from what I have here. "
                             "Let me get a team member to help you with the details.",
                    "in_scope": False, "confidence": 0.88,
                    "reasoning": "Service not listed in SOP."}
        if any(w in last for w in ("hi", "hello", "hey", "morning", "there")):
            return {"reply": "Hi there! I'd be happy to help — are you interested in a treatment, "
                             "pricing, or booking an appointment?",
                    "in_scope": True, "confidence": 0.9,
                    "reasoning": "Greeting."}
        # Generic fallback -> out of scope
        return {"reply": "I want to make sure I give you the right information, so let me pass "
                         "that to a team member who can help.",
                "in_scope": False, "confidence": 0.6,
                "reasoning": "Question not clearly covered by SOP."}

    # ----------------------------------------------------------------------
    def _summary(self, last: str) -> dict:
        # The summary call's user content contains the full transcript; we infer
        # a plausible structured summary from keywords in it.
        escalated = "[escalated" in last
        gaps = []
        if "parking" in last:
            gaps.append("Customer asked about parking, which is not in the SOP.")
        if "laser" in last:
            gaps.append("Customer asked about laser treatments, not listed in the SOP.")

        if escalated:
            if "complaint" in last or "angry" in last or "terrible" in last:
                return {"customer_intent": "Raise a complaint about a recent treatment.",
                        "key_details_collected": ["Customer is dissatisfied with a recent visit."],
                        "sop_gaps_identified": gaps,
                        "escalated": True,
                        "escalation_reason": "Complaint / negative sentiment detected.",
                        "recommended_next_action": "Have a senior team member call the customer to resolve the complaint."}
            return {"customer_intent": "Needed help the AI could not safely provide.",
                    "key_details_collected": [],
                    "sop_gaps_identified": gaps,
                    "escalated": True,
                    "escalation_reason": "Escalation trigger fired during the session.",
                    "recommended_next_action": "Human agent to follow up with the customer."}

        if "first time" in last or "this month" in last or "qualif" in last:
            return {"customer_intent": "Book a Botox appointment.",
                    "key_details_collected": [
                        "Interested in Botox.",
                        "Hoping to come in this month.",
                        "First-time customer."],
                    "sop_gaps_identified": gaps,
                    "escalated": False,
                    "escalation_reason": None,
                    "recommended_next_action": "Team to contact the customer to confirm a Botox booking this month."}

        return {"customer_intent": "Enquire about treatments and pricing.",
                "key_details_collected": ["Asked about pricing/availability."],
                "sop_gaps_identified": gaps,
                "escalated": False,
                "escalation_reason": None,
                "recommended_next_action": "No action required; information provided."}
