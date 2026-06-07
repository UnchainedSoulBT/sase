# Data Loss Prevention and Data Protection

SASE platforms inspect traffic for sensitive data and enforce data-protection
policies inline. This is generic DLP guidance, not a product specification.

## Detecting sensitive data in transit

DLP engines match content against patterns such as credit-card numbers,
national identifiers, secrets, and source code. Matches can be scored by
confidence and severity so that high-confidence, high-severity events are
escalated first.

## Blocking or quarantining a data exfiltration attempt

When a high-severity DLP rule matches an upload to an untrusted destination, the
recommended action is to block the upload and quarantine the session for review.
Lower-severity matches may instead be logged and allowed, or the user prompted
to justify the transfer.

## Tuning DLP rules to reduce false positives

If a DLP rule is firing on legitimate traffic, narrow the pattern, raise the
confidence threshold, or scope the rule to specific applications and user
groups. Never disable an entire data-protection policy to clear a single false
positive.

## Audit and reporting

Every DLP decision (allow, log, block, quarantine) should be recorded with the
matched rule, severity, user, and destination so incidents can be reconstructed
during an audit.
