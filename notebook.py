# /// script
# requires-python = ">=3.10"
# dependencies = [
#     "marimo>=0.20",
#     "dlt[duckdb]>=1.32",
#     "dlt-anonymization-examples @ git+https://github.com/untitled-data-company/dlt-anonymization-examples",
# ]
# ///

import marimo

__generated_with = "0.20.4"
app = marimo.App(width="medium")


@app.cell
def _():
    import inspect

    import dlt
    import marimo as mo

    from dlt_anonymization import (
        allowlist,
        generalization,
        hmac_pseudonymization,
        hooks,
        k_anonymity,
        plain_hash,
        post_load_masking,
        regex_masking,
    )
    from dlt_anonymization.common.example_data import (
        example_candidate_emails,
        example_users_resource,
    )
    from dlt_anonymization.common.inspection import as_dicts
    from dlt_anonymization.common.settings import DUCKDB_PATH

    def show(*functions):
        return mo.md("\n".join(f"```python\n{inspect.getsource(f)}```" for f in functions))

    return (
        DUCKDB_PATH, allowlist, as_dicts, dlt, example_candidate_emails, example_users_resource,
        generalization, hmac_pseudonymization, hooks, k_anonymity, mo, plain_hash,
        post_load_masking, regex_masking, show,
    )


@app.cell
def _(mo):
    mo.md(r"""
    # Pseudonymizing and anonymizing data with dlt

    Every example loads synthetic users from [randomuser.me](https://randomuser.me) into a local
    DuckDB file. Each section shows the dlt code that runs (`run()`), the anonymization logic,
    and the loaded result. Shared example data lives in `dlt_anonymization.common`.

    **Pseudonymized** data can still be linked back to a person with extra information, such as a
    key or a lookup table, so it stays personal data. **Anonymized** data can't be: nobody can
    single out a person, link their records or infer attributes about them.
    """)
    return


@app.cell
def _(DUCKDB_PATH, as_dicts, dlt, example_users_resource, mo):
    _pipeline = dlt.pipeline(
        pipeline_name="dlt_anon_raw",
        destination=dlt.destinations.duckdb(DUCKDB_PATH),
        dataset_name="raw",
    )
    _pipeline.run(example_users_resource(), write_disposition="replace")
    _rows = as_dicts(_pipeline.dataset().table("users").limit(5))
    mo.vstack([
        mo.md(f"## Baseline: the raw API response\n\n{len(_rows[0])} columns per user, including "
              "name, email, phone, address, national ID and login credentials."),
        mo.ui.table(_rows),
    ])
    return


@app.cell
def _(hooks, mo, show):
    _results = {build.__name__: hooks.loaded_tables(build()) for build in (
        hooks.with_add_map, hooks.with_processing_steps,
        hooks.with_transformer, hooks.with_transformer_parent_selected)}
    mo.vstack([
        mo.md(r"""
    ## Where dlt runs your code

    Three hooks run before anything is written: `add_map`, `processing_steps` and a
    `@dlt.transformer`. A transformer fed by `rest_api` receives **pages** (lists), not records.
    When the transformer is added to a source, deselect the parent, or the raw table is loaded too.
    """),
        show(hooks.anonymize_page, hooks.with_add_map, hooks.with_processing_steps,
             hooks.with_transformer, hooks.with_transformer_parent_selected),
        mo.md("Tables loaded by each variant:"),
        mo.ui.table([{"variant": k, "tables": ", ".join(v)} for k, v in _results.items()]),
    ])
    return


@app.cell
def _(allowlist, as_dicts, mo, show):
    _pipeline = allowlist.run()
    mo.vstack([
        mo.md("## 1. Allowlist (data minimization)\n\nOnly approved fields are emitted. "
              "Fields the API adds later are dropped by default."),
        show(allowlist.keep_allowed, allowlist.run),
        mo.ui.table(as_dicts(_pipeline.dataset().table("users").limit(5))),
    ])
    return


