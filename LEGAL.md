# Legal

This repository is a research and engineering reference for game cheat
development. It ships documentation and examples only: no cheat binaries, no
game-specific offsets, no drivers, and no bypass tools.

## Scope

The material is intended for authorized research, reverse engineering practice,
and study of game and anti-cheat internals. It does not grant permission to use
any technique against a game, service, or system. You are responsible for
confirming that you have authorization before testing anything described here.

## Jurisdiction

Rules differ by country and state. Depending on where you are and what you do,
the relevant law may include anti-circumvention provisions such as DMCA
§1201 in the United States, computer-misuse and unauthorized-access statutes
such as the CFAA, contract and tort claims, and export-control rules. Some
jurisdictions treat cheat development, distribution, or use as a separate
offense. Nothing in this repository is a defense to those laws.

## Terms of service

Most online games prohibit cheating, unauthorized modification, and bypassing
anti-cheat measures in their terms of service. Enforcement is usually handled by
the platform rather than a court: account suspension, hardware or account bans,
match cancellation, and loss of purchases. Those outcomes can occur even when a
technique is not criminal in your jurisdiction.

## Kernel-level and anti-cheat work

Kernel drivers, BYOVD loaders, DMA hardware, hypervisors, and anti-cheat bypass
techniques carry the highest legal and operational risk. They can violate
anti-circumvention, computer-misuse, and driver-signing rules, and they can
damage a system or expose it to malware. The kernel-bypass section of this
repository is marked `BLOCKED: legal review` and must not be implemented,
tested, or shipped until the repository owner records a legal position here.

For every kernel-AC target, state the account/HWID and driver-load risk in one
line. That is a risk disclosure, not a license to proceed.

## No legal advice

This document is general information, not legal advice. It is not a substitute
for advice from a qualified lawyer who knows your jurisdiction and your facts.
If you need to rely on a legal conclusion, consult counsel before acting.

## Status

Kernel-AC bypass guidance: `BLOCKED: legal review`.

The rest of the repository remains available for review and for usermode,
server-side, and general reverse-engineering study.
