# Bandwidth Management and Quality of Service

SASE platforms shape traffic across the WAN to keep business-critical
applications responsive. The following is generic QoS guidance.

## Diagnosing slow or degraded applications

When users report a slow application, first check whether the path is congested
or whether a QoS policy is deprioritizing the traffic. Latency, jitter, and
packet loss on the underlay all degrade real-time apps such as voice and video
before they noticeably affect bulk transfers.

## Prioritizing business-critical traffic

Create a QoS policy that places business-critical applications (for example
voice, video conferencing, or a core SaaS app) into a high-priority class.
Lower-priority bulk traffic such as backups and large downloads should be placed
in a best-effort class so it yields bandwidth under contention.

## Rate-limiting and throttling

To prevent a single application or user from saturating a link, apply a
rate-limit (bandwidth cap) to that traffic class. Throttling recreational or
non-business traffic during peak hours preserves capacity for critical work.

## Application steering

Steer specific applications over the best-performing path (for example a
low-latency link for voice) using application-aware routing. Re-evaluate steering
policies when new sites or links are added.
