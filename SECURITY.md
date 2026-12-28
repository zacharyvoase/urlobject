# Security policy

URLObject is **no longer maintained**, and this repository is archived.
3.1.0 is the final release, and no further security fixes will be made.

There is no private channel for reporting vulnerabilities. If you find one,
please don't open a public issue (the repository is read-only anyway).
Instead:

- If it is really a bug in Python's `urllib.parse`, which URLObject builds
  on, report it to the Python Security Response Team:
  https://www.python.org/dev/security/
- Otherwise, consider migrating to a maintained library such as
  [yarl](https://github.com/aio-libs/yarl) or
  [hyperlink](https://github.com/python-hyper/hyperlink), or fork URLObject
  (it is in the public domain) and fix it there.

## Hardening in the final release

- Methods which take raw URL components (`with_scheme`, `with_netloc`,
  `with_hostname`, `with_path`, `with_query`) raise `ValueError` for ASCII
  control characters, including CR and LF, to prevent header injection.
- `with_hostname` and `with_netloc` reject characters which would change the
  structure of the URL (`/ ? # @ \` and whitespace), and `with_port` rejects
  values outside 0-65535.
- `with_username`, `with_password` and `with_auth` percent-encode netloc
  delimiters and control characters, so they cannot change the hostname.
- The constructor, `URLObject(...)`, does **not** validate its input: it is a
  `str`, and an untrusted string stays untrusted. Use `URLObject.from_iri()`
  for user input, and check the scheme and hostname of any URL before
  redirecting to it.
