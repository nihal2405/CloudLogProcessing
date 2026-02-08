import logging
import uuid
import os
import pyodbc
import azure.functions as func

def process_log_file(myblob: func.InputStream):
    logging.info(f"Processing chunk blob: {myblob.name}, Size: {myblob.length} bytes")

    # Read lines
    content = myblob.read().decode('utf-8')
    lines = content.splitlines()
    logging.info(f"Read {len(lines)} lines from blob")

    # Connect to Azure SQL
    conn_str = os.environ["SQL_CONNECTION_STRING"]
    conn = pyodbc.connect(conn_str)
    cursor = conn.cursor()
    logging.info("Connected to Azure SQL Database")

    # Insert error lines
    for line in lines:
        if "ERROR" in line:
            log_id = str(uuid.uuid4())
            logging.info(f"Found error line: {line.strip()}")
            try:
                cursor.execute(
                    """
                    INSERT INTO ErrorLogs (LogID, OriginalText, Category)
                    VALUES (?, ?, ?)
                    """,
                    log_id, line.strip(), "Error"
                )
            except Exception as ie:
                logging.error(f"Insert failed for '{line}': {ie}")

    conn.commit()
    cursor.close()
    conn.close()
    logging.info("Inserted error logs into SQL successfully.")
