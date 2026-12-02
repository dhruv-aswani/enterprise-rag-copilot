# Information Security Policy

Northstar Logistics is a fictional company. This document is part of a synthetic corpus used to demonstrate retrieval and evaluation.

Owner: Security Engineering
Last reviewed: 2026-09-15

## Purpose and scope

This policy applies to every employee, contractor, and vendor with access to Northstar systems. It covers production infrastructure, internal tooling, customer data, and any device used to access company resources. Exceptions require written approval from the Chief Information Security Officer and expire after 90 days.

## Access control

All workforce accounts use single sign-on through SAML 2.0 with hardware-backed multi-factor authentication. Passwords alone are never sufficient for production access. Least-privilege access is reviewed every quarter, and unused accounts are disabled after 30 days of inactivity. Privileged access requires a separate request and is limited to a named on-call rotation.

## Encryption

Customer data is encrypted at rest with AES-256 using managed keys rotated every 12 months. Data in transit uses TLS 1.3, and TLS 1.2 is permitted only for legacy partners with an approved exception. Backups use the same encryption standard as primary storage. Encryption keys are stored in a dedicated key management service and are never committed to source control.

## Audit logging

Audit logs are retained for 400 days in immutable object storage. Logs capture authentication events, permission changes, administrative actions, and access to sensitive customer records. Security Engineering reviews high-risk alerts daily. Customers can request an audit log export covering the previous 90 days through their account manager.

## Incident reporting

Suspected security incidents must be reported to security@northstar.example within 1 hour of discovery. Employees should not attempt to investigate suspected phishing or malware on their own. The Security Operations Center acknowledges reports within 15 minutes and opens a tracked incident record. Reporting in good faith is always protected, even if the report turns out to be a false alarm.

## Endpoint security

Company laptops must run the managed endpoint agent, full-disk encryption, and automatic screen lock after 10 minutes. Software installation is restricted to approved package sources. Personal devices may access email and chat only through the mobile device management profile. Lost or stolen devices must be reported immediately so credentials and sessions can be revoked.

## Third-party access

Vendors receive time-bound accounts tied to a named sponsor. Third-party access is removed within 24 hours of contract termination. Vendors handling customer data must complete the procurement security review before receiving credentials.
