"""Azure Blob Storage helpers for uploading, linking and deleting images."""

import logging
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import unquote, urlsplit

from azure.core.exceptions import ResourceExistsError, ResourceNotFoundError
from azure.storage.blob import (
    BlobSasPermissions,
    BlobServiceClient,
    ContentSettings,
    generate_blob_sas,
)

from app.config import get_settings

logger = logging.getLogger(__name__)


def get_blob_service_client() -> BlobServiceClient | None:
    """Return a BlobServiceClient if a connection string is configured."""
    settings = get_settings()
    if not settings.azure_storage_connection_string:
        return None
    return BlobServiceClient.from_connection_string(settings.azure_storage_connection_string)


def _blob_name(blob_url: str) -> str | None:
    """Extract the blob name from a blob URL in the configured container."""
    container = get_settings().azure_storage_container_name
    path = unquote(urlsplit(blob_url).path)
    return path.partition(f"/{container}/")[2] or None


def upload_image(file_bytes: bytes, filename: str, content_type: str) -> str | None:
    """
    Upload an image to Azure Blob Storage.
    Returns the blob URL, or None if storage is not configured.
    Raises an exception if the upload fails.
    """
    client = get_blob_service_client()
    if client is None:
        return None

    settings = get_settings()
    container_client = client.get_container_client(settings.azure_storage_container_name)

    # Ensure container exists (it is private by default)
    try:
        container_client.create_container()
    except ResourceExistsError:
        pass

    # Generate a unique blob name
    ext = Path(filename).suffix or ".jpg"
    blob_name = f"hotwheels/{uuid.uuid4().hex}{ext}"

    blob_client = container_client.get_blob_client(blob_name)
    blob_client.upload_blob(
        file_bytes,
        overwrite=True,
        content_settings=ContentSettings(content_type=content_type),
    )

    return blob_client.url


def get_image_url(blob_url: str | None) -> str | None:
    """
    Return a URL the browser can load: the blob URL plus a read-only SAS token
    valid for 1 hour, so the container does not need public access.
    """
    if not blob_url:
        return None

    client = get_blob_service_client()
    account_key = getattr(getattr(client, "credential", None), "account_key", None)
    blob_name = _blob_name(blob_url)
    if not account_key or not blob_name:
        return blob_url

    sas = generate_blob_sas(
        account_name=client.account_name,
        container_name=get_settings().azure_storage_container_name,
        blob_name=blob_name,
        account_key=account_key,
        permission=BlobSasPermissions(read=True),
        expiry=datetime.now(timezone.utc) + timedelta(hours=1),
    )
    return f"{blob_url}?{sas}"


def download_image(blob_url: str):
    """Return (chunk iterator, content type) for a stored image, or None."""
    client = get_blob_service_client()
    blob_name = _blob_name(blob_url)
    if client is None or not blob_name:
        return None

    container = get_settings().azure_storage_container_name
    try:
        stream = client.get_blob_client(container, blob_name).download_blob()
    except ResourceNotFoundError:
        return None
    return stream.chunks(), stream.properties.content_settings.content_type


def delete_image(blob_url: str) -> bool:
    """Delete an image by its URL. Failures are logged, not raised."""
    try:
        client = get_blob_service_client()
        blob_name = _blob_name(blob_url)
        if client is None or not blob_name:
            return False

        settings = get_settings()
        container_client = client.get_container_client(settings.azure_storage_container_name)
        container_client.get_blob_client(blob_name).delete_blob()
        return True
    except Exception:
        logger.warning("Could not delete blob %s", blob_url, exc_info=True)
        return False
