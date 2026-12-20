from sqlalchemy import inspect, text
from sqlalchemy.engine import Engine


def migrate_quiz_attempts(engine: Engine) -> None:
    inspector = inspect(engine)
    if "quiz_attempts" not in inspector.get_table_names():
        return

    columns = {column["name"] for column in inspector.get_columns("quiz_attempts")}
    additions = {
        "session_id": "VARCHAR(36)",
        "snapshot": "JSON",
        "passed": "BOOLEAN",
    }
    with engine.begin() as connection:
        for column, sql_type in additions.items():
            if column not in columns:
                connection.execute(text(f"ALTER TABLE quiz_attempts ADD COLUMN {column} {sql_type}"))

        indexes = {index["name"] for index in inspect(connection).get_indexes("quiz_attempts")}
        unique_constraints = inspect(connection).get_unique_constraints("quiz_attempts")
        has_unique_session = any(constraint.get("column_names") == ["session_id"] for constraint in unique_constraints)
        if not has_unique_session and "uq_quiz_attempts_session_id" not in indexes:
            connection.execute(text("CREATE UNIQUE INDEX uq_quiz_attempts_session_id ON quiz_attempts (session_id)"))

        connection.execute(text("DELETE FROM quiz_attempts WHERE completed_at IS NULL"))
