def load_wordlist(file_name: str) -> set[str]:
    wordlist = set[str]()
    with open(file_name, 'r', encoding = 'utf-8') as fin:
        for line in fin:
            word = line.strip()
            wordlist.add(word)
    return wordlist
