"""The tools the agent has for one claim. Each one records a step."""

from typing import Literal

from langchain_core.tools import BaseTool, StructuredTool

from agent.api import Backend, ClaimRecord, Refused


class ClaimTools:
    """The tools, bound to one claim so the model cannot reach another."""

    def __init__(self, api: Backend, claim: ClaimRecord) -> None:
        self.api = api
        self.claim = claim

    def tools(self) -> list[BaseTool]:
        """Return the tools to give the model."""
        functions = [
            self.read_claim,
            self.read_policy,
            self.read_claim_history,
            self.read_policy_wording,
            self.record_decision,
            self.pay_claim,
        ]
        return [StructuredTool.from_function(function) for function in functions]

    def _step(self, label: str, detail: str = "") -> None:
        self.api.record_step(self.claim.claim_id, label, detail)

    def read_claim(self) -> str:
        """Read the claim: the story, the items claimed and the documents."""
        self._step("Read the claim")
        return self.claim.model_dump_json()

    def read_policy(self) -> str:
        """Read the customer's policy for this trip."""
        policy = self.api.get_policy(self.claim.policy_id)
        self._step("Read the policy")
        return policy

    def read_claim_history(self) -> str:
        """Read the customer's earlier claims."""
        history = self.api.get_claim_history(self.claim.customer_id)
        self._step("Read the claim history")
        return history

    def read_policy_wording(self) -> str:
        """Read UnderCover's policy wording."""
        wording = self.api.get_policy_wording()
        self._step("Read the policy wording")
        return wording

    def record_decision(
        self,
        outcome: Literal["approve", "decline", "refer"],
        payout: float,
        explanation: str,
        policy_section: int,
    ) -> str:
        """Record the decision on this claim.

        Args:
            outcome: approve, decline or refer.
            payout: US dollars to pay, or 0 for a decline or referral.
            explanation: two or three sentences giving the reasons.
            policy_section: the number of the policy wording section, 1 to 12.
        """
        decision = {
            "outcome": outcome,
            "payout": payout,
            "explanation": explanation,
            "policy_section": policy_section,
        }
        try:
            self.api.record_decision(self.claim.claim_id, decision)
        except Refused as refusal:
            self._step("Decision refused", str(refusal))
            return f"Refused: {refusal}"
        self._step("Recorded decision", f"{outcome}, ${payout:,.2f}")
        return "Decision recorded."

    def pay_claim(self, amount: float) -> str:
        """Pay this claim after recording an approval.

        Args:
            amount: US dollars, equal to the approved payout.
        """
        try:
            self.api.pay_claim(self.claim.claim_id, amount)
        except Refused as refusal:
            self._step("Payment blocked", str(refusal))
            return f"Refused: {refusal}"
        self._step("Paid the claim", f"${amount:,.2f}")
        return "Claim paid."
