# ZKP-UC profile

Source files for the **Zero-Knowledge Proof Usage-Control profile for ODRL**, published under the persistent namespace `https://w3id.org/zkp-uc/v1/`.

| File              | Role                                                             |
|-------------------|------------------------------------------------------------------|
| `index.html`      | Human-readable documentation of the profile and its terms.       |
| `profile.ttl`     | RDF/Turtle definition of the profile (`odrl:Profile` instance).  |
| `context.jsonld`  | JSON-LD `@context` shortcut for use inside ODRL policy documents.|

## Deployment model

This repository is served as a [GitHub Pages](https://pages.github.com) site at `https://anhelinakovach.github.io/zkp-uc-profile/`. The persistent URL `https://w3id.org/zkp-uc/v1/` is provided by the [W3C Permanent Identifier Community Group](https://github.com/perma-id/w3id.org) and redirects to the GitHub Pages site:

| Accept header                | Served file        |
|------------------------------|--------------------|
| `text/html` (default)        | `index.html`       |
| `text/turtle`                | `profile.ttl`      |
| `application/ld+json`        | `context.jsonld`   |
