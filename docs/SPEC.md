# The claims pilot

From the head of claims operations at UnderCover Travel Insurance.

## How claims work today

UnderCover sells travel insurance on three plans: Economy, Premium and First. Our three claims handlers work through a queue of claims by hand. For each claim, a handler reads the customer's story and documents and checks them against the policy and our policy wording. Then they approve the claim with a payout, decline it or refer it. A claim is referred when it needs someone's judgment or more information, as the claims manual explains.

## The pilot

We want an AI agent, the UnderCover Agent, to work the queue the way a handler does. For each claim it should:

- read the claim, the customer's policy and claim history, and the policy wording
- approve, decline or refer the claim
- work out the payout when it approves
- explain the decision in two or three sentences, along with the relevant section of the policy

Our goal is to handle claims straight through, as accurately as our handlers do.

## What the team needs to see

- The queue, with where each claim stands: waiting, in progress, waiting for sign-off or decided.
- A count of claims in each of those states, at the top of the queue, so we can see the workload at a glance.
- Each claim in full, with the agent's decision and its reasons.
- What the agent is doing on a claim while it works, step by step, in a box that can be opened and closed so the detail is there when we want it and out of the way when we don't.
- The agent's instructions, read only.

## Moving between pages

- The queue, each claim and the instructions each have their own address.
- Reloading keeps the same page.
- The browser's back button returns to the page the person saw before.
- The browser's forward button only reverses a back. If the person hasn't gone back, forward does nothing.
- Back and forward never move to the next claim in the queue, and never change a claim.

For example:

1. The person opens the queue and sees the queue.
2. They select CLM-1001 and see CLM-1001.
3. They press back and see the queue.
4. They press forward and see CLM-1001 again.

## When the agent can't start or connect

The agent does the main work of the pilot, so the team must see at once when it isn't working.

- The dashboard has an agent status field in its title row, where it can't be confused with other fields.
- The field says "Disconnected" before the agent's first run, and again after a run ends.
- While the agent is running and the model is answering, the field says "Connected".
- When there is a problem, the field says "Can't connect" in white text on a red background. "Can't connect" is used only for problems.
- "Can't connect" is an obvious alert on the dashboard, not a popup.
- The status changes to "Can't connect" when the agent can't use the model, for example because of a network error, a rejected key, a model that is wrong or unavailable, or no tokens or credit left. It changes back to "Connected" when a connection next succeeds.
- "Can't connect" stays after the agent stops, until a connection next succeeds, so the team doesn't miss it.
- A short message beside "Can't connect" gives the reason, such as "No credit left".
- The status changes on the dashboard as soon as the result of a model call is known.

## Rules

- A payout over $1,000 needs a handler's sign-off. The agent can approve such a claim, but the payment waits until a handler signs off. The system must block the payment until then, even if the agent tries to pay.
- Decisions follow the policy wording.
- If a claim can't be finished, it goes back to its original state.
- Our handlers' own decisions on these claims are in `data/evals/`. We use them to check the agent's work. The agent must never see them.
- Amounts are in US dollars.

## Our records

Everything is in `data/`, described in `data/README.md`: the claims queue, the policies, the customers, the plans, the handlers, the policy wording and the claims manual. The held-out claims in `data/evals/` are for checking the agent later and stay out of the queue.

## Not for now

- The claims manual. For the pilot, the agent works from the policy wording alone.
- No sign-in. Everyone who uses the screens sees everything.
- No real payments.
- No messages to customers.