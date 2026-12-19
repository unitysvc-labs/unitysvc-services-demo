#!/usr/bin/env python3
"""Pass (exit 0) only if the seller's own site answers."""

import urllib.request

# Raises, and so exits non-zero, on no answer or an HTTP error status.
urllib.request.urlopen("https://unitysvc.com/", timeout=15)
