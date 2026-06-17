# test_pipeline.py

from sql_engine import process_question

DB_PATH = "Chinook_Sqlite.sqlite"

result = process_question(
    question="Which 5 artists have the most albums?",
    db_path=DB_PATH,
)

print("\nSUCCESS:")
print(result["success"])

print("\nSQL:")
print(result["sql"])

print("\nEXPLANATION:")
print(result["explanation"])

print("\nERROR:")
print(result["error"])

print("\nDATAFRAME:")
print(result["dataframe"])

from sql_engine import initialize_llm, test_llm_connection

llm = initialize_llm("qwen2.5-coder:14b")

print(test_llm_connection(llm))
