
import pandas as pd
import gradio as gr

from sql_engine import process_question


DB_PATH = "Chinook_Sqlite.sqlite"
MODEL_NAME = "qwen2.5-coder:7b"


def handle_question(question: str):
    try:
        result = process_question(
            question=question,
            db_path=DB_PATH,
            model_name=MODEL_NAME,
        )

        sql = result["sql"] or ""
        explanation = result["explanation"] or ""
        dataframe = result["dataframe"]

        if dataframe is None:
            dataframe = pd.DataFrame()

        if result["success"]:
            status = "Success: query executed safely."
        else:
            status = f"Error: {result['error'] or 'The question could not be processed.'}"

        return sql, explanation, dataframe, status

    except Exception as exc:
        return (
            "NOT_POSSIBLE",
            "The request could not be processed.",
            pd.DataFrame(),
            f"Error: {exc}",
        )


with gr.Blocks(title="Text-to-SQL Assistant") as app:
    gr.Markdown("# Text-to-SQL Assistant")
    gr.Markdown("Ask questions about the Chinook music store database.")

    question_input = gr.Textbox(
        label="Question",
        placeholder="Example: Which 10 artists have generated the most total revenue?",
        lines=3,
    )

    submit_button = gr.Button("Generate SQL and Run Query", variant="primary")

    sql_output = gr.Textbox(
        label="Generated SQL",
        lines=8,
        interactive=False,
    )

    explanation_output = gr.Textbox(
        label="Explanation",
        lines=4,
        interactive=False,
    )

    results_output = gr.Dataframe(
        label="Query Results",
        interactive=False,
    )

    status_output = gr.Textbox(
        label="Status",
        interactive=False,
    )

    submit_button.click(
        fn=handle_question,
        inputs=question_input,
        outputs=[
            sql_output,
            explanation_output,
            results_output,
            status_output,
        ],
    )


if __name__ == "__main__":
    app.launch()
