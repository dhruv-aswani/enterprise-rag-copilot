# Incident Response Runbook

Northstar Logistics is a fictional company. This document is part of a synthetic corpus used to demonstrate retrieval and evaluation.

Owner: Reliability Engineering
Last tested: 2026-10-08

## Severity levels

Sev1 means a full outage, confirmed data loss, or a security event affecting multiple tenants. Sev2 means a major feature is unavailable for many customers or performance is severely degraded. Sev3 means a limited defect with a workaround. Sev4 covers cosmetic issues and questions.

## Response targets

Sev1 incidents must be acknowledged within 15 minutes of the page. The incident commander opens a bridge, assigns a scribe, and posts the first customer-facing update within 30 minutes. Sev2 incidents are acknowledged within 1 hour. Support engineers triage Sev3 tickets within 1 business day.

## Customer communication

For Sev1, the team posts an update every 4 hours until mitigation, even when there is no new information. Updates state customer impact, current mitigation, and the next update time. The status page is the source of truth. Account managers may share the same language but must not speculate about root cause.

## Postmortems

A blameless postmortem is due within 5 business days after a Sev1 is resolved. The document covers timeline, customer impact, detection gaps, contributing factors, and action items with named owners and due dates. Sev2 incidents require a lightweight review within 10 business days. Postmortems are reviewed in the weekly reliability meeting.

## On-call

The primary on-call rotation runs for one week and hands off every Tuesday at 10:00 IST. The secondary responder is available for escalation and does not page unless the primary fails to acknowledge within 10 minutes. Paging uses the incident tool, not direct messages. Runbooks live beside the service catalog and are tested during game days.

## Resolution and follow-up

An incident is resolved when the customer impact has stopped, not when the root cause is fully understood. Follow-up work is tracked in the engineering backlog and reviewed at the next monthly reliability review.
