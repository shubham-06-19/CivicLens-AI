"""Mocked ZIP member access tests for bounded Bhoonidhi acquisition."""

import io
import zipfile

import pytest

from bhoonidhi_client import BhoonidhiClient, BhoonidhiRateLimit


class _Response:
    def __init__(self, status, content=b"", headers=None):
        self.status_code = status
        self.headers = headers or {}
        self.content = content
        self.closed = False

    def iter_content(self, chunk_size):
        for offset in range(0, len(self.content), max(1, chunk_size)):
            yield self.content[offset:offset + chunk_size]

    def close(self):
        self.closed = True


def _zip_member():
    buffer = io.BytesIO()
    payload = b"small deterministic raster member payload"
    with zipfile.ZipFile(buffer, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("scene/HH/member.bin", payload)
    zipped = buffer.getvalue()
    with zipfile.ZipFile(io.BytesIO(zipped)) as archive:
        info = archive.infolist()[0]
    return zipped, info, payload


def test_zip_member_extraction_uses_bounded_range_and_writes_member(tmp_path, monkeypatch):
    archive, info, payload = _zip_member()
    response = _Response(206, archive, {"Content-Range": "bytes 0-{}/{}".format(len(archive) - 1, len(archive))})
    client = BhoonidhiClient()
    client._token = "test-token"
    requests = []

    def mocked_request(url, **kwargs):
        requests.append((url, kwargs))
        return response

    monkeypatch.setattr(client, "_download_request", mocked_request)
    output = tmp_path / "member.bin"
    result = client.extract_member_to_path("scene-id", info, output, len(archive))
    assert output.read_bytes() == payload
    assert len(requests) == 1
    assert requests[0][1]["headers"]["Range"].startswith("bytes=0-")
    assert result["range_http_status"] == 206
    assert result["uncompressed_bytes"] == len(payload)
    client.close()


def test_http_429_is_a_single_bounded_attempt_and_honors_retry_after(tmp_path, monkeypatch):
    _, info, _ = _zip_member()
    response = _Response(429, headers={"Retry-After": "47"})
    client = BhoonidhiClient()
    client._token = "test-token"
    calls = []
    monkeypatch.setattr(client, "_download_request", lambda *args, **kwargs: calls.append(1) or response)
    with pytest.raises(BhoonidhiRateLimit, match="47 seconds"):
        client.extract_member_to_path("scene-id", info, tmp_path / "member.bin", 100000)
    assert calls == [1]
    assert response.closed
    assert not (tmp_path / "member.bin").exists()
    client.close()
