# API Limits and Conventions

Northstar Logistics is a fictional company. This document is part of a synthetic corpus used to demonstrate retrieval and evaluation.

Owner: Platform Engineering
Version: 2.4

## Rate limits

The public API allows 600 requests per minute per tenant. Short bursts of up to 1,200 requests per minute are tolerated for 10 seconds. When a client exceeds the limit, the API returns HTTP 429 with a Retry-After header in seconds. Rate limits are enforced per tenant, not per user, so one noisy integration can affect the whole account.

## Request size

The maximum request payload is 10 MB. File uploads use a separate multipart endpoint with a 100 MB limit. Requests above the limit are rejected with HTTP 413 before authentication is evaluated. Compressed request bodies are not supported.

## Idempotency

POST requests that create or update resources accept an Idempotency-Key header. Idempotency keys remain valid for 24 hours. Replaying the same key with the same body returns the original response. Replaying the same key with a different body returns HTTP 409.

## Pagination

List endpoints use cursor pagination. The default page size is 50 records and the maximum is 100. Responses include a next_cursor value; an empty cursor means the end of the result set. Cursors expire after 15 minutes. Offset pagination is deprecated and will be removed in version 3.

## Versioning and deprecation

Breaking changes require a new major version. Deprecated fields remain available for 180 days after the deprecation notice. Clients should send the API version in the path, for example /v2/tickets. The current version is v2 and v1 is in maintenance mode.

## Error format

Errors return a JSON object with code, message, and request_id. The request_id is the fastest way to trace a failure with support. Do not retry 4xx errors except 429; retry 5xx errors with exponential backoff and jitter.
