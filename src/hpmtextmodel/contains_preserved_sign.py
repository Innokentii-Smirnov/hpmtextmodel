import re
from bs4 import Tag
from bs4.element import PageElement, NavigableString

broken_form = re.compile(r'([-x …]|\(-\))*')

def is_broken_form(string: str) -> bool:
  return broken_form.fullmatch(string) is not None

def contains_preserved_sign(element: PageElement) -> bool:
  if isinstance(element, Tag):
    return any(contains_preserved_sign(child)
               for child in element.children)
  elif isinstance(element, NavigableString):
    return not is_broken_form(element)
  else:
    # An XML comment
    return False
