"""Minimal authenticated Bhoonidhi client for bounded product-member reads."""

from __future__ import annotations

import io
import os
import struct
import time
import zipfile
import zlib
from pathlib import Path

import requests


API_ROOT = "https://bhoonidhi-api.nrsc.gov.in"
COLLECTION = "EOS-04_SAR-MRS_L2B"
_RANGE_CHUNK_BYTES = 1024 * 1024
_LOCAL_HEADER_ALLOWANCE = 8192


class BhoonidhiError(RuntimeError):
    """Raised for an unsuccessful or invalid provider response."""


class BhoonidhiRateLimit(BhoonidhiError):
    """Raised when the API requires a cooldown before another download."""


def load_credentials(env_path: Path = Path(".env")) -> tuple[str, str]:
    """Read only Bhoonidhi credential keys without logging or exporting them."""
    values = {}
    if env_path.is_file():
        for raw in env_path.read_text(encoding="utf-8-sig").splitlines():
            line = raw.strip()
            if not line or line.startswith("#"):
                continue
            if line.startswith("export "):
                line = line[7:].lstrip()
            if "=" not in line:
                continue
            key, value = line.split("=", 1)
            value = value.strip()
            if len(value) >= 2 and value[0] == value[-1] and value[0] in ("'", '"'):
                value = value[1:-1]
            values[key.strip()] = value
    username = values.get("BHOONIDHI_USERNAME") or os.environ.get("BHOONIDHI_USERNAME")
    password = values.get("BHOONIDHI_PASSWORD") or os.environ.get("BHOONIDHI_PASSWORD")
    if not username or not password:
        raise BhoonidhiError("BHOONIDHI_USERNAME and BHOONIDHI_PASSWORD are unavailable")
    return username, password


class _TailReader(io.RawIOBase):
    """Seekable view of a ZIP tail already fetched with one HTTP range."""

    def __init__(self, data: bytes, total_size: int):
        self.data = data
        self.total_size = total_size
        self.start = total_size - len(data)
        self.position = 0

    def readable(self):
        return True

    def seekable(self):
        return True

    def tell(self):
        return self.position

    def seek(self, offset, whence=io.SEEK_SET):
        if whence == io.SEEK_SET:
            position = offset
        elif whence == io.SEEK_CUR:
            position = self.position + offset
        elif whence == io.SEEK_END:
            position = self.total_size + offset
        else:
            raise ValueError("invalid seek origin")
        self.position = max(0, min(self.total_size, position))
        return self.position

    def read(self, size=-1):
        if size is None or size < 0:
            size = self.total_size - self.position
        end = self.position + size
        if self.position < self.start or end > self.total_size:
            raise BhoonidhiError("ZIP central directory is outside fetched tail")
        left = self.position - self.start
        self.position = end
        return self.data[left:left + size]


