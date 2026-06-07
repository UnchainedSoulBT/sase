# Secure Web Gateway and Firewall Blocking

A SASE platform inspects outbound traffic at a secure web gateway (SWG) and
enforces firewall-as-a-service (FWaaS) rules. The notes below describe generic
blocking and allow-listing behavior.

## Blocking a domain or URL category

To block access to a malicious or unwanted destination, create a deny rule
matching the domain, FQDN, or URL category. Deny rules should be evaluated
before broad allow rules so that a specific block is not shadowed by a wider
permit. After creating a block, confirm it by checking that requests to the
destination are now denied in the traffic logs.

## Allow-listing a destination

When a legitimate destination is being blocked by a category filter, add a
narrowly scoped allow rule for the exact FQDN rather than disabling the whole
category. Document the business owner for every allow-list entry so it can be
reviewed later.

## Responding to a phishing or malware URL

For an active phishing or malware campaign, block the offending URL or domain
immediately at the gateway, then notify affected users. Treat the block as
high-priority and verify propagation across all gateway points of presence.

## IP and geo blocking

Block specific source or destination IP ranges with FWaaS rules. Geo-blocking
denies traffic to or from selected countries; apply it narrowly because it can
inadvertently affect roaming employees and legitimate partners.
