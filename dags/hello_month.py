# dags/hello_month.py
from datetime import datetime

from airflow.sdk import DAG, CronDataIntervalTimetable
from airflow.providers.standard.operators.bash import BashOperator

# Jinja template: Airflow replaces this with the run's month, e.g. "202407"
MONTH = "{{ data_interval_start.strftime('%Y%m') }}"

with DAG(
    dag_id="hello_month",
    start_date=datetime(2024, 7, 1),
    # "0 0 1 * *" = at 00:00 on day 1 of every month (same as @monthly).
    # Data-interval timetable: each run covers one full month and starts after it ends.
    schedule=CronDataIntervalTimetable("0 0 1 * *", timezone="UTC"),
    catchup=False,
) as dag:

    bronze = BashOperator(
        task_id="bronze",
        bash_command=f"echo Bronze for month {MONTH}",
    )

    silver = BashOperator(
        task_id="silver",
        bash_command=f"echo Silver for month {MONTH}",
    )

    gold = BashOperator(
        task_id="gold",
        bash_command=f"echo Gold for month {MONTH}",
    )

    bronze >> silver >> gold