import typing
from typing import Literal

BracketType = Literal['laes', 'del', 'ras']
OPENING_BRACKET_SUFFIX = '_in'
CLOSING_BRACKET_SUFFIX = '_fin'

BRACKET_TYPES = typing.get_args(BracketType)
BRACKET_SUFFIXES = [OPENING_BRACKET_SUFFIX, CLOSING_BRACKET_SUFFIX]
BRACKET_TAG_NAMES = [bracket_type + bracket_suffix
                     for bracket_type in BRACKET_TYPES
                     for bracket_suffix in BRACKET_SUFFIXES]

def get_opening_bracket(bracket_type: BracketType) -> str:
  return bracket_type + OPENING_BRACKET_SUFFIX

def get_closing_bracket(bracket_type: BracketType) -> str:
  return bracket_type + CLOSING_BRACKET_SUFFIX

if __name__ == '__main__':
  print(BRACKET_TAG_NAMES)
