# North Star

Status: set (Ruling, Krish, 2026-11-29: he asked Claude to set it: "you set 3").
Owner: Krish Raja

Serves: the goal "Mindmake runs from day to day without him", which is one of Krish's goals (they are kept in ai-harness `state/goals.yaml`). An AI copy of Krish's voice and face lets him appear in more videos than he has time to record. The goal comes from this line of his Ikigai, which is his written purpose, in his own words: "A company he owns, delivered through the room."

Job: make an AI copy of Krish's voice and face, for videos and audio he has no time to record, and use it only where he has said yes.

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
