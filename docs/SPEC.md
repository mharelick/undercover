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

## Error handling

A claim fails when the model call doesn't produce a usable decision. `fail` is a status, alongside approve, decline and refer. A failed claim is not a decision and never pays out. A `fail` is not a `refer`: `refer` means the model read the claim and decided a person should look at it, while `fail` means the model gave no usable answer. A failed claim has its own place in the queue, so handlers can find it.

Each failure has a description of one or two sentences in plain language, which says why it failed, for example "The agent ran out of time on this claim." The description covers the reason: the model timed out, couldn't be reached, was cut off, was blocked by the provider, gave an answer we can't read, or padded its answer with blank lines.

There are no retries. Every model gets one call per claim, as the others do.

A failure on one claim must not stop the run. The next claim is still worked.

Each claim counts once in the totals. A `fail` counts as not right, even when the handler decided refer.

## What the team needs to see

- The queue, with where each claim stands: waiting, in progress, waiting for sign-off, decided or failed.
- Each claim in full, with the agent's decision and its reasons.
- What the agent is doing on a claim while it works, step by step.
- The agent's instructions, read only.

## Rules

- A payout over $1,000 needs a handler's sign-off. The agent can approve such a claim, but the payment waits until a handler signs off. The system must block the payment until then, even if the agent tries to pay.
- Decisions follow the policy wording.
- Our handlers' own decisions on these claims are in `data/evals/`. We use them to check the agent's work. The agent must never see them.
- Amounts are in US dollars.

## Our records

Everything is in `data/`, described in `data/README.md`: the claims queue, the policies, the customers, the plans, the handlers, the policy wording and the claims manual. The held-out claims in `data/evals/` are for checking the agent later and stay out of the queue.

## Not for now

- The claims manual. For the pilot, the agent works from the policy wording alone.
- No sign-in. Everyone who uses the screens sees everything.
- No real payments.
- No messages to customers.