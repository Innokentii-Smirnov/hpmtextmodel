from bs4 import Tag
from .replace_final_bracket import replace_final_bracket
from .auxiliary_symbols import remove_auxiliary_symbols

def preprocess_for_wordlist_lookup(tag: Tag) -> None:
    replace_final_bracket(tag)
    remove_auxiliary_symbols(tag)
