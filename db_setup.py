from multiprocessing.dummy import connection
from pathlib import Path
import sqlite3


SchemaDict = dict[str, dict[str, list[dict[str, str]]]]



def resolve_db_path(db_path: str | Path) -> Path:
 
    return Path(db_path).expanduser().resolve()



def get_connection(db_path: str | Path) -> sqlite3.Connection:
   
    path = resolve_db_path(db_path)

   
    if not path.exists():
        raise FileNotFoundError(f"Database file not found: {path}")

    if not path.is_file():
        raise FileNotFoundError(f"Database path is not a file: {path}")

    try:
        
        return sqlite3.connect(str(path))
    except sqlite3.Error as exc:
        raise ConnectionError(f"Could not connect to SQLite database: {exc}") from exc


def test_database_connection(db_path: str | Path) -> bool:
   
    connection: sqlite3.Connection | None = None

    try:
        connection = get_connection(db_path)
        connection.execute("SELECT name FROM sqlite_master WHERE type='table';")
        return True

    except (FileNotFoundError, ConnectionError, sqlite3.Error):
        return False

    finally:
        if connection is not None:
            connection.close()


def extract_schema(db_path: str | Path) -> SchemaDict:
    
    connection: sqlite3.Connection | None = None

    try:
        connection = get_connection(db_path)
        cursor = connection.cursor()

       
        table_rows = cursor.execute(
            """
            SELECT name
            FROM sqlite_master
            WHERE type = 'table' 
              AND name NOT LIKE 'sqlite_%'
            ORDER BY name;
            """
        ).fetchall()

        schema: SchemaDict = {}

        for (table_name,) in table_rows: 
            columns = []
          
            pragma_query = f"PRAGMA table_info({_quote_identifier(table_name)});"

            for column in cursor.execute(pragma_query).fetchall():
                columns.append(
                    {
                        "name": column[1],
                        "type": column[2] or "UNKNOWN",
                    }
                )
            
            schema[table_name] = {"columns": columns}

        return schema

    except sqlite3.Error as exc:
        raise RuntimeError(f"Failed to extract database schema: {exc}") from exc

    finally:
        if connection is not None:
            connection.close()



def build_schema_context(schema: SchemaDict) -> str:
    
    table_blocks = []

    for table_name, table_data in schema.items():
        lines = [f"Table: {table_name}", "Columns:"]

        for column in table_data["columns"]:
            lines.append(f"- {column['name']} ({column['type']})")

        table_blocks.append("\n".join(lines))

    return "\n\n".join(table_blocks)



def save_schema_markdown(schema: SchemaDict, output_path: str | Path) -> None:
    #create a human-readable schema document. 
    path = Path(output_path).expanduser().resolve()
    path.parent.mkdir(parents=True, exist_ok=True)

    lines = ["# Chinook Database Schema", ""]

    for table_name, table_data in schema.items():
        lines.extend(
            [
                f"## {table_name}",
                "",
                "| Column | Type |",
                "|---|---|",
            ]
        )

        for column in table_data["columns"]:
            lines.append(f"| {column['name']} | {column['type']} |")

        lines.append("")

    path.write_text("\n".join(lines).rstrip() + "\n", encoding="utf-8")


def _quote_identifier(identifier: str) -> str:
    
    escaped_identifier = identifier.replace('"', '""')
    return f'"{escaped_identifier}"'
