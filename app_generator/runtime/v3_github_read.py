"""Bounded GitHub GET transport for endpoints scoped by the caller."""
from __future__ import annotations

import re
import subprocess


def read_github_response(endpoint: str, *, timeout: int, failure_prefix: str) -> str:
    """Require a fresh HTTP response and retry one recognized transient read."""
    argv = ["gh", "api", "--method", "GET", "--hostname", "github.com", "--include", endpoint]
    for attempt in (1, 2):
        try:
            result = subprocess.run(argv, capture_output=True, text=True, check=False,
                                    timeout=timeout, encoding="utf8", errors="replace")
        except OSError:
            raise ValueError(f"{failure_prefix}_CLI_UNAVAILABLE") from None
        except subprocess.TimeoutExpired:
            failure = f"{failure_prefix}_TRANSIENT_TIMEOUTEXPIRED"
        else:
            headers, separator, body = result.stdout.replace("\r\n", "\n").partition("\n\n")
            line, _, fields = headers.partition("\n")
            status = re.fullmatch(r"HTTP/[0-9.]+ ([1-5][0-9]{2})(?: [^\n]*)?", line)
            if separator and status:
                code = int(status[1])
                if code == 200 and result.returncode == 0 and body.strip():
                    return body.strip()
                if code == 429 or (code == 403 and re.search(
                        r"(?im)^(?:retry-after:[ \t]*[0-9]+|x-ratelimit-remaining:[ \t]*0)[ \t]*$",
                        fields)):
                    raise ValueError(f"{failure_prefix}_RATE_LIMITED")
                if code not in {408, 500, 502, 503, 504} or result.returncode == 0:
                    raise ValueError(f"{failure_prefix}_HTTP_{code}_UNVERIFIED")
                failure = f"{failure_prefix}_TRANSIENT_HTTP_{code}"
            elif result.returncode and re.search(
                    r'(?im)^\s*(?:error: )?get "https://api\.github\.com/[^"\n]+": [^\n]*'
                    r'(?:i/o timeout|tls handshake timeout|connection reset|connection refused|'
                    r'forcibly closed|temporary failure in name resolution)', result.stderr):
                failure = f"{failure_prefix}_TRANSIENT_TRANSPORT"
            else:
                raise ValueError(f"{failure_prefix}_RESPONSE_UNVERIFIED")
        if attempt == 2:
            raise ValueError(failure)
