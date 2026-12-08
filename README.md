# Pseudonymization and anonymization with dlt

Runnable examples of seven ways to handle personal data in a [dlt](https://dlthub.com) pipeline,
from the most to the least secure, plus the three dlt hooks you can attach them to.

Every example loads synthetic people from the [Random User Generator API](https://randomuser.me)
(no API key, fixed seed) into a local DuckDB file. No real personal data is involved.

These examples accompany the article
[Anonymizing data with dlt: seven approaches, from safest to riskiest](https://untitleddata.company/blog/anonymizing-data-with-dlt/),
which explains when to use each one.

Before a pipeline like this goes to production, work through the free
[checklist](https://untitleddata.company/dlt-anonymization-checklist/): twelve checks that link
back to these examples, and a sign-off page for your DPO or compliance owner.

[![Open in molab](https://marimo.io/molab-shield.svg)](https://molab.marimo.io/github/untitled-data-company/dlt-anonymization-examples/blob/main/notebook.py)

> This is teaching material, not legal advice. Whether an output counts as pseudonymized or
> anonymous under the GDPR, CCPA/CPRA or HIPAA depends on your data and context.

## The examples

| # | Technique | Result | Code |
|---|---|---|---|
| | dlt hooks: `add_map`, `processing_steps`, `@dlt.transformer` | Mechanisms, not a technique | [`hooks.py`](src/dlt_anonymization/hooks.py) |
| 1 | Allowlist (data minimization) | Only approved fields are loaded | [`allowlist.py`](src/dlt_anonymization/allowlist.py) |
| 2 | Dataset-wide anonymization (k-anonymity) | Anonymous only after a re-identification assessment | [`k_anonymity.py`](src/dlt_anonymization/k_anonymity.py) |
| 3 | Generalization | Lower risk, not measured | [`generalization.py`](src/dlt_anonymization/generalization.py) |
| 4 | Keyed pseudonymization (HMAC) | Pseudonymized | [`hmac_pseudonymization.py`](src/dlt_anonymization/hmac_pseudonymization.py) |
| 5 | Plain hashing | Reversible by dictionary attack | [`plain_hash.py`](src/dlt_anonymization/plain_hash.py) |
| 6 | Free-text regex masking | Misses formats and names | [`regex_masking.py`](src/dlt_anonymization/regex_masking.py) |
| 7 | Post-load masking | Raw PII stays stored | [`post_load_masking.py`](src/dlt_anonymization/post_load_masking.py) |
| | CI guardrails: only approved tables and columns, no raw values on disk | Checks to run after a test load | [`guardrails.py`](src/dlt_anonymization/guardrails.py) |

## How the code is organized

Each example is one file that imports `dlt` and uses it directly: it builds the pipeline, attaches
the anonymization logic and calls `pipeline.run(...)` in a `run()` function. Examples never import
each other. Everything they share lives in [`common/`](src/dlt_anonymization/common), so you
always know where an import comes from:

| Module | Contents |
|---|---|
| [`common/example_data.py`](src/dlt_anonymization/common/example_data.py) | The example source (randomuser.me) and made-up data derived from it: support notes, candidate emails. Every name starts with `example_`. |
| [`common/keys.py`](src/dlt_anonymization/common/keys.py) | Where the HMAC key comes from (dlt secrets, with a random fallback for the demo) |
| [`common/generalize.py`](src/dlt_anonymization/common/generalize.py) | Age bands and postcode prefixes |
| [`common/inspection.py`](src/dlt_anonymization/common/inspection.py) | Turns a dlt query result into dicts |
| [`common/settings.py`](src/dlt_anonymization/common/settings.py) | The DuckDB file path |

Each example prints what it demonstrates. With the default seed you should see results like
these (they depend on what the API returns):

- **Hooks:** a transformer added to a source loads the raw `users` table next to the
  pseudonymized one unless the parent has `selected = False`.
- **k-anonymity:** 992 of 1000 rows kept after dropping the postcode, smallest group 5.
- **Generalization:** all 200 rows are still unique on gender, age band, country, postcode prefix
  and registration year.
- **Plain hashing:** a list of 1025 candidate emails re-identifies the 25 real ones it contains.
- **Regex masking:** most non-US phone numbers and every name survive masking.
- **Post-load masking:** the raw email is still in the raw table and in dlt's local load packages.

## Run it

Requires [uv](https://docs.astral.sh/uv/).

```sh
uv sync
cp .dlt/secrets.toml.example .dlt/secrets.toml   # then set a random hmac_key
uv run dlt-anon list                             # show the examples
uv run dlt-anon run all                          # or a single one, e.g. plain_hash
uv run dlt-anon report                           # writes report.html with every dataset
uv run pytest                                    # offline tests for the policies and guardrails
```

Without an `hmac_key`, a random key is used for each run and tokens won't be stable across runs.
You can also set it with the `ANONYMIZATION__HMAC_KEY` environment variable.

Data goes to `anonymization.duckdb` (override with `DLT_ANON_DB`). dlt keeps its working files,
including completed load packages, under `~/.dlt/pipelines/dlt_anon_*`.

Behind a corporate proxy that inspects TLS, point requests at your system CA bundle, for example
`export REQUESTS_CA_BUNDLE=/etc/ssl/certs/ca-certificates.crt`.

## The notebook

[`notebook.py`](notebook.py) is a [marimo](https://marimo.io) notebook that walks through every
example, showing the relevant code and the loaded data. It imports the package, so the code shown
is the code that runs.

- **Locally:** `uv run marimo edit notebook.py`
- **Online:** use the molab badge above. molab installs the dependencies listed at the top of the
  notebook, including this repository from GitHub.

## Not covered

Lookup-table tokens, encryption, schema contracts, quarantine tables, l-diversity and differential
privacy.

## License

MIT, see [LICENSE](LICENSE).
