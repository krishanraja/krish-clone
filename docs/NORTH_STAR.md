# North Star

Status: set (Ruling, Krish, 2026-11-29: he asked Claude to set it: "you set 3").
Owner: Krish Raja

Serves: the goal "The company runs without him" in Krish's goals (ai-harness `state/goals.yaml`), and through it the Ikigai's "organise the mundane": Krish appears in more Make Your Mind Up pieces than he can record, through synthetic voices and likenesses he approved by the exact file.

Job: make an approved copy of Krish's voice and face, for pieces he has no time to record, used only where he said yes.

A 60 second clip of Krish that 9 in 10 people who know him cannot tell is generated, at a tenth of the cost of filming it (proposed 2026-10-29, adopted 2026-11-29).

## The number

```yaml north-star-metric
metric: "Share of blind A/B judgements by people who know Krish that cannot tell the generated clip from the real one"
unit: "%"
direction: up
target: 90
deadline: 2027-02-22
ladder_shape: linear
source: "the blind A/B pass in docs/STRATEGY.md phase 4: judges who know Krish, each shown a real and a generated 60 second clip in random order"
status: active
ladder: pending-baseline
```

## What counts

- A judgement counts when the judge picks wrong or says they cannot tell. Every judgement is kept, and the clip pair named.
- Only clips made from voices and likenesses in config/synthetic-approvals.json count, and every generation still needs Krish's yes before it spends.