class BhoonidhiClient:
    """Authenticated client that retrieves individual ZIP members by byte range."""

    def __init__(self, session: requests.Session | None = None):
        self.session = session or requests.Session()
        self.session.verify = True
        self._token = None
        self._last_download_request = None
        self.range_bytes_downloaded = 0

    def _download_request(self, url, **kwargs):
        # The documented limit is five download requests per minute per IP.
        if self._last_download_request is not None:
            remaining = 12.5 - (time.monotonic() - self._last_download_request)
            if remaining > 0:
                time.sleep(remaining)
        self._last_download_request = time.monotonic()
        return self.session.get(url, **kwargs)

    def authenticate(self, env_path: Path = Path(".env")) -> int:
        username, password = load_credentials(env_path)
        response = self.session.post(
            API_ROOT + "/auth/token",
            json={"userId": username, "password": password, "grant_type": "password"},
            timeout=45,
        )
        try:
            payload = response.json()
        except ValueError:
            payload = {}
        self._token = payload.get("access_token") if isinstance(payload, dict) else None
        username = password = None
        if response.status_code != 200 or not self._token:
            raise BhoonidhiError("Bhoonidhi authentication failed (HTTP {})".format(response.status_code))
        return response.status_code

    @property
    def headers(self):
        if not self._token:
            raise BhoonidhiError("authenticate before requesting product data")
        return {"Authorization": "Bearer " + self._token}

    def _download_url(self, item_id: str) -> tuple[str, dict]:
        return API_ROOT + "/download", {"id": item_id, "collection": COLLECTION}

    def zip_inventory(self, item_id: str, archive_size: int | None = None, tail_bytes: int = 65536):
        url, params = self._download_url(item_id)
        if archive_size is None:
            probe = self._download_request(
                url, params=params, headers={**self.headers, "Range": "bytes=0-0"},
                stream=True, timeout=90,
            )
            if probe.status_code == 429:
                retry_after = probe.headers.get("Retry-After", "60")
                probe.close()
                raise BhoonidhiRateLimit("Bhoonidhi download limit; wait at least {} seconds".format(retry_after))
            if probe.status_code != 206:
                status = probe.status_code
                probe.close()
                raise BhoonidhiError("ZIP size probe returned HTTP {}".format(status))
            try:
                archive_size = int(probe.headers["Content-Range"].rsplit("/", 1)[1])
            except (KeyError, ValueError):
                probe.close()
                raise BhoonidhiError("provider omitted archive size in Content-Range")
            probe.raw.read(1)
            self.range_bytes_downloaded += 1
            probe.close()
        start = max(0, archive_size - tail_bytes)
        response = self._download_request(
            url, params=params, headers={**self.headers, "Range": "bytes={}-{}".format(start, archive_size - 1)},
            stream=True, timeout=90,
        )
        if response.status_code == 429:
            retry_after = response.headers.get("Retry-After", "60")
            response.close()
            raise BhoonidhiRateLimit("Bhoonidhi download limit; wait at least {} seconds".format(retry_after))
        if response.status_code != 206:
            status = response.status_code
            response.close()
            raise BhoonidhiError("ZIP directory range returned HTTP {}".format(status))
        content_range = response.headers.get("Content-Range", "")
        try:
            start_text, end_text = content_range.split(" ", 1)[1].split("/", 1)[0].split("-", 1)
            start, end = int(start_text), int(end_text)
            total_size = int(content_range.rsplit("/", 1)[1])
        except (ValueError, IndexError):
            response.close()
            raise BhoonidhiError("provider omitted a valid Content-Range")
        if start != max(0, archive_size - tail_bytes) or end != archive_size - 1 or total_size != archive_size:
            response.close()
            raise BhoonidhiError("ZIP directory response returned an unexpected byte range")
        data = response.raw.read(end - start + 1)
        response.close()
        if len(data) != end - start + 1:
            raise BhoonidhiError("incomplete ZIP directory range")
        self.range_bytes_downloaded += len(data)
        with zipfile.ZipFile(_TailReader(data, total_size)) as archive:
            return total_size, archive.infolist()

    def extract_member_to_path(self, item_id: str, info: zipfile.ZipInfo, destination: Path,
                               archive_size: int) -> dict:
        """Range-fetch and inflate one ZIP member; never fetch the whole product ZIP."""
        url, params = self._download_url(item_id)
        range_end = min(
            archive_size - 1,
            info.header_offset + 30 + len(info.filename.encode("utf-8"))
            + _LOCAL_HEADER_ALLOWANCE + info.compress_size - 1,
        )
        response = self._download_request(
            url, params=params,
            headers={**self.headers, "Range": "bytes={}-{}".format(info.header_offset, range_end)},
            stream=True, timeout=(30, 300),
        )
        if response.status_code == 429:
            retry_after = response.headers.get("Retry-After", "60")
            response.close()
            raise BhoonidhiRateLimit("Bhoonidhi download limit; wait at least {} seconds".format(retry_after))
        if response.status_code != 206:
            status = response.status_code
            response.close()
            raise BhoonidhiError("member range returned HTTP {}".format(status))
        content_range = response.headers.get("Content-Range", "")
        try:
            range_start, range_end = [int(v) for v in content_range.split(" ", 1)[1].split("/", 1)[0].split("-", 1)]
        except (ValueError, IndexError):
            response.close()
            raise BhoonidhiError("member response omitted a valid Content-Range")
        if range_start != info.header_offset or range_end > archive_size - 1:
            response.close()
            raise BhoonidhiError("member response returned an unexpected byte range")
        if info.compress_type not in (zipfile.ZIP_DEFLATED, zipfile.ZIP_STORED):
            response.close()
            raise BhoonidhiError("unsupported ZIP compression method {}".format(info.compress_type))

        destination = Path(destination)
        destination.parent.mkdir(parents=True, exist_ok=True)
        header = bytearray()
        data_offset = None
        remaining = info.compress_size
        output_size = 0
        inflater = zlib.decompressobj(-15) if info.compress_type == zipfile.ZIP_DEFLATED else None
        with destination.open("wb") as output:
            try:
                for chunk in response.iter_content(chunk_size=_RANGE_CHUNK_BYTES):
                    if not chunk:
                        continue
                    if data_offset is None:
                        header.extend(chunk)
                        if len(header) < 30:
                            continue
                        fields = struct.unpack("<IHHHHHIIIHH", header[:30])
                        if fields[0] != 0x04034B50:
                            raise BhoonidhiError("invalid local ZIP member header")
                        name_len, extra_len = fields[-2:]
                        data_offset = 30 + name_len + extra_len
                        full_header_size = data_offset
                        if len(header) < full_header_size:
                            continue
                        local_name = bytes(header[30:30 + name_len]).decode("utf-8", "replace")
                        if local_name != info.filename:
                            raise BhoonidhiError("ZIP member name mismatch")
                        first_data = bytes(header[full_header_size:])
                        header.clear()
                        chunks = [first_data] if first_data else []
                        chunks.extend([])
                    else:
                        chunks = [chunk]

                    for data in chunks:
                        if remaining <= 0:
                            break
                        data = data[:remaining]
                        remaining -= len(data)
                        decoded = inflater.decompress(data) if inflater else data
                        if decoded:
                            output.write(decoded)
                            output_size += len(decoded)
                if data_offset is None:
                    raise BhoonidhiError("range did not contain a complete ZIP local header")
                if remaining != 0:
                    raise BhoonidhiError("member range ended before compressed member completed")
                if inflater:
                    tail = inflater.flush()
                    if tail:
                        output.write(tail)
                        output_size += len(tail)
                    if not inflater.eof:
                        raise BhoonidhiError("truncated DEFLATE member")
            except Exception:
                response.close()
                destination.unlink(missing_ok=True)
                raise
        response.close()
        range_transfer_bytes = range_end - range_start + 1
        self.range_bytes_downloaded += range_transfer_bytes
        if output_size != info.file_size:
            destination.unlink(missing_ok=True)
            raise BhoonidhiError("member size mismatch: expected {}, received {}".format(info.file_size, output_size))
        return {"compressed_bytes": info.compress_size, "uncompressed_bytes": output_size,
                "range_http_status": response.status_code, "range_transfer_bytes": range_transfer_bytes,
                "member": info.filename}

    def member_bytes(self, item_id: str, info: zipfile.ZipInfo, archive_size: int,
                     max_bytes: int = 1024 * 1024) -> bytes:
        if info.file_size > max_bytes:
            raise BhoonidhiError("metadata member exceeds in-memory size bound")
        import tempfile
        with tempfile.TemporaryDirectory(prefix="bhoonidhi-meta-") as temp_dir:
            path = Path(temp_dir) / "member.bin"
            self.extract_member_to_path(item_id, info, path, archive_size)
            return path.read_bytes()

    def close(self):
        self._token = None
        self.session.close()
