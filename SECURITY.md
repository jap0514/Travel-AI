# Security Policy

## Supported Scope

This repository contains application code, infrastructure configuration, research notes,
and generated academic documents. Security reports may cover authentication, credential
handling, access control, data exposure, message signing, and deployment configuration.

## Reporting

Do not open a public issue that contains a real credential, private identifier, or
exploitable attack detail. Report the affected path and a redacted reproduction to the
repository owner through a private channel.

## Credential Rules

- Commit only `.env.example` files containing placeholders.
- Keep local `.env`, certificates, keystores, tokens, and private keys out of Git.
- Use distinct secrets for local, test, and production environments.
- Rotate a credential immediately if it has ever been committed or shared in logs.
- Keep Java and Python signature keys synchronized through environment configuration.

Removing a secret from the latest revision does not remove it from Git history. If a real
credential was committed, revoke or rotate it before cleaning repository history.

## Dependency And Deployment

- Pin production container images where practical.
- Keep database, cache, message broker, and vector database ports private in production.
- Enable TLS, authentication, and least-privilege accounts outside local development.
- Review dependency updates and do not enable debug endpoints on public networks.
