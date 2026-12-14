# Strata

**Which files should I review alongside this change?** Strata learns from files that changed together in local Git history. It produces a searchable, self-contained HTML report and JSON for automation. Python 3.10+ and Git, no third-party packages.

## Try it

Open [the sample report](examples/demo.html) locally in a browser. To build it again, run the following from the project root:

```sh
python3 examples/demo.py
python3 -m unittest -v
```

The example builds a disposable repository of 96 **synthetic** commits with deliberately correlated source and test files. It checks whether the model trained on 76 commits can recover hidden paths in the other 20. This fixture tests behavior and is not a benchmark of real projects.

## Analyze a checkout

```sh
python3 -m strata ../my-project --html report.html --json report.json
python3 -m strata ../my-project --changed src/chat.py tests/test_chat.py
python3 -m strata ../my-project --limit 3000 --holdout 100 --html evaluation.html
```

Paths after `--changed` are relative to the target repository root. Without output flags, JSON goes to stdout. Output files are overwritten. Reports contain repository paths, so review before sharing. No network service is required.

## Reading the numbers

- **Hotspots** rank by commit touches, then added plus deleted lines. Binary files contribute touches but no lines. Top share measures the largest fraction of touches by one author name, not ownership or expertise. Names use Git mailmap; namesakes may be merged. Names are omitted from reports.
- **Co-changes** use Jaccard similarity: shared commits divided by commits containing either file. A pair must occur together at least twice (`--minimum 2`). Commits touching more than 40 files (`--cap 40`) contribute to hotspots only. Each eligible commit of size k adds k(k−1)/2 pair observations. The graph stays in memory.
- **Suggestions** sum similarities to supplied paths, exclude those paths, then return at most five neighbors. Ties use path order. The exported lists default to `--top 100` each; predictions use the full graph.
- **Evaluation** sets aside the first N non-merge commits in Git's newest-first topological traversal. For each held-out change with 2 to cap paths, hide one path at a time and measure top-five hits. The baseline ranks training paths by frequency, excluding visible paths. Unseen targets count as misses. No held-out commit updates either ranking. With a holdout, all displayed training statistics exclude those commits.

## Limits

By default the tool reads at most 3,000 non-merge commits reachable from HEAD. Shallow clones limit evidence. Renames count as deletion and addition. Historical paths can refer to deleted files. Co-change is an association, not proof of dependency. Use a trusted local checkout. Only UTF-8 paths are reliably distinguished.

## 中文使用说明

在本项目根目录执行 `python3 -m strata ../my-project --html report.html`，把第二个项目路径换成你自己的 Git 仓库路径。打开生成的网页，点击 Hotspots 查看改动热点，点击 Co-changes 查看常一起修改的文件。使用搜索框过滤路径。

刚初始化的仓库没有足够的历史记录时，可以先打开 examples/demo.html 体验。回测参数必须小于实际可用提交数。带有 --holdout 的报告适合评估效果，日常推荐请去掉这个参数。

## Contributing

Include a small synthetic history and the expected ranking for scoring changes. Run the tests and regenerate the demo before submitting. Avoid including private repository reports.

Apache-2.0 · See [LICENSE](LICENSE).
