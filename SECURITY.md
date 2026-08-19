# Security policy

Please report vulnerabilities privately to the repository owner through GitHub's private vulnerability reporting feature when available.

Never include credentials, signing keys, game dumps, personal paths, or private mod inventories in an issue. Redact paths and reproduce problems with synthetic fixtures.

The project treats mod packages and converter output as untrusted input. Reports should avoid executing content from scanned directories, and subprocess calls must use argument arrays rather than shell interpolation.
