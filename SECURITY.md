# Security policy

`mlx-embedding-server` is a local-first service. The safest default is to bind to `127.0.0.1` and only expose it to trusted clients.

## Supported versions

Security fixes are handled on the `main` branch until the project has a larger release cadence.

| Version | Supported |
| --- | --- |
| `main` | yes |
| `v0.1.x` | best effort |

## Reporting a vulnerability

Please open a private report through GitHub Security Advisories if available, or contact the maintainer through GitHub with a minimal description and reproduction steps.

Do not post working exploit details publicly before there is time to investigate.

## Security scope

Useful reports include:

- unsafe installer behavior
- unsafe LaunchAgent behavior
- unintended public network exposure
- bearer auth bypasses
- local file/path handling issues
- dependency or packaging issues that affect local service safety

## Deployment guidance

- Keep the default `127.0.0.1` bind unless you know why you need LAN access.
- If exposing on a private network, set `MLX_EMBED_API_KEYS` and use firewall/Tailscale ACLs where appropriate.
- Do not expose the service directly to the public internet.
- Do not store real secrets in `.env.example` or committed config files.
