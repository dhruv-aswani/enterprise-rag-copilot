# Data Retention and Deletion Policy

Northstar Logistics is a fictional company. This document is part of a synthetic corpus used to demonstrate retrieval and evaluation.

Owner: Data Governance
Effective: 2026-07-01

## Customer data retention

Customer data is retained for 24 months after contract termination unless a longer period is required by law or a documented legal hold. At the end of the retention period, data is deleted through the standard destruction workflow and the deletion is recorded in the data inventory.

## Deletion requests

A verified customer deletion request is completed within 30 days. The request must identify the tenant, the data category, and an authorized signatory. Deletion covers primary storage, search indexes, and derived analytics tables. Backups are not rewritten in place; they expire on their normal schedule.

## Backups

Encrypted backups are retained for 35 days. Restore testing is performed quarterly on a sample tenant. Backup copies are stored in a separate region and are accessible only to the platform on-call team through a break-glass procedure.

## Analytics and telemetry

Product telemetry is aggregated and pseudonymized before storage. Raw event data is retained for 13 months. Aggregated metrics may be retained indefinitely because they cannot be linked back to an individual or tenant.

## Legal hold

When Legal issues a hold, deletion is suspended for the affected records until the hold is released. The Data Governance team reviews active holds every 30 days. A hold overrides the standard retention schedule but does not expand access beyond the named legal matter.

## Personal data categories

The platform processes account identifiers, work email addresses, support ticket content, and usage metadata. Special-category data is not permitted in the support platform. Customers must not upload government identifiers, health records, or payment card data to knowledge base articles.
