import re
from unicodedata import normalize

import sqlparse


_BLOCKED_KEYWORDS = (
    "INSERT",
    "UPDATE",
    "DELETE",
    "DROP",
    "ALTER",
    "CREATE",
    "TRUNCATE",
    "PRAGMA",
    "ATTACH",
    "DETACH",
    "REPLACE",
    "VACUUM",
    "EXEC",
    "MERGE",
)


_BLOCKED_KEYWORD_PATTERN = re.compile(
    r"\b(" + "|".join(_BLOCKED_KEYWORDS) + r")\b",
    flags=re.IGNORECASE,
)


_ALLOWED_START_PATTERN = re.compile(r"^\s*(SELECT|WITH)\b", flags=re.IGNORECASE)



def validate_sql_query(query: str) -> tuple[bool, str]:
    normalized_query = _normalize_whitespace(query)

   
    if not normalized_query:
        return False, "Query is empty."

    
    if _contains_sql_comments(normalized_query):
        return False, "SQL comments are not allowed."

     
    query_without_trailing_semicolon = _strip_trailing_semicolon(normalized_query)

    
    if not query_without_trailing_semicolon:
        return False, "Query is empty."

    
    if ";" in query_without_trailing_semicolon:
        return False, "Multiple SQL statements are not allowed."


    parsed_statements = sqlparse.parse(query_without_trailing_semicolon)

    
    if not parsed_statements:
        return False, "Query is empty."

    
    if len(parsed_statements) != 1:
        return False, "Multiple SQL statements are not allowed."

    #Get statement type.
    statement = parsed_statements[0]
    statement_type = statement.get_type().upper()

   
    if not _starts_with_allowed_keyword(query_without_trailing_semicolon):
        return False, "Only SELECT queries are allowed."

    
    if statement_type not in {"SELECT", "UNKNOWN"}:
        return False, "Only SELECT queries are allowed."

    
    blocked_match = _BLOCKED_KEYWORD_PATTERN.search(query_without_trailing_semicolon)
    if blocked_match:
        operation = blocked_match.group(1).upper()
        return False, f"Unsafe SQL operation detected: {operation}"

    return True, "Query is safe."





def _normalize_whitespace(query: str) -> str:

    if query is None:
        return ""

    return " ".join(str(query).strip().split())



def _strip_trailing_semicolon(query: str) -> str:
    query = query.strip()

    if query.endswith(";"):
        return query[:-1].strip()

    return query



def _contains_sql_comments(query: str) -> bool:
    return "--" in query or "/*" in query or "*/" in query


def _starts_with_allowed_keyword(query: str) -> bool:
    return bool(_ALLOWED_START_PATTERN.match(query))


