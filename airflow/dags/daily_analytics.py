from datetime import datetime
from airflow import DAG
from airflow.operators.bash import BashOperator
from airflow.operators.postgres_operator import PostgresOperator
from airflow.operators.python import PythonOperator
from airflow.providers.postgres.hooks.postgres import PostgresHook
from airflow.operators.empty import EmptyOperator


default_args = {
    "owner": "docsearch",
    "depends_on_past": False,
    "retries": 2,
    "retry_delay": 300,
}


def check_postgres_connection():
    hook = PostgresHook(postgres_conn_id="docsearch_postgres")
    conn = hook.get_conn()
    cursor = conn.cursor()
    cursor.execute("SELECT 1")
    cursor.close()
    conn.close()


with DAG(
    dag_id="daily_analytics",
    default_args=default_args,
    description="Daily log aggregation and analytics pipeline",
    schedule_interval="@daily",
    start_date=datetime(2024, 1, 1),
    catchup=False,
    tags=["analytics", "spark", "daily"],
) as dag:

    start = EmptyOperator(task_id="start")

    check_db = PythonOperator(
        task_id="check_postgres_connection",
        python_callable=check_postgres_connection,
    )

    ensure_table = PostgresOperator(
        task_id="ensure_metrics_table",
        postgres_conn_id="docsearch_postgres",
        sql="""
            CREATE TABLE IF NOT EXISTS daily_metrics (
                id SERIAL PRIMARY KEY,
                date DATE NOT NULL,
                hour TIMESTAMP NOT NULL,
                total_requests INTEGER,
                avg_response_time_ms DOUBLE PRECISION,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(date, hour)
            );
        """,
    )

    run_spark_job = BashOperator(
        task_id="run_spark_aggregation",
        bash_command=(
            "cd /opt/spark_scripts && "
            "python spark_aggregate.py"
        ),
        env={
            "MINIO_ENDPOINT": "http://minio:9000",
            "MINIO_ACCESS_KEY": "minioadmin",
            "MINIO_SECRET_KEY": "minioadmin123",
            "LOGS_BUCKET": "system-logs",
            "METRICS_TABLE": "daily_metrics",
            "POSTGRES_HOST": "postgres",
            "POSTGRES_DB": "docsearch_analytics",
            "POSTGRES_USER": "docsearch",
            "POSTGRES_PASSWORD": "docsearch_pass_2024",
        },
    )

    end = EmptyOperator(task_id="end")

    start >> check_db >> ensure_table >> run_spark_job >> end
