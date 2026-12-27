
import requests
import socket
import ipaddress

from urllib.parse import urlsplit
from ddgs import DDGS


# ==========================================
# BROWSER SECURITY CONFIGURATION
# ==========================================

MAX_RESPONSE_SIZE = 1_000_000  # 1 MB

ALLOWED_SCHEMES = {"http", "https"}
ALLOWED_PORTS = {80, 443}


# ==========================================
# URL VALIDATION
# ==========================================

def validate_url(url):

    try:
        if not isinstance(url, str) or not url.strip():
            return False, "Invalid URL."

        parsed = urlsplit(url.strip())

        # Allow only HTTP and HTTPS
        if parsed.scheme.lower() not in ALLOWED_SCHEMES:
            return False, "Only HTTP and HTTPS URLs are allowed."

        hostname = parsed.hostname

        if not hostname:
            return False, "URL hostname is missing."

        # Reject username/password in URLs
        if parsed.username or parsed.password:
            return False, "URLs containing credentials are not allowed."

        # Restrict ports
        port = parsed.port

        if port is not None and port not in ALLOWED_PORTS:
            return False, "This port is not allowed."

        hostname = hostname.rstrip(".").encode("idna").decode("ascii")

        # Block localhost names
        if hostname.lower() == "localhost" or hostname.lower().endswith(".localhost"):
            return False, "Access to localhost is blocked."

        # Check whether hostname is an IP address
        try:
            ip = ipaddress.ip_address(hostname)

            if not ip.is_global:
                return False, "Access to private or reserved IP addresses is blocked."

            return True, "URL is valid."

        except ValueError:
            pass

        # Resolve hostname and inspect every returned IP address
        addresses = socket.getaddrinfo(
            hostname,
            port or (443 if parsed.scheme.lower() == "https" else 80),
            type=socket.SOCK_STREAM
        )

        if not addresses:
            return False, "Hostname could not be resolved."

        for address in addresses:

            ip_address = ipaddress.ip_address(address[4][0])

            if not ip_address.is_global:
                return False, "Hostname resolves to a private or reserved IP address."

        return True, "URL is valid."

    except (ValueError, UnicodeError, OSError, socket.gaierror) as error:
        return False, f"URL validation failed: {error}"


# ==========================================
# FETCH WEBPAGE
# ==========================================

def fetch_page(url):

    is_valid, message = validate_url(url)

    if not is_valid:
        return {"error": message}

    try:
        # Do not follow redirects automatically.
        # A redirect could point to an internal network address.
        with requests.Session() as session:

            # Avoid automatically using environment proxy settings.
            session.trust_env = False

            with session.get(
                url,
                timeout=(5, 10),
                stream=True,
                allow_redirects=False,
                headers={
                    "User-Agent": "MultiAgentMCP/1.0"
                }
            ) as response:

                if 300 <= response.status_code < 400:
                    return {
                        "error": "Redirect blocked. Validate the destination URL separately."
                    }

                content_length = response.headers.get("Content-Length")

                if content_length:
                    try:
                        if int(content_length) > MAX_RESPONSE_SIZE:
                            return {"error": "Webpage exceeds the 1 MB size limit."}
                    except ValueError:
                        pass

                content = bytearray()

                for chunk in response.iter_content(chunk_size=8192):

                    if not chunk:
                        continue

                    content.extend(chunk)

                    if len(content) > MAX_RESPONSE_SIZE:
                        return {
                            "error": "Webpage exceeds the 1 MB size limit."
                        }

                encoding = response.encoding or "utf-8"

                return {
                    "status": response.status_code,
                    "content": bytes(content).decode(
                        encoding,
                        errors="replace"
                    )[:1000]
                }

    except requests.exceptions.Timeout:
        return {"error": "The webpage request timed out."}

    except requests.exceptions.RequestException as error:
        return {"error": f"Request failed: {error}"}

    except Exception as error:
        return {"error": str(error)}


# ==========================================
# WEB SEARCH
# ==========================================

def search_web(query):

    try:
        if not isinstance(query, str) or not query.strip():
            return {"error": "Search query cannot be empty."}

        with DDGS() as ddgs:

            results = list(
                ddgs.text(
                    query.strip(),
                    max_results=5
                )
            )

        return {"results": results}

    except Exception as error:
        return {"error": str(error)}
