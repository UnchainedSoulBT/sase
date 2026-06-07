# SASE Operations Overview

Secure Access Service Edge (SASE) converges networking (SD-WAN) and security
(SWG, CASB, ZTNA, FWaaS, DLP) into a single cloud-delivered service. This
overview frames the operational tasks an assistant might help with.

## Common operational requests

Day-to-day SASE operations include granting or revoking application access,
blocking malicious destinations, shaping bandwidth for critical apps,
investigating DLP events, and reviewing audit logs. Each request maps to a
configuration change that should be reviewed before it is applied.

## Change control and approval

Configuration changes that affect access or security posture should pass through
change control. A proposed change is described, reviewed by an authorized
operator, and only then applied. High-impact changes (broad blocks, policy
deletions, geo-blocks) warrant extra scrutiny because of their blast radius.

## Auditability

Every change should leave an audit trail: the original request, the retrieved
guidance it was based on, the proposed action, the approval decision and
approver, and the result of applying it. A complete trail makes operations
reviewable and reversible.

## Safe automation

Automation should propose changes and gather evidence, but a human remains in
the loop for anything that alters access or security posture. The assistant's
job is to make the right change obvious and well-justified, not to apply it
unsupervised.
