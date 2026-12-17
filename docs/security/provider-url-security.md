# External acquisition policy

Processor adapters use [provider.py](../../processor/app/core/provider.py). Only HTTPS on port 443 is supported. Reject credentials, malformed authorities, fragments, control characters and backslashes. DNS must return exclusively public addresses. Connect to the checked socket address with the original TLS hostname and certificate verification. Each new connection resolves and validates again. The signed query remains in memory. Never log provider URLs or headers.

| Path | Destinations and limits |
| --- | --- |
| Water and Development | Earth Search API and the two exact sentinel-cogs S3 names in SENTINEL |
| Heat | Earth Search and Planetary Computer, Sentinel COGs, USGS Landsat S3 and landsateuwest Azure storage. Attach SAS only to the latter. |
| Atmosphere | data-portal.s5p-pal.com only, up to two checked product redirects and 150 MB per product |
| Roads and Sanitation | graph.mapillary.com with OAuth and no redirects. Separate unauthenticated image requests to subdomains of fbcdn.net, fbsbx.com and mapillary.com, up to three checked redirects. Existing image and catalogue caps apply. |
| Flood | Local EOS-04 inputs. The Bhoonidhi experiment is outside the serving process and unchanged. Keep experimental download scripts out of public request handling. |

JSON catalogue reads cap at 8 MiB or the lower adapter limit. COGs use validated HTTP 206 ranges with at most 256 range requests and 128 MiB per asset. GDAL receives a local virtual filename and a GTiff-only reader. No remote sidecars. Unsupported S3 schemes and unknown mirrors fail closed. Use the supported HTTPS path. Socket timeouts of 30–90 seconds apply per operation. No proxy environment inheritance. OIDC, processor callbacks and private inference have separate destinations and authentication.

Deployment must restrict outbound traffic to approved service destinations and DNS, deny metadata, private and special networks on both IP families including translated traffic, and enforce job deadlines, bandwidth and memory limits. Socket timeouts alone cannot bound DNS or slow transfers. Monitor blocked host changes using sanitized provider identifiers. Review new storage origins before adding them. Test real signed and redirected assets before enabling a new provider.
