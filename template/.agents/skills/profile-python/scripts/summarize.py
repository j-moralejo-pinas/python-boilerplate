#!/usr/bin/env python3
"""Summarize py-spy's weighted, collapsed-stack raw output."""

import argparse
from collections import Counter
from pathlib import Path


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("profile", type=Path)
    parser.add_argument("--limit", type=int, default=25)
    args = parser.parse_args()
    if args.limit < 1:
        parser.error("--limit must be positive")

    inclusive: Counter[str] = Counter()
    self_samples: Counter[str] = Counter()
    stacks: Counter[str] = Counter()
    total = 0
    with args.profile.open(encoding="utf-8") as source:
        for line_number, line in enumerate(source, 1):
            if not line.strip():
                continue
            try:
                stack, weight_text = line.rstrip().rsplit(None, 1)
                weight = int(weight_text)
                frames = stack.split(";")
                if weight <= 0 or any(not frame for frame in frames):
                    raise ValueError
            except ValueError:
                parser.error(f"invalid collapsed stack on line {line_number}")
            total += weight
            stacks[stack] += weight
            self_samples[frames[-1]] += weight
            for frame in set(frames):
                inclusive[frame] += weight
    if not total:
        parser.error("profile contains no samples")

    print(f"Total weighted samples: {total}")
    for title, counts in (("Inclusive frames", inclusive), ("Self frames", self_samples), ("Stacks", stacks)):
        print(f"\n{title}:")
        for item, count in counts.most_common(args.limit):
            print(f"{count:9d} {100 * count / total:6.2f}%  {item}")


if __name__ == "__main__":
    main()
