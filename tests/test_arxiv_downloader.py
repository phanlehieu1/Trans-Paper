import os
import tarfile
from io import BytesIO
import pytest
from unittest.mock import patch, MagicMock
from src.arxiv_downloader import download_and_extract


def create_dummy_tar_gz():
    """Helper function to create a dummy tar.gz file in memory."""
    out = BytesIO()
    with tarfile.open(fileobj=out, mode="w:gz") as tar:
        dummy_file = BytesIO(b"dummy latex content")
        info = tarfile.TarInfo(name="main.tex")
        info.size = len(dummy_file.getvalue())
        tar.addfile(info, dummy_file)
    out.seek(0)
    return out.read()


@patch("src.arxiv_downloader.requests.get")
def test_download_and_extract_success(mock_get, tmp_path):
    """Test successful download and extraction of a valid tar.gz archive."""
    # Mock the response from requests.get
    mock_response = MagicMock()
    mock_response.status_code = 200
    mock_response.content = create_dummy_tar_gz()
    mock_response.iter_content.return_value = [mock_response.content]
    mock_get.return_value = mock_response

    arxiv_id = "2301.00001"
    base_dir = str(tmp_path)

    # Run the function
    result_path = download_and_extract(arxiv_id, base_dir)

    # Verify that requests.get was called with the correct URL
    # Assuming standard arxiv e-print URL format, adjust if implementation differs
    mock_get.assert_called_once()
    assert arxiv_id in mock_get.call_args[0][0]

    # Check that the file was extracted to the expected directory
    expected_extract_dir = os.path.join(base_dir, arxiv_id)
    assert result_path == expected_extract_dir
    assert os.path.exists(os.path.join(expected_extract_dir, "main.tex"))


@patch("src.arxiv_downloader.requests.get")
def test_download_and_extract_404_not_found(mock_get, tmp_path):
    """Test behavior when the Arxiv API returns a 404 Not Found error."""
    # Mock a 404 response
    mock_response = MagicMock()
    mock_response.status_code = 404
    # Mock raise_for_status to raise an exception like requests does
    mock_response.raise_for_status.side_effect = Exception("404 Client Error: Not Found for url")
    mock_get.return_value = mock_response

    arxiv_id = "invalid_id_999"
    base_dir = str(tmp_path)

    # We expect the downloader to either raise an exception or handle it
    # Since we don't know the exact implementation, we'll assume it raises an Exception
    with pytest.raises(Exception):
        download_and_extract(arxiv_id, base_dir)


@patch("src.arxiv_downloader.requests.get")
def test_download_and_extract_invalid_archive(mock_get, tmp_path):
    """Test behavior when the downloaded content is not a valid archive."""
    # Mock a successful response but with invalid archive data (e.g., HTML text)
    mock_response = MagicMock()
    mock_response.status_code = 200
    mock_response.content = b"<!DOCTYPE html><html><body>Not an archive</body></html>"
    mock_get.return_value = mock_response

    arxiv_id = "2301.00002"
    base_dir = str(tmp_path)

    # Function should raise an exception (like tarfile.ReadError) when extraction fails
    with pytest.raises(Exception):
        download_and_extract(arxiv_id, base_dir)
