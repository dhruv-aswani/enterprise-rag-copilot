# Deployment and Release Policy

Northstar Logistics is a fictional company. This document is part of a synthetic corpus used to demonstrate retrieval and evaluation.

Owner: Platform Engineering
Last changed: 2026-11-12

## Pipeline

All services deploy through GitHub Actions. A merge to main triggers build, unit tests, container scanning, and a staging deployment. Production promotion requires a green staging run and one approval from the service owner. Manual deployments are permitted only during a declared incident.

## Canary releases

Production releases start as a canary at 10% of traffic for 30 minutes. The canary is evaluated on error rate, p95 latency, and saturation. If any signal breaches the release threshold, the pipeline halts and pages the release owner. After a clean canary, traffic moves to 50% for 15 minutes and then to 100%.

## Rollback

Every release must be rollback-safe. The target rollback time is under 5 minutes. Database migrations follow the expand-and-contract pattern so the previous application version can run against the new schema. Rollback is a pipeline action, not a manual rebuild.

## Change freeze

A change freeze applies every Friday from 14:00 IST through Monday 09:00 IST. During the freeze, only Sev1 fixes and security patches may deploy. Exceptions require approval from the engineering director and are recorded in the release log. The freeze does not apply to staging or internal tooling.

## Observability

Every service emits structured logs, metrics, and traces. Dashboards and alerts are created before the first production release. The release checklist requires a service owner, a runbook link, and a named on-call rotation.

## Database changes

Schema changes require review from the data platform team. Destructive changes such as dropping a column require a two-release deprecation window. Backfills run as separate jobs with rate limits and are monitored through the same dashboards as the service.
