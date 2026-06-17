
from typing import Any
from pathlib import Path
import logging
import re
import sqlite3

import pandas as pd
from langchain_community.chat_models import ChatOllama
from langchain_core.output_parsers import StrOutputParser

from db_setup import build_schema_context, extract_schema, get_connection
from prompt_templates import get_text_to_sql_prompt
from safety import validate_sql_query


LOGGER_NAME = "text_to_sql_app"
LOG_PATH = Path("logs") / "app.log"



def setup_logging() -> logging.Logger:
    logger = logging.getLogger(LOGGER_NAME)
    logger.setLevel(logging.INFO)
    logger.propagate = False

    if logger.handlers:
        return logger

    LOG_PATH.parent.mkdir(parents=True, exist_ok=True)

    formatter = logging.Formatter(
        "%(asctime)s | %(levelname)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    file_handler = logging.FileHandler(LOG_PATH, encoding="utf-8")
    file_handler.setFormatter(formatter)

    console_handler = logging.StreamHandler()
    console_handler.setFormatter(formatter)

    logger.addHandler(file_handler)
    logger.addHandler(console_handler)

    return logger

def initialize_llm(model_name: str = "llama3") -> ChatOllama:
    return ChatOllama(
        model=model_name,
        temperature=0,
    )   


def test_llm_connection(llm: Any) -> bool:
    try:
        response = llm.invoke("Respond with the single word: OK")
        content = _extract_response_content(response)
        return "OK" in content.upper()

    except Exception:
        return False

def build_sql_chain(llm: Any, schema_context: str) -> Any:
    prompt = get_text_to_sql_prompt()
    return prompt.partial(schema=schema_context) | llm | StrOutputParser()


def parse_llm_response(raw_response: str) -> dict[str, str]:
    raw_text = raw_response or ""
    cleaned_text = _strip_markdown_code_fences(raw_text).strip()

    result = {
        "sql": "NOT_POSSIBLE",
        "explanation": "The model response could not be parsed.",
        "raw_response": raw_text,
    }

   
    sql_match = re.search(
        r"SQL_QUERY:\s*(.*?)(?=\n\s*EXPLANATION:|$)",
        cleaned_text,
        flags=re.IGNORECASE | re.DOTALL,
    )

       
    explanation_match = re.search(
        r"EXPLANATION:\s*(.*)$",
        cleaned_text,
        flags=re.IGNORECASE | re.DOTALL,
    )

  
    if not sql_match:
        return result


    sql = sql_match.group(1).strip() or "NOT_POSSIBLE"
    explanation = (
        explanation_match.group(1).strip()
        if explanation_match
        else "No explanation was provided by the model."
    )

    result["sql"] = sql
    result["explanation"] = explanation
    return result


def generate_sql(question: str, chain: Any) -> dict[str, str]:
    if not question or not question.strip():
        return {
            "sql": "NOT_POSSIBLE",
            "explanation": "Question cannot be empty.",
            "raw_response": "",
        }

    try:
        raw_response = chain.invoke({"question": question.strip()})
    except Exception as exc:
        raise RuntimeError(
            "Failed to generate SQL. Make sure Ollama is running and the model is available."
        ) from exc

    return parse_llm_response(str(raw_response))



def execute_query(query: str, db_path: str) -> pd.DataFrame:
    is_safe, message = validate_sql_query(query)

    if not is_safe:
        raise ValueError(message)

    connection: sqlite3.Connection | None = None

    try:
     
        connection = get_connection(db_path)
        return pd.read_sql_query(query, connection)

    except (FileNotFoundError, ConnectionError):
        raise

    except sqlite3.Error as exc:
        raise RuntimeError(f"SQL execution failed: {exc}") from exc

    except pd.errors.DatabaseError as exc:
        raise RuntimeError(f"SQL execution failed: {exc}") from exc

    finally:
        if connection is not None:
            connection.close()

 

def process_question(
    question: str,
    db_path: str,
    model_name: str = "llama3",
) -> dict[str, object]:
    logger = setup_logging()
    cleaned_question = (question or "").strip()


    if not cleaned_question:
        result = _build_result(
            success=False,
            question="",
            sql="NOT_POSSIBLE",
            explanation="Question cannot be empty.",
            dataframe=None,
            error="Question cannot be empty.",
        )
        _log_interaction(logger, result)
        return result

  
    try:
        schema = extract_schema(db_path)
        schema_context = build_schema_context(schema)


    except Exception as exc:
        result = _build_result(
            success=False,
            question=cleaned_question,
            sql="NOT_POSSIBLE",
            explanation="Database setup failed.",
            dataframe=None,
            error=str(exc),
        )
        _log_interaction(logger, result)
        return result


    try:
        llm = initialize_llm(model_name)
        chain = build_sql_chain(llm, schema_context)
        generated = generate_sql(cleaned_question, chain)

        sql = generated.get("sql", "NOT_POSSIBLE").strip() or "NOT_POSSIBLE"
        explanation = generated.get("explanation", "").strip()

    except Exception as exc:
        result = _build_result(
            success=False,
            question=cleaned_question,
            sql="NOT_POSSIBLE",
            explanation="LLM generation failed.",
            dataframe=None,
            error=str(exc),
        )
        _log_interaction(logger, result)
        return result

  
    if sql.upper() == "NOT_POSSIBLE":
        result = _build_result(
            success=False,
            question=cleaned_question,
            sql="NOT_POSSIBLE",
            explanation=explanation,
            dataframe=None,
            error=explanation or "The question could not be answered.",
        )
        _log_interaction(logger, result)
        return result

  
    is_safe, validation_message = validate_sql_query(sql)

  
    if not is_safe:
        result = _build_result(
            success=False,
            question=cleaned_question,
            sql=sql,
            explanation=explanation,
            dataframe=None,
            error=validation_message,
        )
        _log_interaction(logger, result)
        return result

    
    try:
        dataframe = execute_query(sql, db_path)

    except Exception as exc:
        result = _build_result(
            success=False,
            question=cleaned_question,
            sql=sql,
            explanation=explanation,
            dataframe=None,
            error=str(exc),
        )
        _log_interaction(logger, result)
        return result

    result = _build_result(
        success=True,
        question=cleaned_question,
        sql=sql,
        explanation=explanation,
        dataframe=dataframe,
        error=None,
    )
    _log_interaction(logger, result)
    return result


def _build_result(
    success: bool,
    question: str,
    sql: str,
    explanation: str,
    dataframe: pd.DataFrame | None,
    error: str | None,
) -> dict[str, object]:
    return {
        "success": success,
        "question": question,
        "sql": sql,
        "explanation": explanation,
        "dataframe": dataframe,
        "error": error,
    }


def _log_interaction(logger: logging.Logger, result: dict[str, object]) -> None:
    message = (
        "question=%r | sql=%r | success=%s | error=%r"
        % (
            result["question"],
            result["sql"],
            result["success"],
            result["error"],
        )
    )

    if result["success"]:
        logger.info(message)
    else:
        logger.warning(message)


def _extract_response_content(response: Any) -> str:
    content = getattr(response, "content", response)

    if content is None:
        return ""

    return str(content).strip()


def _strip_markdown_code_fences(text: str) -> str:
    lines = []

    for line in text.splitlines():
        stripped_line = line.strip()

        if stripped_line.startswith("```"):
            continue

        lines.append(line)

    return "\n".join(lines)
