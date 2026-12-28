URLObject 3
===========

|PyPI| |Build Status| |Python Versions|

.. note::

    **This project is no longer maintained, and the repository has been
    archived.** 3.1.0 is the final release. It works on Python 3.8 to 3.15
    (including free-threaded builds) and has no dependencies, so it should
    keep working for a long while. If you need a maintained alternative,
    `yarl <https://github.com/aio-libs/yarl>`__ and
    `hyperlink <https://github.com/python-hyper/hyperlink>`__ cover similar
    ground. You are welcome to fork it: it's in the public domain.

``URLObject`` is a utility class for manipulating URLs. The latest
incarnation of this library builds upon the ideas of its predecessor,
but aims for a clearer API, focusing on proper method names over
operator overrides. It's also being developed from the ground up in a
test-driven manner, and has full Sphinx documentation.

Installation
------------

URLObject is hosted on PyPI_. Install it using ``pip``:

.. code:: sh

    pip install URLObject

Quickstart
----------

Check out the
`quickstart <https://urlobject.readthedocs.io/en/latest/quickstart.html>`__
on ReadTheDocs to get started.

Standards compliance
--------------------

URLObject is a thin layer over Python's ``urllib.parse``, and inherits its
parsing behaviour, which broadly follows `RFC 3986
<https://www.rfc-editor.org/rfc/rfc3986>`__. Relative URL resolution
(``URLObject.relative()``) matches all the normal and abnormal examples in
section 5.4 of RFC 3986. ``URLObject.from_iri()`` approximates section 3.1 of
`RFC 3987 <https://www.rfc-editor.org/rfc/rfc3987>`__, using Python's built-in
IDNA 2003 codec for hostnames. URLObject does not validate URLs, and query
strings are handled using the ``application/x-www-form-urlencoded``
conventions (``+`` for space; ``&`` or ``;`` as separators) rather than any
formal standard.

Changes in 3.1.0
----------------

- Support Python 3.8 to 3.15, including free-threaded builds. Python 2
  support and the bundled copy of ``six`` have been removed.
- Fix netloc-modifying methods (``with_port()``, ``without_port()``,
  ``with_auth()`` and so on) on URLs with IPv6 hosts, which previously
  raised ``ValueError`` or produced a broken URL (#48).
- ``from_iri()`` now IDNA-encodes only the host, so credentials are no
  longer mangled into the hostname (#49), and percent-encodes non-ASCII
  credentials as UTF-8.
- ``from_iri()`` no longer escapes reserved characters such as ``+``, ``/``,
  ``:`` and ``?``, which changed the meaning of URLs (e.g. ``q=a+b`` became
  ``q=a%2Bb``). Characters which are not allowed in URLs, such as spaces,
  are still escaped.
- ``with_fragment()`` no longer escapes ``/`` and ``?``.
- ``with_username()``, ``with_password()`` and ``with_auth()`` escape
  ``@``, ``:``, ``\`` and the other netloc delimiters (and control
  characters), so they can no longer change the hostname of a URL.
- **Input validation.** Methods which take raw URL components
  (``with_scheme()``, ``with_netloc()``, ``with_hostname()``, ``with_path()``,
  ``with_query()``) now raise ``ValueError`` if given ASCII control
  characters such as CR and LF, which previously allowed header injection.
  ``with_hostname()`` and ``with_netloc()`` reject values which would change
  the structure of the URL (such as ``evil.com#`` or ``evil.com/@good.com``),
  ``with_scheme()`` rejects invalid schemes, and ``with_port()`` rejects
  ports outside 0-65535. See ``SECURITY.md``.
- ``from_iri()`` raises ``ValueError`` consistently when a hostname can't be
  IDNA-encoded (previously the exception type varied by Python version), or
  when Python's IDNA codec would produce an invalid hostname (some Unicode
  characters are normalized to a space, for example).
- ``URLPath.relative()`` no longer doubles a leading ``//`` in its result.
- Property-based tests (using Hypothesis) check that every ``with_*()``
  method round-trips and never changes any other part of the URL.
- Fix crashes when modifying a netloc with no hostname, and when inspecting
  an empty path.
- Passing ``None`` inside a list value to ``add_query_param()`` adds a
  bare parameter, as a plain ``None`` value does.

(Un)license
-----------

This is free and unencumbered software released into the public domain.

Anyone is free to copy, modify, publish, use, compile, sell, or
distribute this software, either in source code form or as a compiled
binary, for any purpose, commercial or non-commercial, and by any means.

In jurisdictions that recognize copyright laws, the author or authors of
this software dedicate any and all copyright interest in the software to
the public domain. We make this dedication for the benefit of the public
at large and to the detriment of our heirs and successors. We intend
this dedication to be an overt act of relinquishment in perpetuity of
all present and future rights to this software under copyright law.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS
OR IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF
MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT.
IN NO EVENT SHALL THE AUTHORS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING
FROM, OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER
DEALINGS IN THE SOFTWARE.

For more information, please refer to http://unlicense.org/

Credits
~~~~~~~

Many thanks go to `Aron Griffis <http://arongriffis.com/>`__ for porting
this library to Python 3, and to
`vmalloc <https://github.com/vmalloc>`__ for work on the comprehensive
API documentation and Sphinx setup.

.. |PyPI| image:: https://img.shields.io/pypi/v/URLObject.svg?style=plastic
   :target: PyPI_

.. |Build Status| image:: https://github.com/zacharyvoase/urlobject/actions/workflows/test.yml/badge.svg
   :target: https://github.com/zacharyvoase/urlobject/actions/workflows/test.yml

.. |Python Versions| image:: https://img.shields.io/pypi/pyversions/urlobject.svg?style=plastic
   :target: PyPI_

.. _PyPI: https://pypi.org/project/URLObject/
