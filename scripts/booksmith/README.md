# booksmith

Generates compiled "books" (Markdown) from documentation files, and archives the exact source documents used to build each book.

## Usage

From repo root:

```bash
python scripts/booksmith/booksmith.py --config scripts/booksmith/books.json
```

Dry run (no files written):

```bash
python scripts/booksmith/booksmith.py --config scripts/booksmith/books.json --dry-run
```

Generate only specific book numbers:

```bash
python scripts/booksmith/booksmith.py --config scripts/booksmith/books.json --books 6 7
```

