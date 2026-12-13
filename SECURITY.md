# Security Policy

## Reporting a vulnerability

Please do not open a public issue for a security problem. Use GitHub
private vulnerability reporting on this repository, or contact the
maintainer privately. You will get an acknowledgement, and a fix or a
clear explanation of the decision.

## Scope notes

maintainer-desk is read-only against the GitHub API. The optional
`GITHUB_TOKEN` is read from the environment, sent only as an
Authorization header to api.github.com, and never written to disk or
printed. A read-only token is enough; do not give this tool write
access it does not need.
