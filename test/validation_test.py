"""Tests for input validation in methods which take raw URL components."""

import pytest

from urlobject import URLObject
from urlobject.netloc import Netloc


URL = URLObject('http://user@example.com:8080/a/b?c=d#e')


@pytest.mark.parametrize('method', [
    'with_scheme', 'with_netloc', 'with_hostname', 'with_path', 'with_query',
])
@pytest.mark.parametrize('char', ['\r', '\n', '\t', '\x00', '\x1b', '\x7f'])
def test_raw_setters_reject_control_characters(method, char):
    with pytest.raises(ValueError):
        getattr(URL, method)('x' + char + 'y')


def test_header_injection_via_path_is_rejected():
    with pytest.raises(ValueError):
        URL.with_path('/x\r\nSet-Cookie: y=z')


@pytest.mark.parametrize('char', ['\r', '\n', '\x00'])
def test_encoding_setters_encode_control_characters(char):
    assert '%' in URL.add_path_segment('x' + char)
    assert '%' in URL.add_query_param('x', char)
    assert '%' in URL.with_fragment(char)
    assert '%' in URL.with_username('x' + char)
    assert '%' in URL.with_password('x' + char)


@pytest.mark.parametrize('hostname', [
    'evil.com#', 'evil.com/@good.com', 'evil.com?', 'evil.com@good.com',
    'evil.com\\good.com', 'evil .com', 'evil.com:80', '[evil.com]', 'a]b',
    '::1::2',
])
def test_with_hostname_rejects_structure_changing_values(hostname):
    with pytest.raises(ValueError):
        URL.with_hostname(hostname)


@pytest.mark.parametrize('hostname, expected', [
    ('example.org', 'http://user@example.org:8080/a/b?c=d#e'),
    ('::1', 'http://user@[::1]:8080/a/b?c=d#e'),
    ('[::1]', 'http://user@[::1]:8080/a/b?c=d#e'),
    ('fe80::1%25eth0', 'http://user@[fe80::1%25eth0]:8080/a/b?c=d#e'),
    ('127.0.0.1', 'http://user@127.0.0.1:8080/a/b?c=d#e'),
    ('my_host', 'http://user@my_host:8080/a/b?c=d#e'),
])
def test_with_hostname_accepts_valid_hostnames(hostname, expected):
    assert URL.with_hostname(hostname) == expected


@pytest.mark.parametrize('netloc', ['evil.com/x', 'evil.com?x', 'evil.com#x',
                                    'evil.com\\x'])
def test_with_netloc_rejects_component_delimiters(netloc):
    with pytest.raises(ValueError):
        URL.with_netloc(netloc)


@pytest.mark.parametrize('scheme', ['1http', 'ht tp', 'http:', 'ht/tp', '+a'])
def test_with_scheme_rejects_invalid_schemes(scheme):
    with pytest.raises(ValueError):
        URL.with_scheme(scheme)


@pytest.mark.parametrize('scheme', ['https', 'svn+ssh', 'web.cal', 'A-1', ''])
def test_with_scheme_accepts_valid_schemes(scheme):
    assert URL.with_scheme(scheme).scheme == scheme.lower()


@pytest.mark.parametrize('port', [-1, 65536, 99999])
def test_with_port_rejects_out_of_range(port):
    with pytest.raises(ValueError):
        URL.with_port(port)


@pytest.mark.parametrize('port', ['80', 80.0, True])
def test_with_port_rejects_non_integers(port):
    with pytest.raises(TypeError):
        URL.with_port(port)


@pytest.mark.parametrize('port', [0, 1, 443, 65535])
def test_with_port_accepts_valid_ports(port):
    assert URL.with_port(port).port == port


def test_netloc_methods_validate_too():
    with pytest.raises(ValueError):
        Netloc('example.com').with_hostname('evil.com/')
    with pytest.raises(ValueError):
        Netloc('example.com').with_port(70000)


@pytest.mark.parametrize('iri', [
    'http://' + '\xe9' * 64 + '.com/',
    'http://a..b\xe9/',
    'http://\ufc5e/',  # IDNA 2003 maps this to a space, found by fuzzing.
])
def test_from_iri_raises_value_error_for_bad_hostnames(iri):
    with pytest.raises(ValueError, match='Invalid hostname in IRI'):
        URLObject.from_iri(iri)


def test_relative_works_with_urls_that_setters_would_reject():
    # relative() reuses components parsed from existing URLs, so it must not
    # apply the setters' validation to them.
    base = URLObject('http://a\\b/c/d')
    assert base.relative('e') == 'http://a\\b/c/e'
