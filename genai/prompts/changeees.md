# Prompt Version History

## v1 (initial)
Basic system prompt, no examples. Eval baseline: avg_diff=0.72, resolution_accuracy=100%

## v2
Added explicit instruction to be strict on negative/unresolved calls, with concrete example.
Reason: v1 was systematically over-scoring negative calls (3 of top-5 worst predictions were 
negative calls scored 1.4-1.8 points too high).
Eval result: avg_diff=1.85, resolution_accuracy=100%
Regression: strictness instruction over-generalized — model started under-scoring genuinely 
good calls (clustering at 5 instead of 8-9), since it had no positive example to counterbalance 
the negative one.

## v3
Added a matching positive-call example (8-10 range) and a neutral/mixed tier (4-7), plus an 
explicit instruction not to compress scores toward the middle. Goal: stop the negative-example 
strictness from bleeding into positive-call scoring.
Reason: v2's one-sided example set caused good calls to be scored too low.
Result: fixed the under-scoring, but introduced the opposite bias — model started defaulting 
to 10 for most resolved/positive calls instead of a spread across 8-10.

## v4 (current)
Narrowed the positive-call default to 8-9, and reserved 10 for exceptional calls only 
(proactive extra help, above-policy gesture, or explicit customer praise), with concrete criteria.
Reason: v3 treated 10 as the default ceiling for any resolved call instead of a rare outlier.
Eval result: avg_diff=0.55, resolution_accuracy=100%
Best result so far — improved on the v1 baseline (0.72) while keeping resolution accuracy at 100%.