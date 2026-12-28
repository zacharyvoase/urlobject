"""Input validation shared by the ``with_*`` methods."""

import ipaddress
import operator
import re


_CONTROL_CHARS = re.compile(r'[\x00-\x1f\x7f]')
_SCHEME = re.compile(r'\A(?:[A-Za-z][A-Za-z0-9+.-]*)?\Z')
# Characters which would end the host and start another URL component.
_HOST_DELIMITERS = re.compile(r'[/?#@\[\]\s\\]')


def check_no_control_chars(value, component):
    """
    Raise ``ValueError`` if ``value`` contains ASCII control characters.

    Control characters (including CR and LF) are never valid in a URL, and
    letting them through would allow header injection wherever the URL is
    later used, e.g. in a ``Location`` header.
    """
    if value and _CONTROL_CHARS.search(value):
        raise ValueError('%s contains control characters: %r'
                         % (component, value))
    return value


def check_scheme(scheme):
    """Raise ``ValueError`` unless ``scheme`` is a valid RFC 3986 scheme."""
    if not _SCHEME.match(scheme or ''):
        raise ValueError('Invalid URL scheme: %r' % (scheme,))
    return scheme


def check_netloc(netloc):
    """Raise ``ValueError`` if ``netloc`` would spill into other components."""
    check_no_control_chars(netloc, 'Netloc')
    if netloc and re.search(r'[/?#\\]', netloc):
        raise ValueError('Netloc contains a path, query or fragment '
                         'delimiter: %r' % (netloc,))
    return netloc


def check_hostname(hostname):
    """
    Raise ``ValueError`` if ``hostname`` would change the URL's structure.

    IPv6 addresses may be given with or without brackets. Returns the
    hostname without brackets.
    """
    check_no_control_chars(hostname, 'Hostname')
    if hostname.startswith('[') and hostname.endswith(']'):
        hostname = hostname[1:-1]
        if ':' not in hostname:
            raise ValueError('Invalid IPv6 hostname: %r' % ('[%s]' % hostname,))
    if ':' in hostname:
        address = hostname.split('%', 1)[0]  # Strip any zone ID.
        try:
            ipaddress.IPv6Address(address)
        except ValueError:
            raise ValueError('Invalid hostname (a hostname may only contain '
                             '":" if it is an IPv6 address): %r'
                             % (hostname,)) from None
    elif _HOST_DELIMITERS.search(hostname):
        raise ValueError('Invalid hostname: %r' % (hostname,))
    return hostname


def check_port(port):
    """Raise unless ``port`` is ``None`` or an integer from 0 to 65535."""
    if port is None:
        return None
    if isinstance(port, bool):
        raise TypeError('Port must be an integer, not bool')
    port = operator.index(port)
    if not 0 <= port <= 65535:
        raise ValueError('Port out of range 0-65535: %d' % port)
    return port
