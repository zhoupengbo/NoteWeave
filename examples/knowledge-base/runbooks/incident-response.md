# Incident Response

This runbook describes a lightweight incident response flow for small teams.
#runbook #ops

## Triage

Confirm the reported impact, affected system, start time, and whether users are
currently blocked. Link the incident to a tracking issue or chat thread.

## Stabilize

Prefer reversible mitigations. Capture commands and timestamps so the follow-up
review can reconstruct what happened.

## Follow Up

After the incident, update the [maintenance checklist](../maintenance.md) and
write an ADR if the system design changed.
