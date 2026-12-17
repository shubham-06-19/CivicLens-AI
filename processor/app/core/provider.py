"""External acquisition only. Internal OIDC and callbacks have separate trust boundaries."""
import ipaddress
import json
import re
import socket
import ssl
from contextlib import contextmanager
from http.client import HTTPSConnection
from urllib.error import HTTPError, URLError
from urllib.parse import urljoin, urlsplit
from urllib.request import Request

EARTH = ("earth-search.aws.element84.com",)
PC = ("planetarycomputer.microsoft.com",)
PAL = ("data-portal.s5p-pal.com",)
GRAPH = ("graph.mapillary.com",)
CDN = (".fbcdn.net", ".fbsbx.com", ".mapillary.com")
SENTINEL = ("sentinel-cogs.s3.us-west-2.amazonaws.com", "sentinel-cogs.s3.amazonaws.com")
LANDSAT = ("landsateuwest.blob.core.windows.net", "usgs-landsat.s3.us-west-2.amazonaws.com")


def destination(url, hosts):
    if not isinstance(url, str) or len(url) > 16384 or re.search(r'[\\\s\x00-\x1f\x7f#]', url):
        raise ValueError("Invalid provider URL")
    parsed = urlsplit(url)
    host = parsed.hostname
    if (parsed.scheme != "https" or not host or not re.fullmatch(r"[a-z0-9.-]+", host)
            or parsed.netloc.lower() not in (host, host + ":443")
            or not any(host == rule or (rule.startswith(".") and host.endswith(rule)) for rule in hosts)):
        raise ValueError("Unapproved provider destination")
    return parsed


def connect(host, timeout):
    addresses = socket.getaddrinfo(host, 443, type=socket.SOCK_STREAM)
    for _, _, _, _, address in addresses:
        ip = ipaddress.ip_address(address[0])
        if (str(ip) == "168.63.129.16" or not ip.is_global or ip.is_multicast or ip.is_reserved or ip.is_loopback
                or ip.is_link_local or ip.is_private or getattr(ip, "ipv4_mapped", None)
                or getattr(ip, "sixtofour", None) or getattr(ip, "teredo", None)):
            raise ValueError("Non-public provider destination")
    # Connect directly to a checked sockaddr, retaining the hostname for TLS and SNI.
    for family, kind, proto, _, address in addresses:
        sock = socket.socket(family, kind, proto)
        try:
            sock.settimeout(timeout)
            sock.connect(address)
            return ssl.create_default_context().wrap_socket(sock, server_hostname=host)
        except OSError:
            sock.close()
    raise URLError("Provider connection failed")


@contextmanager
def fetch(request, hosts, timeout=30, redirects=0):
    url = request.full_url
    for attempt in range(redirects + 1):
        target = destination(url, hosts)
        conn = HTTPSConnection(target.hostname, timeout=timeout)
        try:
            conn.sock = connect(target.hostname, timeout)
            path = target.path or "/"
            conn.request(request.get_method(), path + ("?" + target.query if target.query else ""),
                         request.data, dict(request.header_items()))
            with conn.getresponse() as response:
                if response.status in (301, 302, 303, 307, 308):
                    if attempt == redirects or request.has_header("Authorization") or request.data:
                        raise ValueError("Provider redirect denied")
                    url = urljoin(url, response.getheader("Location") or "")
                    continue
                if response.status not in (200, 206):
                    raise HTTPError("https://" + target.hostname, response.status, "Provider error", response.headers, None)
                yield response
                return
        finally:
            conn.close()


def catalogue(response):
    limit = 8 * 1024 * 1024
    data = response.read(limit + 1)
    if len(data) > limit:
        raise ValueError("Catalogue exceeds size limit")
    return json.loads(data)


class RasterRanges:
    """Seekable, byte-budgeted COG reader. GDAL never receives a URL."""
    def __init__(self, url, hosts):
        destination(url, hosts)
        self.url, self.hosts = url, hosts
        self.pos = self.size = self.used = self.start = 0
        self.block = b""
        self.requests = 0
        self.load(65536)

    def load(self, count):
        if self.requests >= 256 or self.used + count > 128 * 1024**2:
            raise ValueError("Raster transfer limit exceeded")
        self.requests += 1
        request = Request(self.url, headers={"Range": f"bytes={self.pos}-{self.pos+count-1}"})
        with fetch(request, self.hosts, redirects=2) as response:
            match = re.fullmatch(r"bytes (\d+)-(\d+)/(\d+)", response.getheader("Content-Range", ""))
            if response.status != 206 or not match:
                raise ValueError("Raster requires byte ranges")
            start, end, total = map(int, match.groups())
            if start != self.pos or end != min(start+count,total)-1 or (self.size and total != self.size):
                raise ValueError("Invalid raster range")
            self.start, self.size = start, total
            self.block = response.read(count + 1)
            if len(self.block) != end-start+1:
                raise ValueError("Incomplete raster range")
            self.used += len(self.block)

    def tell(self):
        return self.pos

    def seek(self, offset, whence=0):
        self.pos = (0, self.pos, self.size)[whence] + offset
        if self.pos < 0:
            raise ValueError("Invalid raster offset")
        return self.pos

    def read(self, size=-1):
        if self.pos >= self.size:
            return b""
        count = min(size if size >= 0 else self.size, self.size-self.pos)
        if self.pos < self.start or self.pos+count > self.start+len(self.block):
            self.load(max(count, 65536))
        index = self.pos-self.start
        self.pos += count
        return self.block[index:index+count]


@contextmanager
def remote_raster(url, hosts=SENTINEL):
    import rasterio
    from uuid import uuid4
    name = uuid4().hex + ".tif"
    reader = RasterRanges(url, hosts)

    @contextmanager
    def opener(path, mode="rb"):
        if str(path).lstrip("/") != name:
            raise FileNotFoundError("Sidecar unavailable")
        reader.seek(0)
        yield reader

    with rasterio.Env(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR"), rasterio.open(
            name, opener=opener, driver="GTiff") as dataset:
        yield dataset
