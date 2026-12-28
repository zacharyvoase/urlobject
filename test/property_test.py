"""
Property-based tests: invariants which must hold for any input.

These need Hypothesis (``pip install hypothesis``), and are skipped without it.
They run deterministically, so they can never fail at random in CI.
"""

import ipaddress
import os
from urllib.parse import unquote, urljoin, urlsplit

import pytest

hypothesis = pytest.importorskip('hypothesis')
from hypothesis import given, settings, strategies as st  # noqa: E402

from urlobject import URLObject  # noqa: E402
from urlobject.path import URLPath  # noqa: E402
from urlobject.query_string import QueryString  # noqa: E402


settings.register_profile('urlobject', derandomize=True, deadline=None,
                          max_examples=300, database=None)
# A much longer, randomized search: HYPOTHESIS_PROFILE=fuzz pytest test
settings.register_profile('fuzz', deadline=None, max_examples=20000,
                          database=None)
settings.load_profile(os.environ.get('HYPOTHESIS_PROFILE', 'urlobject'))


# Text without surrogates (which can't be UTF-8 encoded) or control characters
# (which raw setters reject).
text = st.text(st.characters(blacklist_categories=('Cs', 'Cc')))
# Text which is safe in any component: no '%', so decoding is unambiguous.
plain_text = st.text(st.characters(blacklist_categories=('Cs', 'Cc'),
                                   blacklist_characters='%'))

label = st.from_regex(r'\A[a-z0-9]([a-z0-9-]{0,20}[a-z0-9])?\Z')
dns_name = st.lists(label, min_size=1, max_size=4).map('.'.join)
ipv4 = st.ip_addresses(v=4).map(str)
ipv6 = st.ip_addresses(v=6).map(str)
hostname = st.one_of(dns_name, ipv4, ipv6)
port = st.integers(min_value=0, max_value=65535)
scheme = st.from_regex(r'\A[a-z][a-z0-9+.-]{0,10}\Z')

# Components of a URL, in their raw (encoded) form.
path = st.lists(st.from_regex(r'\A[a-zA-Z0-9._~!$&\'()*+,;=:@-]*\Z'),
                max_size=4).map(lambda segs: '/' + '/'.join(segs))
query = st.from_regex(r'\A[a-zA-Z0-9._~!$&\'()*+,;=:@/?-]*\Z')
fragment = query


@st.composite
def urls(draw):
    netloc = draw(hostname)
    if ':' in netloc:
        netloc = '[%s]' % netloc
    if draw(st.booleans()):
        netloc += ':%d' % draw(port)
    url = '%s://%s%s' % (draw(scheme), netloc, draw(path))
    if draw(st.booleans()):
        url += '?' + draw(query)
    if draw(st.booleans()):
        url += '#' + draw(fragment)
    return URLObject(url)


def components(url):
    """Every component of a URL, as parsed by urllib."""
    split = urlsplit(url)
    return {'scheme': split.scheme, 'username': split.username,
            'password': split.password, 'hostname': split.hostname,
            'port': split.port, 'path': split.path, 'query': split.query,
            'fragment': split.fragment}


def assert_only_changed(before, after, *changed):
    old, new = components(before), components(after)
    for name in old:
        if name not in changed:
            assert old[name] == new[name], name


def normalized_host(host):
    try:
        return str(ipaddress.ip_address(host))
    except ValueError:
        return host.lower()


# Netloc components ##########################################################

@given(urls(), hostname)
def test_with_hostname_round_trips_and_changes_nothing_else(url, host):
    new = url.with_hostname(host)
    assert normalized_host(new.hostname) == normalized_host(host)
    assert_only_changed(url, new, 'hostname')


@given(urls(), port)
def test_with_port_round_trips_and_changes_nothing_else(url, port):
    new = url.with_port(port)
    assert new.port == port
    assert_only_changed(url, new, 'port')
    assert_only_changed(url, new.without_port(), 'port')
    assert new.without_port().port is None


@given(urls(), plain_text.filter(bool), plain_text)
def test_with_auth_round_trips_and_changes_nothing_else(url, user, password):
    new = url.with_auth(user, password)
    assert unquote(new.username) == user
    assert unquote(new.password or '') == password
    assert_only_changed(url, new, 'username', 'password')
    assert_only_changed(url, new.without_auth(), 'username', 'password')


# Other components ###########################################################

