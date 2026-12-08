import argparse
import csv
from collections import defaultdict
from pathlib import Path
from statistics import mean

from search import SearchIndex, read_rows


def evaluate():
    listings = read_rows("listings.tsv")
    queries = read_rows("queries.tsv")
    ids = {row["id"] for row in listings}
    assert len(ids) == len(listings)
    assert len({q["query"] for q in queries}) == len(queries)
    details = []
    for method in ("word", "char"):
        index = SearchIndex(listings, method)
        groups = defaultdict(list)
        for q in queries:
            target = q["relevant"]
            assert target in ids, target
            hits = [row["id"] for _, row in index.search(q["query"], 5)]
            rank = hits.index(target) + 1 if target in hits else 0
            for group in ("all", q["type"]):
                groups[group].append(rank)
            details.append(dict(method=method, query=q["query"], expected=target,
                                rank_at_5=rank or "", top5=" ".join(hits)))
        print(f"\n{method:6}  {'group':12} {'n':>3}  Hit@1  Hit@3  MRR@5")
        for group, ranks in groups.items():
            first = mean(r == 1 for r in ranks)
            top3 = mean(0 < r <= 3 for r in ranks)
            mrr = mean(1 / r if r else 0 for r in ranks)
            print(f"        {group:12} {len(ranks):3}  {first:5.3f}  {top3:5.3f}  {mrr:5.3f}")
    return details


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--details", type=Path, help="Сохранить выдачу по всем запросам в TSV")
    args = parser.parse_args()
    details = evaluate()
    if args.details:
        with args.details.open("w", encoding="utf-8", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=details[0].keys(), delimiter="\t")
            writer.writeheader()
            writer.writerows(details)
