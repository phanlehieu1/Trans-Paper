import os
import requests
import tarfile
from pathlib import Path

class ArxivDownloadError(Exception):
    """Exception raised for network or download errors."""
    pass

class ArxivNotFoundError(ArxivDownloadError):
    """Exception raised when an Arxiv ID is not found (404)."""
    pass

class ArxivExtractionError(Exception):
    """Exception raised for errors during tarfile extraction."""
    pass

def download_and_extract(arxiv_id: str, base_output_dir: str = 'data') -> str:
    """
    Downloads the LaTeX source tarball for a given Arxiv ID and extracts it.

    Args:
        arxiv_id (str): The Arxiv identifier (e.g., '2305.16291').
        base_output_dir (str, optional): The base directory for outputs. Defaults to 'data'.

    Returns:
        str: The absolute path to the extracted folder.

    Raises:
        ArxivNotFoundError: If the Arxiv ID returns a 404 error.
        ArxivDownloadError: If there's a network error during download.
        ArxivExtractionError: If the downloaded file is not a valid tarball or fails to extract.
    """
    url = f"https://arxiv.org/e-print/{arxiv_id}"

    base_dir = Path(base_output_dir)
    extract_dir = base_dir / arxiv_id
    tar_path = base_dir / f"{arxiv_id}.tar.gz"

    # Ensure directories exist
    base_dir.mkdir(parents=True, exist_ok=True)
    extract_dir.mkdir(parents=True, exist_ok=True)

    # 1. Download the source tarball
    try:
        response = requests.get(url, stream=True)
        if response.status_code == 404:
            raise ArxivNotFoundError(f"Arxiv source for ID '{arxiv_id}' not found (404).")
        response.raise_for_status()

        with open(tar_path, 'wb') as f:
            for chunk in response.iter_content(chunk_size=8192):
                if chunk:
                    f.write(chunk)

    except requests.exceptions.RequestException as e:
        if isinstance(e, ArxivNotFoundError):
            raise
        raise ArxivDownloadError(f"Network error while downloading '{arxiv_id}': {e}") from e

    # 2. Extract the downloaded tarball
    try:
        with tarfile.open(tar_path, 'r:*') as tar:
            tar.extractall(path=extract_dir)
    except tarfile.TarError as e:
        raise ArxivExtractionError(f"Failed to extract '{arxiv_id}'. The downloaded file may not be a valid tarball: {e}") from e
    finally:
        # Clean up the downloaded tar file to save space
        if tar_path.exists():
            tar_path.unlink()

    # 3. Return the absolute path to the extracted folder
    return str(extract_dir.resolve())
