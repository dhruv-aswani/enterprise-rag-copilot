# Support Escalation Matrix

Northstar Logistics is a fictional company. This document is part of a synthetic corpus used to demonstrate retrieval and evaluation.

Owner: Support Operations
Updated: 2026-06-30

## Support tiers

Tier 1 handles intake, account questions, and known issues with documented fixes. Tier 1 triages every new ticket within 15 minutes during support hours. Tier 2 handles configuration problems, data discrepancies, and integration debugging. Tier 3 is the engineering team responsible for the affected service.

## Escalation rules

A ticket moves to Tier 2 when the issue is reproducible, affects multiple users, or requires access Tier 1 does not have. Tier 2 escalates to Tier 3 when logs show a service defect, when a workaround is unavailable, or when the customer impact meets Sev1 or Sev2 criteria. Escalations include the tenant id, reproduction steps, and the request id from the failing call.

## Severity matrix

Sev1 covers a full outage or data loss. Sev2 covers a major feature unavailable for many users. Sev3 covers a single-user blocker with a workaround. Sev4 covers questions and cosmetic defects. Severity is set by impact, not by customer seniority. A customer may request an upgrade, but the support lead makes the final call.

## Handoff quality

Every handoff must include what was tried, what changed recently, and the current customer sentiment. Screenshots without timestamps are not acceptable evidence. The receiving tier acknowledges the handoff in the ticket within 10 minutes.

## Customer updates

The ticket owner sends an update at least once per business day for open Sev2 tickets. Sev1 tickets follow the incident communication cadence. Internal notes are never pasted directly to customers; customer-facing updates use the approved template.
