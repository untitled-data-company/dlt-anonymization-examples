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

    import marimo as mo

    from dlt_anonymization import (
        allowlist,
        common,
        generalization,
        hmac_pseudonymization,
        hooks,
        k_anonymity,
        plain_hash,
        post_load_masking,
        regex_masking,
    )

    def show(*functions):
        return mo.md("\n".join(f"```python\n{inspect.getsource(f)}```" for f in functions))

    return (
        allowlist, common, generalization, hmac_pseudonymization, hooks, k_anonymity, mo,
        plain_hash, post_load_masking, regex_masking, show,
    )


@app.cell
def _(mo):
    mo.md(r"""
    # Pseudonymizing and anonymizing data with dlt

    Every example loads synthetic users from [randomuser.me](https://randomuser.me) into a local
    DuckDB file. The examples run top to bottom; each one shows the code that matters and the
    loaded result.

    **Pseudonymized** data can still be linked back to a person with extra information, such as a
    key or a lookup table, so it stays personal data. **Anonymized** data can't be: nobody can
    single out a person, link their records or infer attributes about them.
    """)
    return


@app.cell
def _(common, mo):
    _p = common.run("raw", common.users_resource())
    _rows = common.table(_p, limit=5)
    mo.vstack([
        mo.md(f"## Baseline: the raw API response\n\n{len(_rows[0])} columns per user, including "
              "name, email, phone, address, national ID and login credentials."),
        mo.ui.table(_rows),
    ])
    return


@app.cell
def _(hooks, mo, show):
    _results = {build.__name__: hooks.tables(build()) for build in (
        hooks.with_add_map, hooks.with_processing_steps,
        hooks.with_transformer, hooks.with_transformer_parent_selected)}
    mo.vstack([
        mo.md(r"""
    ## Where dlt runs your code

    Three hooks run before anything is written: `add_map`, `processing_steps` and a
    `@dlt.transformer`. A transformer fed by `rest_api` receives **pages** (lists), not records.
    When the transformer is added to a source, deselect the parent, or the raw table is loaded too.
    """),
        show(hooks.pseudonymize_page, hooks.with_transformer, hooks.with_transformer_parent_selected),
        mo.md("Tables loaded by each variant:"),
        mo.ui.table([{"variant": k, "tables": ", ".join(v)} for k, v in _results.items()]),
    ])
    return


@app.cell
def _(allowlist, common, mo, show):
    _p = common.run(allowlist.DATASET, common.users_resource().add_map(allowlist.keep_allowed))
    mo.vstack([
        mo.md("## 1. Allowlist (data minimization)\n\nOnly approved fields are emitted. "
              "Fields the API adds later are dropped by default."),
        show(allowlist.keep_allowed),
        mo.ui.table(common.table(_p, limit=5)),
    ])
    return


@app.cell
def _(common, k_anonymity, mo, show):
    _p = common.run(k_anonymity.DATASET, k_anonymity.k_anonymous_users(
        common.users_resource(results=k_anonymity.RESULTS, nat=k_anonymity.NATIONALITIES)))
    _audit = common.query(_p, f"select * from {k_anonymity.DATASET}.k_anonymity_audit")[0]
    _k = k_anonymity.achieved_k(_p, _audit["quasi_identifiers"].split(", "))
    mo.vstack([
        mo.md("## 2. Dataset-wide anonymization (k-anonymity)\n\nThe resource reads the whole "
              "source, generalizes until every group has at least k members, and suppresses the rest."),
        show(k_anonymity.k_anonymize, k_anonymity.k_anonymous_users),
        mo.md(f"Kept **{_audit['rows_out']} of {_audit['rows_in']}** rows. Generalizations: "
              f"{_audit['generalizations_applied']}. Smallest group in the loaded table: **{_k}** "
              f"(target {k_anonymity.K})."),
        mo.ui.table(common.table(_p, limit=5)),
    ])
    return


@app.cell
def _(common, generalization, mo, show):
    _p = common.run(generalization.DATASET, common.users_resource().add_map(generalization.generalize_user))
    _unique, _total = generalization.unique_rows(_p, generalization.COLUMNS)
    mo.vstack([
        mo.md("## 3. Generalization\n\nExact values become ranges or prefixes. "
              "It reduces risk but doesn't measure it."),
        show(generalization.generalize_user),
        mo.md(f"**{_unique} of {_total}** rows are still unique on the generalized columns."),
        mo.ui.table(common.table(_p, limit=5)),
    ])
    return


@app.cell
def _(common, hmac_pseudonymization, mo, show):
    _p = common.run(hmac_pseudonymization.DATASET,
                    common.users_resource().add_map(hmac_pseudonymization.pseudonymize_user))
    mo.vstack([
        mo.md("## 4. Keyed pseudonymization (HMAC)\n\nThe email becomes an HMAC token. Records stay "
              "joinable, and nobody without the key can recompute a token. Still personal data."),
        show(hmac_pseudonymization.token),
        mo.ui.table(common.table(_p, limit=5)),
    ])
    return


@app.cell
def _(common, mo, plain_hash, show):
    import dlt

    _users = list(common.users_resource())
    _p = common.run(plain_hash.DATASET, dlt.resource(_users, name="users").add_map(plain_hash.hash_user))
    _leaked = [u["email"] for u in _users[:25]] + [f"decoy{i}@example.com" for i in range(1000)]
    _hits = plain_hash.dictionary_attack(common.table(_p), _leaked)
    mo.vstack([
        mo.md("## 5. Plain hashing\n\nAn unkeyed hash can be recomputed by anyone, "
              "so a list of candidate emails reverses it."),
        show(plain_hash.sha256, plain_hash.dictionary_attack),
        mo.md(f"A list of {len(_leaked)} candidate emails re-identified **{len(_hits)}** rows."),
        mo.ui.table([{"email_sha256": h[:16] + "…", "re-identified as": e} for h, e in list(_hits.items())[:5]]),
    ])
    return


@app.cell
def _(common, mo, regex_masking, show):
    _p = common.run(regex_masking.DATASET, common.users_resource().add_map(regex_masking.note_record))
    _stats = common.query(_p, f"select pii_kind, count(*) as notes, sum(pii_survived_masking::int) as "
                          f"still_containing_pii from {regex_masking.DATASET}.users group by 1 order by 1")
    mo.vstack([
        mo.md("## 6. Free-text regex masking\n\nA typical regex masks emails and US-style phone "
              "numbers. It misses other phone formats and every name."),
        show(regex_masking.mask),
        mo.ui.table(_stats),
        mo.ui.table(common.table(_p, limit=8)),
    ])
    return


@app.cell
def _(common, mo, post_load_masking, show):
    _p = common.run(post_load_masking.DATASET, common.users_resource())
    post_load_masking.create_masked_view(_p)
    _email = common.query(_p, f"select email from {post_load_masking.DATASET}.users limit 1")[0]["email"]
    _files = post_load_masking.files_containing(_p.working_dir, _email)
    mo.vstack([
        mo.md("## 7. Post-load masking\n\nRaw data is loaded, then a masked view is created. "
              "The view looks clean, but the raw PII is still stored."),
        show(post_load_masking.create_masked_view),
        mo.md(f"`{_email}` is still in `{post_load_masking.DATASET}.users` and in "
              f"**{len(_files)}** local dlt file(s) under `{_p.working_dir}`."),
        mo.ui.table(common.query(_p, f"select * from {post_load_masking.MASKED_SCHEMA}.users limit 5")),
    ])
    return


if __name__ == "__main__":
    app.run()
