from bs4 import Tag
from .bracket import BRACKET_TAG_NAMES

OTHER_AUXILIARY_SYMBOL_TAG_NAMES = [
    'd',
    'corr',
    'note'
]

AUXILIARY_SYMBOL_TAG_NAMES = set(BRACKET_TAG_NAMES + OTHER_AUXILIARY_SYMBOL_TAG_NAMES)

def is_auxiliary_symbol(tag: Tag) -> bool:
    return tag.name in AUXILIARY_SYMBOL_TAG_NAMES

if __name__ == '__main__':
    print(AUXILIARY_SYMBOL_TAG_NAMES)
