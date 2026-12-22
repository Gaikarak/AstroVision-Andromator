# Security policy

Please report vulnerabilities privately through GitHub: **Security -> Report a vulnerability** on this repository. Do not open a public issue for them.

Things worth knowing when you run this project:

- The API drives a physical or emulated phone and has **no authentication**. It binds to `127.0.0.1` by default; do not expose it on a network without putting authentication in front of it.
- The Moondream key is read from `MOONDREAM_API_KEY`. Never commit it. An earlier revision of this repository contained a key in its history; it must be treated as exposed and has to be rotated by its owner.
- Screenshots are sent to the Moondream API. Do not run tests against screens that show data you cannot share.
