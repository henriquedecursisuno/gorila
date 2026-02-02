##0827

"""
DAG do Airflow para extrair JSONs da API do Gorila e salvar no bucket S3.

Objetivo
--------
- Extrair os .json da API do Gorila e colocar no bucket AWS S3

"""

import logging
from datetime import datetime
from typing import Any, Dict

from airflow import DAG
from airflow.utils.task_group import TaskGroup
from airflow.hooks.base import BaseHook
from airflow.operators.empty import EmptyOperator
from airflow.operators.python import PythonOperator

from src.gorila.gorila_raw_operator import GorilaRawToS3Operator


logger = logging.getLogger(__name__)

"""
def _notify_slack_on_failure(context: Dict[str, Any]) -> None:
    ##Callback padrão do Airflow para falhas.



    dag_id = getattr(context.get("dag"), "dag_id", "<unknown>")
    task_id = getattr(context.get("task_instance"), "task_id", "<unknown>")
    run_id = context.get("run_id", "<unknown>")
    execution_date = context.get("ds", "<unknown>")
    exception = context.get("exception")

    try:
        slack_conn = BaseHook.get_connection("slack_key")
        slack_key = (slack_conn.password or "").strip()
    except Exception as e:
        logger.exception("Falha ao carregar connection slack_key: %s", e)
        return

    message = (
        f"❌ FALHA na DAG *{dag_id}*\n"
        f"• Task: *{task_id}*\n"
        f"• Run: `{run_id}`\n"
        f"• Data: `{execution_date}`\n"
        f"• Erro: `{exception}`"
    )


    try:
        from utils.packages_suno.messages import send_slack_message  # type: ignore

        send_slack_message(
            message=message,
            slack_key=slack_key,
            channel="alarmisticas",
            icon_emoji=":alert:",
        )
        return
    except Exception:
        logger.exception("Falha ao enviar Slack via utils.packages_suno.messages. Usando fallback.")

    # 2) Fallback simples (requests)
    try:
        import requests

        requests.post(
            url="https://slack.com/api/chat.postMessage",
            data=(
                '{'
                f'"channel": "alarmisticas", '
                f'"text": "{message}", '
                '"as_user": "true", '
                '"icon_emoji": ":alert:"'
                '}'
            ),
            headers={
                "Content-Type": "application/json",
                "Accept": "*/*",
                "Authorization": f"Bearer {slack_key}",
            },
            timeout=20,
        )
    except Exception:
        logger.exception("Falha ao enviar Slack (fallback).")
"""

# ============================
# DAG
# ============================

DEFAULT_ARGS = {
    "owner": "advisory",
    "depends_on_past": False,
    "start_date": datetime(2025, 12, 16),
    "retries": 0,
    ##"on_failure_callback": _notify_slack_on_failure,
}

# Connections
AWS_CONN_ID = "aws_suno_lakehouse"
CONN_GORILA_CONSULTORIA = "conn_gorila_consultoria"
CONN_GORILA_WEALTH = "conn_gorila_wealth"


