# dags/hello_month.py
from datetime import datetime

from airflow.sdk import DAG
from airflow.providers.standard.operators.bash import BashOperator

# Jinja template: Airflow replaces this with the run's month, e.g. "202407"
MONTH = "{{ data_interval_start.strftime('%Y%m') }}"

with DAG(
    dag_id="hello_month",            # the name shown in the Airflow UI
    start_date=datetime(2024, 7, 1), # first interval the DAG may run for
    schedule="@monthly",             # one run per calendar month
    catchup=False,                   # don't auto-create runs for past months (yet)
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

    bronze >> silver >> gold   # dependencies: bronze, then silver, then gold