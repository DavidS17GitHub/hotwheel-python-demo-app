"""Azure Blob Storage helpers for uploading / downloading images."""

import uuid
from pathlib import Path
from azure.storage.blob import BlobServiceClient
from app.config import get_settings


def get_blob_service_client() -> BlobServiceClient | None:
    """Return a BlobServiceClient if a connection string is configured."""
    settings = get_settings()
    if not settings.azure_storage_connection_string:
        return None
    return BlobServiceClient.from_connection_string(settings.azure_storage_connection_string)


def upload_image(file_bytes: bytes, filename: str, content_type: str) -> str | None:
    """
    Upload an image to Azure Blob Storage.
    Returns the public URL of the uploaded blob, or None on failure.
    """
    client = get_blob_service_client()
    if client is None:
        return None

    settings = get_settings()
    container_client = client.get_container_client(settings.azure_storage_container_name)

    # Ensure container exists
    try:
        container_client.create_container()
    except Exception:
        pass  # container already exists

    # Generate a unique blob name
    ext = Path(filename).suffix or ".jpg"
    blob_name = f"hotwheels/{uuid.uuid4().hex}{ext}"

    blob_client = container_client.get_blob_client(blob_name)
    blob_client.upload_blob(file_bytes, overwrite=True, content_type=content_type)

    return blob_client.url


def delete_image(blob_url: str) -> bool:
    """Delete an image from Azure Blob Storage by its URL."""
    client = get_blob_service_client()
    if client is None:
        return False

    settings = get_settings()
    container_client = client.get_container_client(settings.azure_storage_container_name)

    # Extract blob name from URL
    url_path = blob_url.split(f"{settings.azure_storage_container_name}/")[-1]
    if not url_path:
        return False

    blob_client = container_client.get_blob_client(url_path)
    blob_client.delete_blob()
    return True