with DAG(
    dag_id="gorila_dag",
    default_args=DEFAULT_ARGS,
    schedule="0 1 * * *",  # todo dia 01:00
    catchup=False,
    max_active_runs=1,
    tags=["gorila", "advisory"],
    description="Extrai JSONs do Gorila e grava no S3 (RAW)",
) as dag:
    start = EmptyOperator(task_id="start")

    export_consultoria = GorilaRawToS3Operator(
         task_id="export_consultoria",
         area="consultoria",
         gorila_conn_id=CONN_GORILA_CONSULTORIA,
         aws_conn_id=AWS_CONN_ID,
         s3_bucket="suno-lakehouse",
         s3_prefix_base="raw/gorila",
         delete_local=True,
     )

    export_wealth = GorilaRawToS3Operator(
         task_id="export_wealth",
         area="wealth",
         gorila_conn_id=CONN_GORILA_WEALTH,
         aws_conn_id=AWS_CONN_ID,
         s3_bucket="suno-lakehouse",
         s3_prefix_base="raw/gorila",
         delete_local=True,
     )

    end = EmptyOperator(task_id="end")



    # ============================
    # Snowflake Loading (Stage Approach)
    # ============================
    from src.gorila.snowflake_utils import (
    DYNAMIC_TABLES,
    get_copy_sql,
    get_refresh_stage_sql,
    get_refresh_dynamic_table_sql,
    )
    
    def execute_snowflake(sql, conn_id):
        from airflow.hooks.base import BaseHook
        from utils.packages_suno.snowflake_io import SnowflakeIO
        
        # Recupera a connection e o extra
        conn = BaseHook.get_connection(conn_id)
        extra = conn.extra_dejson
        
        # Snowflake
        client = SnowflakeIO(
            user=conn.login,
            password=conn.password,
            private_key=extra.get('private_key_content'),
            account=extra.get('account'),
            warehouse=extra.get('warehouse'),
            database=extra.get('database') or "RAW",
            schema=conn.schema or "GORILA"
        )
        try:
            client.execute_query(sql)
        finally:
            client.close_connection()
    
    SNOWFLAKE_CONN_ID = "snowflake_conn"
    


    # ==========================================
    # 2. Refresh Stage (Opcional, mas útil)
    # ==========================================
    refresh_stage = PythonOperator(
        task_id="refresh_stage",
        python_callable=execute_snowflake,
        op_kwargs={
            "sql": get_refresh_stage_sql(),
            "conn_id": SNOWFLAKE_CONN_ID,
        },
    )

    # ==========================================
    # 2.1 Create Table if not exists
    # ==========================================


    # ==========================================
    # 3. Load Snowflake (Grupos por Área)
    # ==========================================
    
    # Marcador para fim da carga raw
    load_group_end = EmptyOperator(task_id="ready_for_curated")
    
    # Lista para armazenar os grupos de carga e conectar depois
    load_tasks = []

    for area in ["consultoria", "wealth"]:
        with TaskGroup(group_id=f"load_snowflake_{area}") as load_group:
            
            # Agora temos apenas 1 comando COPY que carrega TUDO da pasta do dia
            copy_into = PythonOperator(
                task_id=f"copy_raw_gorila_{area}",
                python_callable=execute_snowflake,
                op_kwargs={
                    "sql": get_copy_sql(area),
                    "conn_id": SNOWFLAKE_CONN_ID,
                },
            )
        
        # Guarda o grupo para conectar no final
        load_tasks.append(load_group)


    # ==========================================
    # 4. Curated (Refresh Dynamic Tables)
    # ==========================================
    
    refresh_curated_task = None
    if DYNAMIC_TABLES:
        with TaskGroup(group_id="refresh_curated") as refresh_group:
            for dt in DYNAMIC_TABLES:
                PythonOperator(
                    task_id=f"refresh_{dt.lower()}",
                    python_callable=execute_snowflake,
                    op_kwargs={
                        "sql": get_refresh_dynamic_table_sql(dt),
                        "conn_id": SNOWFLAKE_CONN_ID,
                    },
                )
        refresh_curated_task = refresh_group


    # ==========================================
    # WIRING (Topologia Linear)
    # ==========================================
    
    # 1. Start -> Exports
    start >> [export_consultoria, export_wealth]
    
    # 2. Exports -> Refresh Stage
    [export_consultoria, export_wealth] >> refresh_stage

    start >> refresh_stage
    
    # 3. Refresh Stage -> Load Groups
    refresh_stage >> load_tasks
    
    # 4. Load Groups -> Load End
    load_tasks >> load_group_end
    
    # 5. Load End -> Curated -> End
    if refresh_curated_task:
        load_group_end >> refresh_curated_task >> end
    else:
        load_group_end >> end


