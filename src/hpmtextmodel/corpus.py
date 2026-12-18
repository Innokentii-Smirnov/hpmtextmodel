from __future__ import annotations
from dataclasses import dataclass
from collections.abc import Iterable
from typing import Callable, Sequence, Optional
import regex as re
from bs4 import Tag
from .text import Text, SentenceBoundary
import os
from tqdm.auto import tqdm
from os import path
from .line import Line
from itertools import chain
import logging
from logging import getLogger
from .word import Word
from .morph import Morph, Annotation
from .bracket import BracketType
from .language import Language
from .loading import load_wordlist
logger = getLogger(__name__)

PROCESSED_FILE_LOGGER_NAME = 'processed_files'
processed_file_logger = getLogger(PROCESSED_FILE_LOGGER_NAME)
SKIPPED_FILE_LOGGER_NAME = 'skipped_files'
skipped_file_logger = getLogger(SKIPPED_FILE_LOGGER_NAME)

def to_be_procecced(triple: tuple[str, list[str], list[str]]) -> bool:
  dirpath, dirnames, filenames = triple
  _, folder = path.split(dirpath)
  return folder != 'Backup'

@dataclass
class Corpus:
  input_directory: str

  def sentences(self, sentence_boundaries: Sequence[SentenceBoundary],
                on_text_end: Callable[[Text], None]) -> Iterable[Iterable[tuple[Tag, str]]]:
    for text in self.texts:
      for sentence in text.sentences(sentence_boundaries):
        yield sentence
      on_text_end(text)

  @property
  def texts(self) -> Iterable[Text]:
    walk = sorted(filter(to_be_procecced, os.walk(self.input_directory)))
    progress_bar = tqdm(walk)
    for dirpath, dirnames, filenames in progress_bar:
      rel_path = dirpath.removeprefix(self.input_directory).removeprefix(os.sep)
      processed_file_logger.info(rel_path)
      _, folder = path.split(dirpath)
      progress_bar.set_postfix_str(folder)
      for filename in sorted(filenames):
        text_id, ext = path.splitext(filename)
        if ext == '.xml':
          rel_name = path.join(rel_path, filename)
          infile = path.join(dirpath, filename)
          try:
            with open(infile, 'r', encoding='utf-8') as fin:
              text = Text.parse(rel_path, text_id, fin)
            if text is None:
              skipped_file_logger.info(rel_name)
            else:
              yield text
          except (KeyError, ValueError, AssertionError):
            skipped_file_logger.info(rel_name)
            logger.exception(
              'A text could not be read from the file %s because of the following exception:', rel_name
            )

  @property
  def lines(self) -> Iterable[Line]:
    return chain.from_iterable(text.lines for text in self.texts)

  @property
  def words(self) -> Iterable[Word]:
    return chain.from_iterable(text.words for text in self.texts)

  def iterate_over_words(self, on_text_end: Callable[[Text], None]) -> Iterable[Word]:
    for text in self.texts:
      yield from text.words
      on_text_end(text)

  @property
  def annotations(self) -> Iterable[list[Annotation]]:
    for text in self.texts:
      yield from text.annotations

  def zip(self, other: Corpus) -> Iterable[tuple[Text, Text]]:
    for own_text, other_text in zip(self.texts, other.texts, strict=True):
      if own_text.text_id != other_text.text_id:
        message = 'Texts had different identifiers: {0} and {1}'.format(
          own_text.text_id, other_text.text_id
        )
        raise ValueError(message)
      yield own_text, other_text

  def replace_in_transliteration(self, substring_pattern: str, replacement: str,
                                 output_directory: str,
                                 wordlist_file_name: str | None,
                                 language: Optional[str] = None) -> None:
    if wordlist_file_name is not None:
      wordlist = load_wordlist(wordlist_file_name)
    else:
      wordlist = None
    pattern = re.compile(substring_pattern)
    for text in self.texts:
      modified = False
      for word in text.words:
        if language is None or word.lang == language:
          word_modified = word.replace_in_transliteration(pattern, replacement, wordlist)
          modified = modified or word_modified
      if modified:
        text.store_in(output_directory)

  def normalize_brackets(self, bracket_type: BracketType,
                         output_directory: str,
                         language: Optional[Language] = None) -> None:
    for text in self.texts:
      modified = text.normalize_brackets(bracket_type, language)
      if modified:
        text.store_in(output_directory)

  def rewrite(self, output_directory: str) -> None:
    for text in self.texts:
      text.store_in(output_directory)

  def unpack_alternative_segmentations(self, output_directory: str) -> None:
    for text in self.texts:
      modified = text.unpack_alternative_segmentations()
      if modified:
        text.store_in(output_directory)

  def assign_composite_selections(self, output_directory: str) -> None:
    for text in self.texts:
      modified = text.assign_composite_selections()
      if modified:
        text.store_in(output_directory)

  def extract_morph_tags(self, language: str | None) -> None:
    logging.disable()
    morph_tags = set[str]()
    for word in self.words:
      if language is None or word.lang == language:
        for selection in word.selections:
          if selection is not None:
            if selection.lexeme in word.analyses:
              analysis = word.analyses[selection.lexeme]
              morph = Morph.parse(analysis)
              if morph is not None:
                morph_tags |= set(morph.all_morph_tags)
    for morph_tag in sorted(morph_tags):
      print(morph_tag)

  def find_wordform_types(self, substring: str, language: Optional[str] = None,
                          tag_name: Optional[str] = None) -> None:
    logging.disable()
    wordform_types = set[str]()
    for word in self.words:
      if language is None or word.lang == language:
        if tag_name is None:
          if substring in word.transliteration:
            wordform_types.add(word.transliteration)
        else:
          if word.has_child_element(tag_name, substring):
            wordform_types.add(word.transliteration)
    for wordform_type in sorted(wordform_types):
      print(wordform_type)

  def delete_not_selected_analyses(self, output_directory: str,
                                   language: Optional[Language] = None) -> None:
    for text in self.texts:
      modified = text.delete_not_selected_analyses(language)
      if modified:
        text.store_in(output_directory)

  def replace_translation(self, output_directory: str, old_translation: str,
                          new_translation: str, language: str | None) -> None:
    for text in self.texts:
      modified = text.replace_translation(old_translation, new_translation, language)
      if modified:
        text.store_in(output_directory)
