# A valid citation can still answer the wrong question

**Who can delete audit logs?** The service answered that audit logs are retained for 400 days in immutable storage. The [source](../data/corpus/security_policy.md) supports that sentence. It says nothing about who has permission to delete them.

This slipped through a suite that passed 15/15. Its two refusal cases ask about CEO pay and Tokyo headcount, both far from the policy text. The harder question shares words with a relevant paragraph.

## Experiment

I kept the 13 answerable cases from the original suite and added six questions whose answers are absent from the ten synthetic policies. They ask about deletion rights, export fees, payroll log retention, historical uptime, the start date of a policy and API pricing. I ran the extractive service with four retrieved chunks per question, varying only the minimum weighted query coverage.

| Minimum coverage | Answerable cases passing | Unsupported questions refused |
| --- | ---: | ---: |
| 0.45 (default) | 13/13 | 3/6 |
| 0.60 | 11/13 | 4/6 |
| 0.75 | 5/13 | 6/6 |
| 0.90 | 4/13 | 6/6 |
| 1.00 | 4/13 | 6/6 |

An answerable case must return the expected terms and cite only expected documents. An unsupported question passes when the service declines to answer. These checks use the existing [evaluator](../scripts/run_eval.py). The new questions are a deliberately difficult diagnostic sample, too small to estimate a production error rate.

## Decision

Keep the default unchanged for now. Moving from 0.45 to 0.75 eliminated three unsupported answers at the cost of eight previously passing answers. A team using the tool for access decisions might choose that trade-off, but it would still need a broader evaluation.

Next I would test pairs of questions about the same subject with different intents. For example, compare retention duration with deletion authority. Check whether the cited passage supplies the requested fact, then evaluate on unseen pairs before changing the default.

## Reproduce offline

After installing the [project dependencies](../README.md), run from the repository root.

```bash
python scripts/refusal_study.py
```

The [script](../scripts/refusal_study.py) prints both counts and the exact questions answered in error. It uses extractive mode even if a model key is configured. It leaves the original regression results untouched.
