import logging
import json
import os
import re
import azure.functions as func
from azure.functions import EventGridEvent

# --- LAZY INITIALIZATION (THIS FIXES YOUR PROBLEM) ---
blob_service_client = None
cosmos_container = None

def get_blob_service_client():
    global blob_service_client
    if blob_service_client is None:
        from azure.storage.blob import BlobServiceClient
        conn_str = os.environ["STORAGE_CONNECTION_STRING"]
        blob_service_client = BlobServiceClient.from_connection_string(conn_str)
    return blob_service_client

def get_cosmos_container():
    global cosmos_container
    if cosmos_container is None:
        from azure.cosmos import CosmosClient
        endpoint = os.environ["COSMOS_ENDPOINT"]
        key = os.environ["COSMOS_KEY"]
        database_name = os.environ["COSMOS_DATABASE"]
        container_name = os.environ["COSMOS_CONTAINER"]

        client = CosmosClient(endpoint, key)
        database = client.get_database_client(database_name)
        cosmos_container = database.get_container_client(container_name)
    return cosmos_container

# --- Helper functions (same as before) ---
def is_text_file(content_type: str, blob_name: str) -> bool:
    if content_type and content_type.startswith("text/"):
        return True
    text_ext = {'.txt', '.md', '.markdown', '.csv', '.log', '.json', '.xml', '.html', '.htm', '.css', '.js'}
    return any(blob_name.lower().endswith(ext) for ext in text_ext)

def extract_title(content: str, blob_name: str) -> str:
    lines = [l.strip() for l in content.splitlines() if l.strip()]
    if not lines:
        return "Untitled"
    first = lines[0]
    if first.startswith("# "):
        return first[2:].strip()
    h1 = re.search(r'<h1[^>]*>(.*?)</h1>', content, re.I)
    if h1:
        return re.sub(r'<[^>]+>', '', h1.group(1)).strip()
    return first[:100]

def count_words(content: str) -> int:
    return len(re.findall(r'\b\w+\b', content))

# --- Main function ---
def main(event: EventGridEvent) -> None:
    logging.info(f"Event received: {event.id}")

    data = event.get_json()
    blob_url = data["data"]["url"]
    logging.info(f"Processing blob: {blob_url}")

    try:
        # Now safe to initialize clients
        blob_client = get_blob_service_client().get_blob_client_from_url(blob_url)
        props = blob_client.get_blob_properties()
        blob_name = props.name.split("/")[-1]
        download = blob_client.download_blob()
        content = download.readall().decode("utf-8", errors="ignore")

        title = "Binary File"
        word_count = 0
        if is_text_file(props.content_settings.content_type, blob_name):
            title = extract_title(content, blob_name)
            word_count = count_words(content)

        document = {
            "id": blob_name,
            "blobName": blob_name,
            "container": props.container,
            "url": blob_url,
            "size": props.size,
            "contentType": props.content_settings.content_type or "",
            "title": title,
            "wordCount": word_count,
            "uploadedOn": props.creation_time.isoformat()
        }

        get_cosmos_container().upsert_item(document)
        logging.info(f"Indexed: {blob_name} | '{title}' | {word_count} words")

    except Exception as e:
        logging.error(f"Failed to process {blob_url}: {str(e)}", exc_info=True)
        raise