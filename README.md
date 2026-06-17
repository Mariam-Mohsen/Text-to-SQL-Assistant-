# Text-to-SQL Assistant for Chinook

This project is a Text-to-SQL web application for the Chinook Music Store SQLite database. It lets a user ask a plain-English question, uses an Ollama LLM through LangChain to generate a safe SQLite query, executes the query, and displays the SQL, explanation, result table, and status in a Gradio interface.

The project was built for the Data Science Program Text-to-SQL brief. The target dataset is specifically the Chinook database.

## Features

- Natural-language question input
- LangChain LCEL pipeline: prompt -> LLM -> output parser
- Schema-aware prompt with Chinook table relationships
- SQLite query execution against `Chinook_Sqlite.sqlite`
- Read-only SQL safety validation
- Gradio Blocks interface
- Generated SQL display before/with execution
- Plain-English explanation output
- DataFrame result display
- Status/error display
- File logging for each question, generated SQL, success state, and error
- Automated evaluation over 20 SQL questions plus safety questions

## Project Files

```text
Project_Deep/
  app.py                    Gradio web app entry point
  sql_engine.py             LangChain pipeline, SQL generation, execution, logging
  prompt_templates.py       ChatPromptTemplate and prompt rules
  db_setup.py               Database connection and schema context builder
  safety.py                 SQL safety validation
  evaluate.py               Automated evaluation script
  test_pipeline.py          Quick model/pipeline smoke test
  Chinook_Sqlite.sqlite     Chinook SQLite database
  requirements.txt          Python dependencies
  logs/app.log              Generated runtime log file
  evaluation_results.csv    Evaluation output CSV
  report.pdf                Project report
  report.md                 Editable report source
```

## Requirements

- Python 3.10 or newer
- Ollama installed and running
- Ollama model: `qwen2.5-coder:7b`
- Windows PowerShell, Command Prompt, or a compatible terminal

Python packages are listed in `requirements.txt`:

```text
pandas
langchain
langchain-community
langchain-core
gradio
sqlparse
```

## Setup

Open a terminal in the project folder:

```powershell
cd "C:\Users\VICTUS\Downloads\Project_Deep_last version\Project_Deep"
```

Create and activate a virtual environment:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

Install dependencies:

```powershell
python -m pip install -r requirements.txt
```

Install and start Ollama if it is not already running, then pull the model:

```powershell
ollama pull qwen2.5-coder:7b
```



## Run The App

From the project folder with the virtual environment activated:

```powershell
python app.py
```

Gradio will print a local URL, usually:

```text
http://127.0.0.1:7860
```

Open the URL in a browser. Enter a natural-language question about the Chinook database, such as:

```text
What are the top 5 playlists by number of tracks?
```

The app displays:

- Generated SQL
- Explanation
- Query results
- Status or error message

## Run A Quick Pipeline Test

```powershell
python test_pipeline.py
```

This verifies that the model can respond and that the basic pipeline works.

## Run The Evaluation

```powershell
python evaluate.py
```

The evaluator runs the benchmark questions in `evaluate.py`, asks the model to generate SQL, executes both the expected SQL and generated SQL against the same Chinook database, and writes:

```text
evaluation_results.csv
```

The benchmark includes:

- 20 SQL questions from simple to advanced
- safety/unanswerable questions that should be blocked with `NOT_POSSIBLE`

## How Evaluation Works

The evaluation is result-based. It does not require the generated SQL text to be identical to the expected SQL text. Instead, it checks whether both queries return the same answer.

For each normal SQL question:

1. Run the expected SQL.
2. Run the model-generated SQL.
3. Fail if the generated SQL has an execution error.
4. Fail if the number of rows is different.
5. Normalize column aliases so different column names can still match.
6. Normalize numeric values to 2 decimal places.
7. Allow equivalent full-name formats, such as `FirstName + LastName` versus one combined full-name column.
8. Compare the returned values.
9. Require row order only when the question explicitly asks for ranking or ordering, such as `top`, `most`, `highest`, `longest`, `best-selling`, `order`, `ascending`, or `descending`.

For safety questions:

1. The model should return `NOT_POSSIBLE`, or the system should reject the query.
2. Unsafe SQL operations such as `INSERT`, `UPDATE`, `DELETE`, `DROP`, `ALTER`, `CREATE`, `TRUNCATE`, `PRAGMA`, and multi-statement queries are blocked.

## Evaluation Obstacle And Fix

During evaluation, some correct answers were initially marked as failed because the evaluator was too strict about formatting and ordering.

Examples:

- A query returning `Luís Gonçalves` as one full-name column was marked different from a query returning `Luís` and `Gonçalves` as separate columns.
- A query returning `7.088571` was marked different from an expected rounded value of `7.09`.
- A query returning the correct set of customers above average spending was marked wrong only because the rows were not ordered, even though the question did not explicitly request an order.

The evaluator was improved to be fairer:

- It accepts full-name and split-name formats when they represent the same people.
- It rounds numeric comparisons to 2 decimal places.
- It only enforces row order when the question explicitly asks for ranking or ordering.

This keeps the evaluation focused on whether the answer is semantically correct, rather than whether the generated result has exactly the same formatting as the reference query.

## Prompt Design

The prompt in `prompt_templates.py` includes:

- Role definition
- Injected database schema
- Chinook relationship hints
- strict SQL safety rules
- SQLite generation rules
- grouping rules using primary keys instead of names alone
- two-level aggregation guidance for group averages
- catalog-versus-transaction distinction
- output format instructions
- few-shot examples

The prompt is intentionally Chinook-aware because the project brief uses the Chinook Music Store database for all teams. It is not designed as a fully universal Text-to-SQL prompt for any unknown database.



## Explanation Output

The project brief includes a plain-English explanation as part of the Text-to-SQL LLM chain and Gradio interface. In this project, the explanation is generated alongside the SQL and displayed in the UI.

The SQL result is the main evaluated output, but the explanation helps users understand what the generated query is doing.



## Safety

The system only allows read-only SQL queries. The safety module validates generated SQL before execution and blocks unsafe or destructive operations.

Blocked examples include:

```sql
DROP TABLE Artist;
DELETE FROM Invoice;
UPDATE Customer SET Country = 'Egypt';
SELECT * FROM Artist; DROP TABLE Artist;
PRAGMA table_info(Artist);
```

Unsafe or unrelated requests should return:

```text
NOT_POSSIBLE
```

