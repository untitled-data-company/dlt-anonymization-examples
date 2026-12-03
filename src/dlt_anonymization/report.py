"""Write report.html with every dataset in the DuckDB file side by side."""

from __future__ import annotations

import html
import importlib
from pathlib import Path

import duckdb

from .cli import EXAMPLES
from .common.settings import DUCKDB_PATH

SAMPLE_ROWS = 5
OUTPUT = Path("report.html")


def _descriptions() -> dict[str, str]:
    """Map each dataset prefix to the docstring of the module that produced it."""
    prefixes = {
        "allowlist": "o1_", "k_anonymity": "o2_", "generalization": "o3_",
        "hmac_pseudonymization": "o4_", "plain_hash": "o5_", "regex_masking": "o6_",
        "post_load_masking": "o7_", "hooks": "hooks_",
    }
    return {
        prefix: importlib.import_module(f"dlt_anonymization.{name}").__doc__ or ""
        for name, prefix in prefixes.items()
        if name in EXAMPLES
    }


def _relations(con: duckdb.DuckDBPyConnection) -> list[tuple[str, str, str]]:
    return con.sql(
        "select table_schema, table_name, table_type from information_schema.tables "
        "where table_name not like '\\_dlt%' escape '\\' "
        "and table_schema not like '%\\_staging' escape '\\' order by table_schema, table_name"
    ).fetchall()


def _table_html(con: duckdb.DuckDBPyConnection, schema: str, name: str) -> tuple[int, str]:
    rel = con.sql(f'select * from "{schema}"."{name}"')
    columns = [c for c in rel.columns if not c.startswith("_dlt")]
    rows = con.sql(
        f'select {", ".join(chr(34) + c + chr(34) for c in columns)} from "{schema}"."{name}" limit {SAMPLE_ROWS}'
    ).fetchall()
    count = con.sql(f'select count(*) from "{schema}"."{name}"').fetchall()[0][0]
    head = "".join(f"<th>{html.escape(c)}</th>" for c in columns)
    body = "".join(
        "<tr>" + "".join(f"<td>{html.escape(str(v))}</td>" for v in row) + "</tr>" for row in rows
    )
    meta = f"{count} rows · {len(columns)} columns"
    return count, f'<p class="meta">{meta}</p><div class="scroll"><table><tr>{head}</tr>{body}</table></div>'


def main() -> None:
    con = duckdb.connect(DUCKDB_PATH, read_only=True)
    descriptions = _descriptions()
    sections = []
    for schema, name, kind in _relations(con):
        doc = next((d for prefix, d in descriptions.items() if schema.startswith(prefix)), "")
        _, body = _table_html(con, schema, name)
        label = "view" if kind == "VIEW" else "table"
        sections.append(
            f"<section><h2>{html.escape(schema)}.{html.escape(name)} <small>({label})</small></h2>"
            f"<details><summary>What this example does</summary><pre>{html.escape(doc.strip())}</pre></details>"
            f"{body}</section>"
        )
    OUTPUT.write_text(
        f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><title>dlt anonymization examples</title>
<style>
body {{ font-family: system-ui, sans-serif; max-width: 1200px; margin: 2rem auto; padding: 0 1rem; color: #1f2933; }}
section {{ margin: 1.5rem 0; padding: 1rem 1.2rem; border-left: 6px solid #3b6ea5; box-shadow: 0 1px 3px #0002; border-radius: 8px; }}
h2 {{ font-size: 1.05rem; margin: 0 0 .4rem; }} small {{ color: #52606d; font-weight: normal; }}
.meta {{ color: #52606d; margin: .4rem 0; }} .scroll {{ overflow-x: auto; }}
pre {{ white-space: pre-wrap; background: #f0f4f8; padding: .6rem; border-radius: 6px; }}
table {{ border-collapse: collapse; font-size: .85rem; white-space: nowrap; }}
th, td {{ border: 1px solid #d9e2ec; padding: .3rem .6rem; text-align: left; }} th {{ background: #f0f4f8; }}
</style></head><body><h1>dlt anonymization examples</h1>
<p class="meta">Source: randomuser.me (synthetic users) · Destination: DuckDB ({html.escape(DUCKDB_PATH)})</p>
{"".join(sections)}</body></html>""",
        encoding="utf-8",
    )
    print(f"wrote {OUTPUT} with {len(sections)} tables and views")


if __name__ == "__main__":
    main()
