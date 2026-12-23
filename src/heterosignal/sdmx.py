"""Small, dependency-light HTTP client for public SDMX and OData services.

Provider-specific query construction stays in configuration/adapters; this module
handles HTTP negotiation, response validation, and common tabular decoding.
"""

from __future__ import annotations

import io
import json
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from urllib.request import Request, urlopen

import pandas as pd


DEFAULT_USER_AGENT = (
    "Mozilla/5.0 (compatible; HeteroSignal/0.1; "
    "+https://github.com/limari0316/HeteroSignal)"
)


@dataclass(frozen=True)
class ApiResponse:
    """An HTTP response with its original URL and headers summarized."""

    url: str
    status_code: int
    content_type: str
    body: bytes


class SDMXClient:
    """HTTP transport for SDMX REST and compatible public statistical APIs."""

    def __init__(self, *, timeout: int = 45, user_agent: str = DEFAULT_USER_AGENT) -> None:
        if timeout <= 0:
            raise ValueError("timeout must be positive")
        self.timeout = timeout
        self.user_agent = user_agent

    def get(
        self,
        url: str,
        *,
        accept: str = "application/vnd.sdmx.data+csv;version=2.0.0",
        headers: dict[str, str] | None = None,
    ) -> ApiResponse:
        """GET an API URL without assuming a provider-specific path convention."""
        if not url.startswith(("https://", "http://")):
            raise ValueError("Only absolute HTTP(S) API URLs are supported")
        request_headers = {
            "User-Agent": self.user_agent,
            "Accept": accept,
        }
        if headers:
            request_headers.update(headers)
        request = Request(url, headers=request_headers, method="GET")
        with urlopen(request, timeout=self.timeout) as response:
            body = response.read()
            response_headers = response.headers
            content_type = response_headers.get("Content-Type", "")
            status_code = getattr(response, "status", 200)
            final_url = response.geturl()
        return ApiResponse(
            url=final_url,
            status_code=status_code,
            content_type=content_type,
            body=body,
        )

    def fetch_csv(
        self,
        url: str,
        *,
        accept: str = "text/csv, application/vnd.sdmx.data+csv;version=2.0.0",
        headers: dict[str, str] | None = None,
        **read_csv_kwargs: object,
    ) -> tuple[pd.DataFrame, ApiResponse]:
        """Fetch a machine-readable CSV response and decode it into a DataFrame."""
        response = self.get(url, accept=accept, headers=headers)
        if not response.body:
            raise ValueError(f"API returned an empty response: {response.url}")
        frame = pd.read_csv(io.BytesIO(response.body), **read_csv_kwargs)
        return frame, response

    def fetch_json(
        self,
        url: str,
        *,
        accept: str = "application/json",
        headers: dict[str, str] | None = None,
    ) -> tuple[object, ApiResponse]:
        """Fetch and decode a JSON response."""
        response = self.get(url, accept=accept, headers=headers)
        try:
            payload = json.loads(response.body.decode("utf-8-sig"))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise ValueError(f"API response is not valid JSON: {response.url}") from exc
        return payload, response

    def fetch_xml(
        self,
        url: str,
        *,
        accept: str = "application/vnd.sdmx.structure+xml;version=2.1, application/xml",
        headers: dict[str, str] | None = None,
    ) -> tuple[ET.Element, ApiResponse]:
        """Fetch and validate an SDMX-ML/XML structure or data response."""
        response = self.get(url, accept=accept, headers=headers)
        try:
            root = ET.fromstring(response.body)
        except ET.ParseError as exc:
            raise ValueError(f"API response is not valid XML: {response.url}") from exc
        return root, response
