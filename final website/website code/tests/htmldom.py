"""Tiny HTML tree builder for the tests (standard library only)."""
import html
import re
from html.parser import HTMLParser

VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source", "track", "wbr"}


class Node:
    def __init__(self, tag, attrs=None, parent=None):
        self.tag, self.attrs, self.parent, self.children = tag, dict(attrs or {}), parent, []

    def iter(self, tag=None):
        for c in self.children:
            if isinstance(c, Node):
                if tag is None or c.tag == tag:
                    yield c
                yield from c.iter(tag)

    def ancestor(self, tag):
        n = self.parent
        while n is not None:
            if n.tag == tag:
                return n
            n = n.parent
        return None

    def has_class(self, cls):
        return cls in self.attrs.get("class", "").split()

    def ancestor_cls(self, cls):
        n = self.parent
        while n is not None:
            if n.has_class(cls):
                return n
            n = n.parent
        return None

    def find_cls(self, cls):
        return [n for n in self.iter() if n.has_class(cls)]

    def text(self):
        parts = []

        def walk(n):
            for c in n.children:
                if isinstance(c, Node):
                    if c.tag in ("script", "style", "template"):
                        continue
                    walk(c)
                else:
                    parts.append(c)
        walk(self)
        return clean(" ".join(parts))


class _Builder(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.root = Node("#root")
        self.cur = self.root

    def handle_starttag(self, tag, attrs):
        n = Node(tag, attrs, self.cur)
        self.cur.children.append(n)
        if tag not in VOID:
            self.cur = n

    def handle_startendtag(self, tag, attrs):
        self.cur.children.append(Node(tag, attrs, self.cur))

    def handle_endtag(self, tag):
        n = self.cur
        while n is not None and n.tag != tag:
            n = n.parent
        if n is not None and n.parent is not None:
            self.cur = n.parent

    def handle_data(self, data):
        self.cur.children.append(data)


def parse(text):
    b = _Builder()
    b.feed(text)
    return b.root


def clean(s):
    s = html.unescape(s)
    s = (s.replace("–", "-").replace("—", "-").replace("‘", "'")
          .replace("’", "'").replace("“", '"').replace("”", '"').replace("\xa0", " "))
    return re.sub(r"\s+", " ", s).strip()
