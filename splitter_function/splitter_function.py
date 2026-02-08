import logging
import os
import uuid
import azure.functions as func
from azure.storage.blob import BlobServiceClient

def splitter_function(myblob: func.InputStream):
    logging.info(f"Splitter triggered for blob: {myblob.name}, Size: {myblob.length} bytes")
    
    # Avoid re‑splitting if this blob is already a chunk
    if "chunk_" in myblob.name:
        logging.info(f"Blob {myblob.name} is already a chunk. Skipping.")
        return

    # Read entire blob
    content = myblob.read()
    total_size = len(content)
    logging.info(f"Total blob size: {total_size} bytes")

    # 10 MB chunk size
    chunk_size = 10 * 1024 * 1024

    # Azure Blob client
    conn_str = os.environ["AzureWebJobsStorage"]
    blob_service = BlobServiceClient.from_connection_string(conn_str)
    container_client = blob_service.get_container_client("chunks")

    # If small file, upload as single chunk
    if total_size <= chunk_size:
        chunk_name = f"{os.path.splitext(myblob.name)[0]}_chunk_{uuid.uuid4().hex}{os.path.splitext(myblob.name)[1]}"
        container_client.upload_blob(name=chunk_name, data=content, overwrite=True)
        logging.info(f"Uploaded small file as chunk: {chunk_name}")
        return

    # Otherwise split into multiple chunks
    for offset in range(0, total_size, chunk_size):
        chunk_data = content[offset:offset + chunk_size]
        base, ext = os.path.splitext(myblob.name)
        chunk_name = f"{base}_chunk_{uuid.uuid4().hex}{ext}"
        container_client.upload_blob(name=chunk_name, data=chunk_data, overwrite=True)
        logging.info(f"Uploaded chunk: {chunk_name}")