@app.cell
def _(as_dicts, k_anonymity, mo, show):
    _pipeline = k_anonymity.run()
    _audit = k_anonymity.audit_record(_pipeline)
    _k = k_anonymity.achieved_k(_pipeline, _audit["quasi_identifiers"].split(", "))
    mo.vstack([
        mo.md("## 2. Dataset-wide anonymization (k-anonymity)\n\nThe resource reads the whole "
              "source, generalizes until every group has at least k members, and suppresses the rest."),
        show(k_anonymity.k_anonymize, k_anonymity.k_anonymous_users, k_anonymity.run),
        mo.md(f"Kept **{_audit['rows_out']} of {_audit['rows_in']}** rows. Generalizations: "
              f"{_audit['generalizations_applied']}. Smallest group in the loaded table: **{_k}** "
              f"(target {k_anonymity.K})."),
        mo.ui.table(as_dicts(_pipeline.dataset().table("users").limit(5))),
    ])
    return


@app.cell
def _(as_dicts, generalization, mo, show):
    _pipeline = generalization.run()
    _unique, _total = generalization.unique_rows(_pipeline, generalization.COLUMNS)
    mo.vstack([
        mo.md("## 3. Generalization\n\nExact values become ranges or prefixes. "
              "It reduces risk but doesn't measure it."),
        show(generalization.generalize_user, generalization.run),
        mo.md(f"**{_unique} of {_total}** rows are still unique on the generalized columns."),
        mo.ui.table(as_dicts(_pipeline.dataset().table("users").limit(5))),
    ])
    return


@app.cell
def _(as_dicts, hmac_pseudonymization, mo, show):
    _pipeline = hmac_pseudonymization.run()
    mo.vstack([
        mo.md("## 4. Keyed pseudonymization (HMAC)\n\nThe email becomes an HMAC token. Records stay "
              "joinable, and nobody without the key can recompute a token. Still personal data."),
        show(hmac_pseudonymization.token, hmac_pseudonymization.pseudonymize_user,
             hmac_pseudonymization.run),
        mo.ui.table(as_dicts(_pipeline.dataset().table("users").limit(5))),
    ])
    return


@app.cell
def _(as_dicts, example_candidate_emails, example_users_resource, mo, plain_hash, show):
    _users = list(example_users_resource())
    _pipeline = plain_hash.run(_users)
    _candidates = example_candidate_emails(_users)
    _hits = plain_hash.dictionary_attack(as_dicts(_pipeline.dataset().table("users")), _candidates)
    mo.vstack([
        mo.md("## 5. Plain hashing\n\nAn unkeyed hash can be recomputed by anyone, "
              "so a list of candidate emails reverses it."),
        show(plain_hash.hash_user, plain_hash.run, plain_hash.dictionary_attack),
        mo.md(f"A list of {len(_candidates)} candidate emails re-identified **{len(_hits)}** rows."),
        mo.ui.table([{"email_sha256": h[:16] + "…", "re-identified as": e} for h, e in list(_hits.items())[:5]]),
    ])
    return


@app.cell
def _(as_dicts, mo, regex_masking, show):
    _pipeline = regex_masking.run()
    mo.vstack([
        mo.md("## 6. Free-text regex masking\n\nA typical regex masks emails and US-style phone "
              "numbers. It misses other phone formats and every name."),
        show(regex_masking.mask, regex_masking.mask_note, regex_masking.run),
        mo.ui.table(regex_masking.leak_stats(_pipeline)),
        mo.ui.table(as_dicts(_pipeline.dataset().table("users").limit(8))),
    ])
    return


@app.cell
def _(as_dicts, mo, post_load_masking, show):
    _pipeline = post_load_masking.run()
    _email = _pipeline.dataset()("select email from users limit 1").fetchall()[0][0]
    _files = post_load_masking.files_containing(_pipeline.working_dir, _email)
    with _pipeline.sql_client() as _client:
        _masked = _client.execute_sql(f"select * from {post_load_masking.MASKED_SCHEMA}.users limit 5")
    mo.vstack([
        mo.md("## 7. Post-load masking\n\nRaw data is loaded, then a masked view is created. "
              "The view looks clean, but the raw PII is still stored."),
        show(post_load_masking.create_masked_view, post_load_masking.run),
        mo.md(f"`{_email}` is still in `{post_load_masking.DATASET}.users` and in "
              f"**{len(_files)}** local dlt file(s) under `{_pipeline.working_dir}`."),
        mo.ui.table([dict(zip(["email_sha256", "gender", "country", "age_band"], r)) for r in _masked]),
    ])
    return


if __name__ == "__main__":
    app.run()