@given(urls(), scheme)
def test_with_scheme_changes_nothing_else(url, new_scheme):
    new = url.with_scheme(new_scheme)
    assert new.scheme == new_scheme
    assert_only_changed(url, new, 'scheme')


@given(urls(), path)
def test_with_path_changes_nothing_else(url, new_path):
    new = url.with_path(new_path)
    assert new.path == new_path
    assert_only_changed(url, new, 'path')


@given(urls(), query)
def test_with_query_changes_nothing_else(url, new_query):
    new = url.with_query(new_query)
    assert new.query == new_query
    assert_only_changed(url, new, 'query')


@given(urls(), text)
def test_with_fragment_round_trips_decoded_text(url, new_fragment):
    new = url.with_fragment(new_fragment)
    assert new.fragment == new_fragment
    assert_only_changed(url, new, 'fragment')


@given(urls(), text)
def test_add_path_segment_round_trips_decoded_text(url, segment):
    new = url.add_path_segment(segment)
    assert new.path.segments[-1] == segment
    assert_only_changed(url, new, 'path')


# A lone parameter with an empty name and no value is an empty query string,
# so it can't round-trip.
@given(st.lists(st.tuples(text, st.one_of(st.none(), text))
                .filter(lambda p: p != ('', None)), max_size=5))
def test_query_params_round_trip(params):
    qs = QueryString('')
    for name, value in params:
        qs = qs.add_param(name, value)
    assert qs.list == params


@given(text, text, text)
def test_set_param_replaces_all_values(name, first, second):
    qs = QueryString('').add_param(name, first).add_param(name, first)
    assert qs.set_param(name, second).multi_dict == {name: [second]}


# Paths ######################################################################

# Empty segments are collapsed (except a trailing one, which marks a non-leaf
# path), so they can't round-trip.
@given(st.lists(text.filter(bool), min_size=1, max_size=5),
       st.booleans())
def test_join_segments_round_trips(segments, trailing_slash):
    if trailing_slash:
        segments.append('')
    assert URLPath.join_segments(segments).segments == tuple(segments)


# Relative resolution ########################################################

ref_segment = st.sampled_from(['', '.', '..', 'g', 'h;x', 'g.'])
# urlsplit() can't distinguish an empty query or fragment from a missing one,
# so they are always non-empty here.
relative_ref = st.builds(
    lambda absolute, segs, q, f: (
        ('/' if absolute else '') + '/'.join(segs)
        + ('?' + q if q is not None else '')
        + ('#' + f if f is not None else '')),
    st.booleans(), st.lists(ref_segment, max_size=4),
    st.one_of(st.none(), st.just('y')),
    st.one_of(st.none(), st.just('s')))


@given(urls(), relative_ref.filter(lambda r: not r.startswith('//')))
def test_relative_never_changes_scheme_or_host(base, ref):
    result = base.relative(ref)
    assert result.scheme == base.scheme
    assert result.netloc == base.netloc


@given(relative_ref.filter(lambda r: r and not r.startswith(('?', '//'))
                           and '#' not in r))
def test_relative_matches_urljoin_for_path_references(ref):
    base = 'http://a/b/c/d;p?q'
    assert URLObject(base).relative(ref) == urljoin(base, ref)


# IRIs #######################################################################

iri_label = st.text(st.characters(whitelist_categories=('Ll', 'Lo', 'Nd')),
                    min_size=1, max_size=10)
iri_host = st.lists(iri_label, min_size=1, max_size=3).map('.'.join)


@st.composite
def iris(draw):
    userinfo = ''
    if draw(st.booleans()):
        userinfo = draw(plain_text.filter(lambda s: '@' not in s and s))
        for char in '/?#[]':
            userinfo = userinfo.replace(char, '')
        userinfo = (userinfo or 'u') + '@'
    host = draw(iri_host)
    return ('https://%s%s/%s?%s#%s'
            % (userinfo, host, draw(plain_text).replace('?', '').replace('#', ''),
               draw(plain_text).replace('#', ''), draw(plain_text)))


def idna(host):
    try:
        return host.encode('idna').decode('ascii')
    except UnicodeError:
        return None


@given(iris())
def test_from_iri_produces_ascii_and_is_idempotent(iri):
    host = urlsplit(iri).hostname
    if idna(host) is None:
        with pytest.raises(ValueError):
            URLObject.from_iri(iri)
        return
    url = URLObject.from_iri(iri)
    url.encode('ascii')
    assert ' ' not in url
    assert URLObject.from_iri(url) == url
    assert url.hostname == idna(host).lower()
