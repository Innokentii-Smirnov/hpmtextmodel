from argparse import ArgumentParser
from .corpus import Corpus

SUBPARSER_ARGUMENT_NAME = 'subparser_name'
OUTPUT_DIRECTORY_ARGUMENT_NAME = 'output_directory'
MAIN_PARSER_ARGS = {
  SUBPARSER_ARGUMENT_NAME,
  'input_directory',
  'inplace'
}
LANGUAGES = ['Hit', 'Hur', 'Akk']

if __name__ == '__main__':
  parser = ArgumentParser(
    prog='hpmtextmodel',
    description='Utilities for processing XML files with morphologically annotated texts'
  )
  parser.add_argument('input_directory', help='The directory with corpus XML files')
  parser.add_argument('--inplace', action='store_true', help='Modify the texts in place')
  subparsers = parser.add_subparsers(dest=SUBPARSER_ARGUMENT_NAME)
  repl_translit_subparser = subparsers.add_parser('replace_in_transliteration',
    help='Perform a regular expression replacement in transliterations'
  )
  repl_translit_subparser.add_argument('substring_pattern', help='A pattern for the substring to replace')
  repl_translit_subparser.add_argument('replacement', help='The replacement string')
  repl_translit_subparser.add_argument('--' + OUTPUT_DIRECTORY_ARGUMENT_NAME,
                                       help='A directory to store modified files')
  repl_translit_subparser.add_argument(
    '--wordlist-file-name',
    help='The name of a file containing a list of word-forms (each on a new line) in which the replacement should be performed'
  )
  repl_translit_subparser.add_argument('--language', choices=LANGUAGES,
                                       help='The language for which to perform the replacement')
  norm_brack_parser = subparsers.add_parser('normalize_brackets',
    help='Ensure zero bracket balance at word boundaries.'
  )
  norm_brack_parser.add_argument('bracket_type', choices=['del', 'laes', 'ras'],
                                 help='The type of brackets to normalize')
  norm_brack_parser.add_argument('--' + OUTPUT_DIRECTORY_ARGUMENT_NAME,
                                 help='A directory to store modified files')
  norm_brack_parser.add_argument('--language', choices=LANGUAGES,
                                 help='Perform bracket normalization only for lines that contain a word in the given language')
  rewrite_parser = subparsers.add_parser('rewrite',
    help='Rewrite the corpus, normalizing formatting like the order of some XML attributes'
  )
  rewrite_parser.add_argument('--' + OUTPUT_DIRECTORY_ARGUMENT_NAME,
                              help='A directory to store modified files')
  unpack_alt_segm_parser = subparsers.add_parser('unpack_alternative_segmentations',
    help='Convert tokens with ambiguous word segmentation to choice-elements'
  )
  unpack_alt_segm_parser.add_argument('--' + OUTPUT_DIRECTORY_ARGUMENT_NAME,
                              help='A directory to store modified files')
  assign_comp_segm_parser = subparsers.add_parser(
    'assign_composite_selections',
    help='Create composite selections for tokens with ambiguous word segmentation by aligning each morphological analysis to the word-form with minimal Levenshtein distance from the morphophonemic transcription in the analysis'
  )
  assign_comp_segm_parser.add_argument(
    '--' + OUTPUT_DIRECTORY_ARGUMENT_NAME,
    help='A directory to store modified files'
  )
  extr_morph_tags_parser = subparsers.add_parser(
    'extract_morph_tags',
    help='Print the set of morphological tags in the corpus'
  )
  extr_morph_tags_parser.add_argument(
    '--language', choices=LANGUAGES,
    help='The language for which to extract the morphological tags'
  )
  find_wrf_types_parser = subparsers.add_parser(
    'find_wordform_types',
    help='Find the set of word-forms containing a specific substring'
  )
  find_wrf_types_parser.add_argument(
    'substring',
    help='The substring to search for'
  )
  find_wrf_types_parser.add_argument(
    '--language', choices=LANGUAGES,
    help='Restrict the search to the given language'
  )
  find_wrf_types_parser.add_argument(
    '--tag-name',
    help='Restrict the search to child elements with the given tag name'
  )
  del_not_sel_an_parser = subparsers.add_parser(
    'delete_not_selected_analyses',
    help='Delete morphological analyses which are not selected'
  )
  del_not_sel_an_parser.add_argument(
    '--' + OUTPUT_DIRECTORY_ARGUMENT_NAME,
    help='A directory to store modified files'
  )
  del_not_sel_an_parser.add_argument(
    '--language', choices=LANGUAGES,
    help='Delete not selected analyses only for words in the specified language'
  )
  repl_translation_parser = subparsers.add_parser(
    'replace_translation',
    help='Replace some translation with another one for all words which have this translation'
  )
  repl_translation_parser.add_argument(
    '--' + OUTPUT_DIRECTORY_ARGUMENT_NAME,
    help='A directory to store modified files'
  )
  repl_translation_parser.add_argument(
    'old_translation',
    help='The translation to replace'
  )
  repl_translation_parser.add_argument(
    'new_translation',
    help='The translation to set for words with old_translation'
  )
  repl_translation_parser.add_argument(
    '--language', choices = LANGUAGES,
    help='Replace translation only for words in the specified language'
  )
  args = parser.parse_args()
  corpus = Corpus(args.input_directory)
  subparser_args = {key: value for key, value in vars(args).items()
                    if key not in MAIN_PARSER_ARGS}
  if args.inplace:
    subparser_args[OUTPUT_DIRECTORY_ARGUMENT_NAME] = args.input_directory
  getattr(corpus, args.subparser_name)(**subparser_args)
