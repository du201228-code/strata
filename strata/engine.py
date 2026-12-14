"""Stream Git history and learn associations from small commits."""
import subprocess
from collections import Counter, defaultdict
from itertools import combinations


def records(stream):
    carry = b""
    while block := stream.read(65536):
        *parts, carry = (carry + block).split(b"\0")
        yield from parts
    if carry:
        yield carry


def history(repo, limit):
    cmd = ["git", "-C", str(repo), "log", "--no-merges", "--topo-order",
           "--no-renames", "--no-ext-diff", "--no-textconv", "--numstat",
           "-z", "--format=commit:%H%x00%aN", "-n", str(limit), "HEAD", "--"]
    with subprocess.Popen(cmd, stdout=subprocess.PIPE) as proc:
        items = iter(records(proc.stdout))
        commit = None
        for item in items:
            if item.startswith(b"commit:"):
                if commit is not None:
                    yield commit
                commit = (next(items), {})
            elif item:
                added, removed, path = item.lstrip(b"\n").split(b"\t", 2)
                churn = None if added == b"-" else int(added) + int(removed)
                commit[1][path.decode("utf8", "backslashreplace")] = churn
        if proc.wait():
            raise ValueError("Git failed. Check the repository and its HEAD.")
        if commit is not None:
            yield commit


class Model:
    def __init__(self, cap=40, minimum=2):
        self.cap, self.minimum = cap, minimum
        self.count = self.skipped = 0
        self.authors = defaultdict(Counter)
        self.churn = Counter()
        self.binary = Counter()
        self.support = Counter()
        self.edges = defaultdict(Counter)

    def add(self, author, files):
        self.count += 1
        for path, lines in files.items():
            self.authors[path][author] += 1
            self.churn[path] += lines or 0
            self.binary[path] += int(lines is None)
        if len(files) > self.cap:
            self.skipped += 1
            return
        self.support.update(files.keys())
        for a, b in combinations(files, 2):
            self.edges[a][b] += 1
            self.edges[b][a] += 1

    def score(self, a, b, together):
        return together / (self.support[a] + self.support[b] - together)

    def suggest(self, paths, k=5):
        seeds = set(paths)
        scores = Counter()
        for a in sorted(seeds):
            for b, n in self.edges.get(a, {}).items():
                if b not in seeds and n >= self.minimum:
                    scores[b] += self.score(a, b, n)
        return sorted(scores, key=lambda b: (-scores[b], b))[:k]

    def report(self, top):
        rows = []
        for path, authors in self.authors.items():
            touches = sum(authors.values())
            rows.append(dict(path=path, touches=touches, churn=self.churn[path],
                             binary=self.binary[path], authors=len(authors),
                             share=round(max(authors.values()) / touches, 4)))
        rows.sort(key=lambda r: (-r["touches"], -r["churn"], r["path"]))
        links = []
        for a, neighbors in self.edges.items():
            for b, n in neighbors.items():
                if a < b and n >= self.minimum:
                    links.append(dict(a=a, b=b, n=n, score=round(self.score(a, b, n), 5)))
        links.sort(key=lambda e: (-e["score"], -e["n"], e["a"], e["b"]))
        return dict(commits=self.count, excluded=self.skipped, files=len(rows),
                    pairs=len(links), rows=rows[:top], links=links[:top],
                    cap=self.cap, minimum=self.minimum)


def evaluate(model, held):
    """For each test commit, hide each path once. Never train on the test set."""
    total = hits = eligible = baseline = 0
    popular = sorted(model.support, key=lambda p: (-model.support[p], p))
    for _, files in held:
        if not 2 <= len(files) <= model.cap:
            continue
        eligible += 1
        for target in files:
            seeds = set(files) - {target}
            total += 1
            hits += target in model.suggest(seeds)
            baseline += target in [p for p in popular[:len(seeds)+5] if p not in seeds][:5]
    return dict(held=len(held), evaluated=eligible, trials=total, hits=hits, baseline=baseline)
