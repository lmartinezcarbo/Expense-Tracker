# Expense Tracker

A simple expense tracker built with Python, SQLite, and Matplotlib.

## Features

- Record income and expenses
- Organize transactions by category
- View monthly summaries
- Generate charts for monthly analysis
- Use a graphical interface with Tkinter

## Requirements

- Python 3.10+
- matplotlib

Tkinter is included with most Python installations on Windows, macOS, and Linux, so it does not need to be listed in requirements.txt.

## Installation

1. Clone or open the project folder.
2. Create and activate a virtual environment (optional but recommended).
3. Install dependencies:

```bash
pip install -r requirements.txt
```

## Usage

### Run the graphical interface

```bash
python expensetracker.py --gui
```

### Initialize the database

```bash
python expensetracker.py init
```

### Add a category

```bash
python expensetracker.py category "Groceries" expense
```

### Add a transaction

```bash
python expensetracker.py transaction 50 expense Groceries "Weekly groceries" 2026-06-27
```

### View a monthly summary

```bash
python expensetracker.py summary 2026 6
```

### Generate a chart

```bash
python expensetracker.py chart 2026 6
```

### Load demo data

```bash
python expensetracker.py demo
```
