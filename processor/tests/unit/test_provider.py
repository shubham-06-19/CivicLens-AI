import io
import socket
from contextlib import contextmanager
from unittest.mock import MagicMock, patch
from urllib.request import Request

import numpy as np
import pytest
from rasterio.io import MemoryFile
from rasterio.transform import from_origin

from app.core import provider as p


@pytest.mark.parametrize("url", [
    "http://graph.mapillary.com", "file:///tmp/a", "https://user@graph.mapillary.com",
    "https://graph.mapillary.com:444/", "https://graph.mapillary.com.evil.example",
    "https://[::1]", "https://127.0.0.1", "https://169.254.169.254",
    "https://graph.mapillary.com\\@other", "https://graph.mapillary.com/\n",
])
def test_invalid_url(url):
    with pytest.raises(ValueError):
        p.destination(url, p.GRAPH)


@pytest.mark.parametrize("address", ["127.0.0.1","10.1.1.1","169.254.169.254","::1","fe80::1",
                                     "fd00::1","::ffff:127.0.0.1","192.0.2.1","224.0.0.1","168.63.129.16"])
def test_mixed_dns_rejected(address):
    answers = [(2,1,6,"",(ip,443)) for ip in ("8.8.8.8",address)]
    with patch.object(socket,"getaddrinfo",return_value=answers), patch.object(socket,"socket") as sock:
        with pytest.raises(ValueError):
            p.connect(p.GRAPH[0],1)
        sock.assert_not_called()


def test_connect_uses_checked_address_and_original_sni():
    with patch.object(socket,"getaddrinfo",return_value=[(2,1,6,"",("8.8.8.8",443))]) as dns, \
         patch.object(socket,"socket") as sock, patch.object(p.ssl,"create_default_context") as tls:
        p.connect(p.GRAPH[0],4)
        dns.assert_called_once()
        sock.return_value.connect.assert_called_once_with(("8.8.8.8",443))
        tls.return_value.wrap_socket.assert_called_once_with(sock.return_value,server_hostname=p.GRAPH[0])


def test_redirect_rechecked_before_connection():
    with patch.object(p,"HTTPSConnection") as conn, patch.object(p,"connect") as dial:
        response = conn.return_value.getresponse.return_value.__enter__.return_value
        response.status = 302
        response.getheader.return_value = "https://169.254.169.254/"
        with pytest.raises(ValueError):
            with p.fetch(Request("https://images.fbcdn.net/a"),p.CDN,redirects=2):
                pytest.fail()
        dial.assert_called_once()


def test_limits_and_approved_signatures():
    for hosts in (p.EARTH,p.PC,p.PAL,p.GRAPH,p.SENTINEL,p.LANDSAT):
        assert p.destination("https://"+hosts[0]+"/a?sig=a%2Bb",hosts).query=="sig=a%2Bb"
    with pytest.raises(ValueError):
        p.catalogue(io.BytesIO(b"a"*(8*1024**2+1)))


def test_raster_ranges():
    pixels = np.arange(256,dtype="uint16").reshape(16,16)
    with MemoryFile() as mem:
        with mem.open(driver="GTiff",width=16,height=16,count=1,dtype="uint16",
                      transform=from_origin(1,2,1,1)) as ds:
            ds.write(pixels,1)
        data = mem.read()

    @contextmanager
    def response(request,hosts,redirects):
        assert request.get_header("Range")=="bytes=0-65535"
        res = MagicMock(status=206)
        res.getheader.return_value = f"bytes 0-{len(data)-1}/{len(data)}"
        res.read.return_value = data
        yield res

    with patch.object(p,"fetch",response), p.remote_raster("https://"+p.SENTINEL[0]+"/a") as ds:
        np.testing.assert_array_equal(ds.read(1),pixels)
