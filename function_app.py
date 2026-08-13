import json
import logging
import os

import azure.functions as func
import mssql_python
import mssql_python

app = func.FunctionApp(http_auth_level=func.AuthLevel.FUNCTION)


def get_connection():
    server = os.environ["SQL_SERVER"]
    database = os.environ["SQL_DATABASE"]

    connection_string = (
        f"Server=tcp:{server},1433;"
        f"Database={database};"
        "Encrypt=yes;"
        "TrustServerCertificate=no;"
        "Authentication=ActiveDirectoryMSI;"
    )

    return mssql_python.connect(connection_string)


@app.route(route="debug", methods=["GET"])
def debug(req: func.HttpRequest) -> func.HttpResponse:
    return func.HttpResponse(
        json.dumps({
            "mssql_python_version": getattr(mssql_python, "__version__", "unknown"),
            "sql_server": os.environ.get("SQL_SERVER"),
            "sql_database": os.environ.get("SQL_DATABASE"),
            "auth_mode": "ActiveDirectoryMSI"
        }),
        mimetype="application/json"
    )

@app.route(
    route="weddings/{wedding_id:int}/cost-items",
    methods=["GET"]
)
def get_cost_items(req: func.HttpRequest) -> func.HttpResponse:
    wedding_id = req.route_params.get("wedding_id")

    try:
        conn = get_connection()
        cursor = conn.cursor()

        cursor.execute(
            """
            SELECT
                cost_id,
                wedding_id,
                vendor_id,
                category,
                description,
                amount_low,
                amount_high,
                amount_actual,
                status,
                source_type,
                source_url,
                source_date,
                notes
            FROM dbo.CostItems
            WHERE wedding_id = ?
            ORDER BY cost_id
            """,
            (wedding_id,)
        )

        columns = [column[0] for column in cursor.description]
        rows = [dict(zip(columns, row)) for row in cursor.fetchall()]

        cursor.close()
        conn.close()

        return func.HttpResponse(
            json.dumps(
                {
                    "wedding_id": int(wedding_id),
                    "cost_items": rows
                },
                default=str
            ),
            mimetype="application/json",
            status_code=200
        )

    except Exception as e:
        logging.exception("Failed to read cost items")

        return func.HttpResponse(
            json.dumps({"error": str(e)}),
            mimetype="application/json",
            status_code=500
        )