"""Python 2 stdlib compatibility aliases for Kodi-Light addons.

Chaquopy embeds CPython 3.11, while many Kodi addons still import Python 2
stdlib names such as cPickle. Registering aliases in sys.modules before an
addon runs lets those imports resolve to the Python 3 equivalents without
modifying the addon files. Nothing already in sys.modules is replaced.
"""
import io
import sys
import types

_SIMPLE = {
    "cPickle": "pickle",
    # Alias only names that Py3 stdlib does NOT probe as an optional C
    # accelerator. Aliasing _hashlib/_json/_pickle/_ssl to their pure-Python
    # parents makes stdlib.hmac expect hashlib.compare_digest and breaks
    # requests/urllib3 imports in addons.
    "_uuid": "uuid",
    "htmlentitydefs": "html.entities",
    "Queue": "queue",
    "ConfigParser": "configparser",
    "urlparse": "urllib.parse",
    "HTMLParser": "html.parser",
    "cookielib": "http.cookiejar",
    "Cookie": "http.cookies",
    "httplib": "http.client",
    "BaseHTTPServer": "http.server",
    "SimpleHTTPServer": "http.server",
    "SocketServer": "socketserver",
    "cElementTree": "xml.etree.ElementTree",
    "xmlrpclib": "xmlrpc.client",
    "SimpleXMLRPCServer": "xmlrpc.server",
    "thread": "_thread",
    "dummy_thread": "_dummy_thread",
    "copy_reg": "copyreg",
    "repr": "reprlib",
    "UserDict": "collections",
    "UserList": "collections",
    "UserString": "collections",
}


class _StringIO(io.StringIO):
    """cStringIO/StringIO replacement that also tolerates Py2-style bytes writes."""

    def write(self, s):
        if isinstance(s, (bytes, bytearray)):
            s = s.decode("utf-8", "replace")
        return super().write(s)

    def writelines(self, lines):
        for line in lines:
            self.write(line)


def _stringio_module(name):
    mod = types.ModuleType(name)
    mod.StringIO = _StringIO
    return mod


def _urllib2_module():
    import urllib.error
    import urllib.parse
    import urllib.request
    import urllib.response

    mod = types.ModuleType("urllib2")
    for src in (urllib.parse, urllib.error, urllib.request, urllib.response):
        for key, value in vars(src).items():
            if not key.startswith("_"):
                setattr(mod, key, value)
    return mod


def install():
    for old, target in _SIMPLE.items():
        if old in sys.modules:
            continue
        try:
            __import__(target, fromlist=["*"])
        except ImportError:
            continue
        mod = sys.modules.get(target)
        if mod is not None:
            sys.modules[old] = mod
    for old in ("cStringIO", "StringIO"):
        if old not in sys.modules:
            sys.modules[old] = _stringio_module(old)
    if "urllib2" not in sys.modules:
        sys.modules["urllib2"] = _urllib2_module()
    # Py2 code also calls urllib.urlencode / urllib.quote directly.
    import urllib.parse
    import urllib.request
    for name in ("urlencode", "quote", "quote_plus", "unquote", "unquote_plus",
                 "urlparse", "urlunparse", "urlsplit", "urljoin", "parse_qs", "parse_qsl"):
        if not hasattr(urllib, name) and hasattr(urllib.parse, name):
            setattr(urllib, name, getattr(urllib.parse, name))
    for name in ("urlopen", "Request", "urlretrieve"):
        if not hasattr(urllib, name) and hasattr(urllib.request, name):
            setattr(urllib, name, getattr(urllib.request, name))
