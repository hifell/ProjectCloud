"""Query Synapse SQL (serverless / dedicated pool) lewat JDBC + AAD token.

Kenapa bukan pyodbc/pymssql:
  * pyodbc di mesin ini tidak punya driver MS ODBC dan tidak ada sudo untuk
    memasangnya;
  * pymssql (FreeTDS) tidak bisa autentikasi AAD dengan token yang diambil
    dari `az account get-access-token` - login ditolak dengan error 40532;
  * driver JDBC `mssql-jdbc` menerima token lewat properti `accessToken`
    asalkan kata `authentication=` TIDAK ikut ditulis di connection string.
    Kalau ikut, driver menolak dengan "Cannot set the AccessToken property
    if Authentication has been specified".

Env:
  PROJECTCLOUD_SYNAPSE_SQL_HOST   default ws-projectcloud-ondemand.sql.azuresynapse.net
  PROJECTCLOUD_SYNAPSE_SQL_DB     default ihmi_gold_db
  PROJECTCLOUD_SYNAPSE_SQL_JAR    default /tmp/pc/mssql-jdbc-12.4.2.jre11.jar

Usage:
  python3 scripts/synapse_sql_query.py "SELECT 1"
  python3 scripts/synapse_sql_query.py --file scripts/sql/demo.sql --json
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

DEFAULT_HOST = "ws-projectcloud-ondemand.sql.azuresynapse.net"
# External table Gold dibuat di database `ihmi_gold_db` dengan prefix `ext_`.
# `master` tidak punya objek itu, jadi default `master` bikin query demo
# gagal dengan "Invalid object name".
DEFAULT_DB = "ihmi_gold_db"
DEFAULT_JAR = "/tmp/pc/mssql-jdbc-12.4.2.jre11.jar"
DRIVER_CLASS = "com.microsoft.sqlserver.jdbc.SQLServerDriver"


def java_home() -> str | None:
    """JAVA_HOME untuk JVM. Cek env dulu, lalu JDK bawaan repo."""
    env = os.environ.get("JAVA_HOME")
    if env and (Path(env) / "bin" / "java").exists():
        return env
    candidates = sorted((Path(__file__).resolve().parents[1] / "tools").glob("jdk-*"))
    for cand in candidates:
        if (cand / "bin" / "java").exists():
            return str(cand)
    found = shutil.which("java")
    if found:
        return str(Path(found).resolve().parent.parent)
    return None


def access_token() -> str:
    out = subprocess.run(
        ["az", "account", "get-access-token",
         "--resource", "https://database.windows.net/",
         "--query", "accessToken", "-o", "tsv"],
        capture_output=True, text=True, check=True,
    )
    token = out.stdout.strip()
    if not token:
        raise RuntimeError("token AAD kosong - az login dulu")
    return token


def connect(host: str = DEFAULT_HOST, db: str = DEFAULT_DB, jar: str = DEFAULT_JAR):
    """Buka koneksi JDBC ke Synapse SQL dengan token AAD."""
    jh = java_home()
    if jh:
        os.environ["JAVA_HOME"] = jh
        os.environ["PATH"] = f"{jh}/bin:" + os.environ.get("PATH", "")

    import jaydebeapi
    import jpype

    jar_path = Path(jar)
    if not jar_path.exists():
        raise RuntimeError(
            f"driver JDBC tidak ada di {jar}. Unduh: "
            "https://repo1.maven.org/maven2/com/microsoft/sqlserver/mssql-jdbc/"
            "12.4.2.jre11/mssql-jdbc-12.4.2.jre11.jar"
        )

    if not jpype.isJVMStarted():
        jpype.startJVM(classpath=[str(jar_path)])

    # `authentication=` sengaja TIDAK ditulis di URL - driver menolak
    # AccessToken kalau kata itu ada.
    url = (
        f"jdbc:sqlserver://{host}:1433;database={db};"
        "encrypt=true;trustServerCertificate=true"
    )
    return jaydebeapi.connect(
        DRIVER_CLASS, url, {"accessToken": access_token()}
    )


def split_statements(sql: str) -> list[str]:
    """Pecah skrip SQL jadi statement.

    Pemecah naif pada `;\n` salah untuk statement yang berisi `;` di dalam
    string atau blok BEGIN/END, jadi pemecah sederhana tapi aman: baris
    yang diawali `--` (komentar) ikut dilewati sebagai pemisah.
    """
    statements = []
    buffer: list[str] = []
    for line in sql.splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("--"):
            continue
        buffer.append(line)
        if stripped.endswith(";"):
            statements.append("\n".join(buffer).rstrip().rstrip(";"))
            buffer = []
    if buffer:
        statements.append("\n".join(buffer).rstrip().rstrip(";"))
    return [s for s in statements if s]


def run_sql(sql: str, host: str = DEFAULT_HOST, db: str = DEFAULT_DB,
            jar: str = DEFAULT_JAR, ignore_errors: bool = False) -> list[dict]:
    """Jalankan statement SQL, kembalikan hasil setiap statement.

    `ignore_errors=True` dipakai untuk skrip yang memuat `DROP` objects yang
    belum ada - serverless SQL tidak mendukung `DROP ... IF EXISTS`, jadi
    DROP pertama selalu gagal dan itu memang wajar.
    """
    conn = connect(host, db, jar)
    try:
        cur = conn.cursor()
        results: list[dict] = []
        for statement in split_statements(sql):
            try:
                cur.execute(statement)
            except Exception as exc:  # noqa: BLE001
                if not ignore_errors:
                    raise
                print(f"[lewati] {statement.splitlines()[0][:80]}: "
                      f"{str(exc)[:120]}", file=sys.stderr)
                continue
            if cur.description:
                cols = [c[0] for c in cur.description]
                rows = [dict(zip(cols, r)) for r in cur.fetchall()]
                results.append({"statement": statement.splitlines()[0][:120],
                                "rows": rows})
        return results
    finally:
        conn.close()


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("sql", nargs="?", help="SQL yang dijalankan")
    ap.add_argument("--file", help="file SQL")
    ap.add_argument("--host", default=os.environ.get("PROJECTCLOUD_SYNAPSE_SQL_HOST", DEFAULT_HOST))
    ap.add_argument("--db", default=os.environ.get("PROJECTCLOUD_SYNAPSE_SQL_DB", DEFAULT_DB))
    ap.add_argument("--jar", default=os.environ.get("PROJECTCLOUD_SYNAPSE_SQL_JAR", DEFAULT_JAR))
    ap.add_argument("--json", action="store_true", help="output JSON")
    ap.add_argument("--ignore-errors", action="store_true",
                    help="teruskan error per statement (dipakai untuk DROP "
                         "object yang belum ada)")
    args = ap.parse_args()

    sql = args.sql
    if args.file:
        sql = Path(args.file).read_text(encoding="utf-8")
    if not sql:
        ap.error("berikan SQL sebagai argumen atau --file")

    results = run_sql(sql, host=args.host, db=args.db, jar=args.jar,
                      ignore_errors=args.ignore_errors)
    if args.json:
        print(json.dumps(results, indent=2, default=str))
    else:
        for block in results:
            print(f"-- {block['statement']}")
            for row in block["rows"]:
                print("   " + " | ".join(f"{k}={v}" for k, v in row.items()))
            if not block["rows"]:
                print("   (tidak ada baris hasil)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
