import argparse
import csv
import math
import re
from collections import Counter
from pathlib import Path

DATA = Path(__file__).resolve().parent / "data"


def read_rows(name):
    with (DATA / name).open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream, delimiter="\t"))


def features(text, method):
    words = re.findall(r"[а-яa-z0-9]+", text.lower().replace("ё", "е"))
    if method == "word":
        return words
    grams = []
    for word in words:
        padded = " " + word + " "
        for width in (3, 4, 5):
            grams.extend(padded[i:i + width] for i in range(len(padded) - width + 1))
    return grams


class SearchIndex:
    def __init__(self, listings, method):
        self.method = method
        self.listings = listings
        counts = [Counter(features(row["title"] + " " + row["description"], method))
                  for row in listings]
        frequency = Counter()
        for row in counts:
            frequency.update(row.keys())
        self.idf = {term: 1 + math.log((len(counts) + 1) / (df + 1))
                    for term, df in frequency.items()}
        self.vectors = [self.vector(row) for row in counts]

    def vector(self, counts):
        weighted = {term: (1 + math.log(n)) * self.idf[term]
                    for term, n in counts.items() if term in self.idf}
        norm = math.sqrt(sum(x * x for x in weighted.values()))
        return {term: x / norm for term, x in weighted.items()}

    def search(self, query, k):
        query_vector = self.vector(Counter(features(query, self.method)))
        hits = []
        for listing, vector in zip(self.listings, self.vectors):
            score = sum(weight * vector.get(term, 0) for term, weight in query_vector.items())
            if score > 0:
                hits.append((score, listing))
        hits.sort(key=lambda hit: (-hit[0], hit[1]["id"]))
        return hits[:k]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("query", help="Поисковый запрос на русском языке")
    parser.add_argument("--method", choices=("word", "char"), default="char")
    args = parser.parse_args()
    hits = SearchIndex(read_rows("listings.tsv"), args.method).search(args.query, 5)
    if not hits:
        print("Совпадений нет.")
    for score, listing in hits:
        print(f'{score:.3f}  {listing["title"]}  [{listing["id"]}]')


if __name__ == "__main__":
    main()
