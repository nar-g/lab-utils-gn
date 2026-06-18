# labtools

Utilities for working with FASTA files, contaminants, and microscopy image publishing.

## Guide

Open [guide.html](guide.html) for command-by-command usage examples, including the JSON format for scale-bar lengths.

## Install

```bash
pip install .
```

## CLI

```bash
labtools --help
```

If you install into an Anaconda base environment and see a PATH warning for `labtools.exe`, `typer.exe`, or `tifffile.exe`, the install still succeeded. You can run the commands with `python -m pip`, add the reported Scripts directory to PATH, or call the executable by its full path.

The `labtools proteome add-contaminants` command uses the bundled universal contaminants FASTA by default, so you do not need to copy that file into your working folder.
