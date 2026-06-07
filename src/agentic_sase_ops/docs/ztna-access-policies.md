# Zero Trust Network Access (ZTNA) Access Policies

ZTNA replaces implicit network trust with per-request, identity-aware access
decisions. Access is granted to specific applications, never to the network as
a whole. The guidance below is generic and vendor-neutral.

## Default deny

A ZTNA posture starts from default deny: no user or device can reach a private
application unless an explicit policy permits it. New applications are
unreachable until an access rule is created. Removing a user's last matching
policy revokes their access immediately on the next request.

## Granting application access

To grant access, create a policy that binds an identity (a user or a group) to
a specific application or resource. Prefer group-based policies over per-user
rules so access tracks role changes automatically. Every grant should record
who requested it, who approved it, and the business justification.

## Revoking application access

Revoke access by removing the user or group from the application's policy, or by
disabling the policy entirely. Revocation should take effect on the next
connection attempt. For offboarding, revoke at the identity-provider level so
all downstream application access is withdrawn at once.

## Least privilege and time-bound access

Scope each policy to the minimum set of applications a role needs. For elevated
or temporary needs, use time-bound access that expires automatically rather
than standing grants that must be remembered and removed later.
