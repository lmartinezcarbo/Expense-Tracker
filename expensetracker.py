import argparse
import sqlite3
from datetime import datetime
from pathlib import Path
from tkinter import StringVar, Tk, Toplevel, messagebox, ttk
from tkinter import PhotoImage
from typing import Dict, List, Optional, Tuple

try:
    import matplotlib.pyplot as plt
except ImportError:  # pragma: no cover - handled in runtime environment
    plt = None


DEFAULT_DB_PATH = Path(__file__).with_name("expenses.db")

# Database connection and initialization
def get_connection(db_path: Optional[Path | str] = None) -> sqlite3.Connection:
    db_file = Path(db_path or DEFAULT_DB_PATH)
    db_file.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(db_file)
    connection.row_factory = sqlite3.Row
    return connection


def init_db(db_path: Optional[Path | str] = None) -> Path:
    # Create the SQLite database and the tables needed to store categories and transactions.
    db_file = Path(db_path or DEFAULT_DB_PATH)
    with get_connection(db_file) as connection:
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS categories (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL UNIQUE,
                type TEXT NOT NULL CHECK(type IN ('income', 'expense')),
                created_at TEXT NOT NULL
            )
            """
        )
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS transactions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                amount REAL NOT NULL CHECK(amount >= 0),
                type TEXT NOT NULL CHECK(type IN ('income', 'expense')),
                category TEXT NOT NULL,
                description TEXT NOT NULL,
                transaction_date TEXT NOT NULL,
                created_at TEXT NOT NULL,
                FOREIGN KEY(category) REFERENCES categories(name)
            )
            """
        )
        connection.commit()

        defaults = [
            ("Salary", "income"),
            ("Food", "expense"),
            ("Transport", "expense"),
            ("Entertainment", "expense"),
        ]
        for name, kind in defaults:
            connection.execute(
                "INSERT OR IGNORE INTO categories (name, type, created_at) VALUES (?, ?, ?)",
                (name, kind, datetime.now().isoformat()),
            )
        connection.commit()
    return db_file


# Category management
def add_category(name: str, category_type: str, db_path: Optional[Path | str] = None) -> Dict[str, object]:
    normalized_name = name.strip()
    normalized_type = category_type.strip().lower()
    if normalized_type not in {"income", "expense"}:
        raise ValueError("Category type must be 'income' or 'expense'.")
    with get_connection(db_path) as connection:
        cursor = connection.execute(
            "INSERT OR IGNORE INTO categories (name, type, created_at) VALUES (?, ?, ?)",
            (normalized_name, normalized_type, datetime.now().isoformat()),
        )
        connection.commit()
        if cursor.rowcount == 0:
            existing = connection.execute(
                "SELECT id, name, type FROM categories WHERE name = ?",
                (normalized_name,),
            ).fetchone()
            return {"id": existing[0], "name": existing[1], "type": existing[2]}
        return {"id": cursor.lastrowid, "name": normalized_name, "type": normalized_type}


def list_categories(db_path: Optional[Path | str] = None) -> List[Dict[str, object]]:
    with get_connection(db_path) as connection:
        rows = connection.execute("SELECT id, name, type FROM categories ORDER BY type, name").fetchall()
        return [{"id": row[0], "name": row[1], "type": row[2]} for row in rows]


# Transaction handling
def add_transaction(
    amount: float,
    transaction_type: str,
    category: str,
    description: str,
    transaction_date: Optional[str] = None,
    db_path: Optional[Path | str] = None,
) -> Dict[str, object]:
    normalized_type = transaction_type.strip().lower()
    if normalized_type not in {"income", "expense"}:
        raise ValueError("Transaction type must be 'income' or 'expense'.")

    if transaction_date is None:
        transaction_date = datetime.now().date().isoformat()

    if not category.strip():
        raise ValueError("Category is required.")

    with get_connection(db_path) as connection:
        connection.execute(
            "INSERT INTO transactions (amount, type, category, description, transaction_date, created_at) VALUES (?, ?, ?, ?, ?, ?)",
            (
                float(amount),
                normalized_type,
                category.strip(),
                description.strip(),
                transaction_date,
                datetime.now().isoformat(),
            ),
        )
        connection.commit()
        row_id = connection.execute("SELECT last_insert_rowid()").fetchone()[0]
        return {
            "id": row_id,
            "amount": float(amount),
            "type": normalized_type,
            "category": category.strip(),
            "description": description.strip(),
            "transaction_date": transaction_date,
        }


# Monthly reporting and analytics
def get_monthly_summary(year: int, month: int, db_path: Optional[Path | str] = None) -> Dict[str, float]:
    month_str = f"{year:04d}-{month:02d}"
    with get_connection(db_path) as connection:
        income_row = connection.execute(
            "SELECT COALESCE(SUM(amount), 0) AS total FROM transactions WHERE type = 'income' AND substr(transaction_date, 1, 7) = ?",
            (month_str,),
        ).fetchone()
        expense_row = connection.execute(
            "SELECT COALESCE(SUM(amount), 0) AS total FROM transactions WHERE type = 'expense' AND substr(transaction_date, 1, 7) = ?",
            (month_str,),
        ).fetchone()
    income = float(income_row[0])
    expenses = float(expense_row[0])
    return {"income": income, "expenses": expenses, "net": income - expenses}


def get_category_breakdown(year: int, month: int, db_path: Optional[Path | str] = None) -> List[Tuple[str, float]]:
    month_str = f"{year:04d}-{month:02d}"
    with get_connection(db_path) as connection:
        rows = connection.execute(
            """
            SELECT category, SUM(amount) AS total
            FROM transactions
            WHERE type = 'expense' AND substr(transaction_date, 1, 7) = ?
            GROUP BY category
            ORDER BY total DESC
            """,
            (month_str,),
        ).fetchall()
    return [(row[0], float(row[1])) for row in rows]


def seed_demo_data(db_path: Optional[Path | str] = None) -> None:
    # Populate the database with a few realistic sample entries for testing and demo purposes.
    db_file = Path(db_path or DEFAULT_DB_PATH)
    init_db(db_file)

    categories = [
        ("Salary", "income"),
        ("Freelance", "income"),
        ("Groceries", "expense"),
        ("Transport", "expense"),
        ("Dining", "expense"),
    ]
    for name, kind in categories:
        add_category(name, kind, db_file)

    today = datetime.now().date()
    sample_transactions = [
        (1200.0, "income", "Salary", "Monthly salary", today.replace(day=1).isoformat()),
        (250.0, "income", "Freelance", "Website project", today.replace(day=5).isoformat()),
        (48.50, "expense", "Groceries", "Weekly groceries", today.replace(day=6).isoformat()),
        (18.20, "expense", "Transport", "Bus pass", today.replace(day=8).isoformat()),
        (32.00, "expense", "Dining", "Lunch with team", today.replace(day=12).isoformat()),
    ]

    for amount, transaction_type, category, description, date_value in sample_transactions:
        add_transaction(amount, transaction_type, category, description, date_value, db_file)


def plot_monthly_summary(year: int, month: int, output_path: Optional[Path | str] = None, db_path: Optional[Path | str] = None) -> Path:
    # Generate a simple visual report with a summary bar chart and an expense breakdown pie chart.
    if plt is None:
        raise ImportError("matplotlib is required to generate charts. Install it with pip install matplotlib.")

    summary = get_monthly_summary(year, month, db_path)
    breakdown = get_category_breakdown(year, month, db_path)
    output = Path(output_path or Path(__file__).with_name(f"summary_{year}_{month:02d}.png"))
    output.parent.mkdir(parents=True, exist_ok=True)

    labels = ["Income", "Expenses", "Net"]
    values = [summary["income"], summary["expenses"], summary["net"]]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12, 4))
    ax1.bar(labels, values, color=["#2ecc71", "#e74c3c", "#3498db"])
    ax1.set_title(f"Monthly Summary {year}-{month:02d}")
    ax1.set_ylabel("Amount")
    for bar, value in zip(ax1.patches, values):
        ax1.text(bar.get_x() + bar.get_width() / 2, bar.get_height(), f"{value:.2f}", ha="center", va="bottom")

    if breakdown:
        categories = [item[0] for item in breakdown]
        totals = [item[1] for item in breakdown]
        ax2.pie(totals, labels=categories, autopct="%1.1f%%")
        ax2.set_title("Expenses by Category")
    else:
        ax2.text(0.5, 0.5, "No expense data", ha="center", va="center")
        ax2.set_axis_off()

    fig.tight_layout()
    fig.savefig(output, dpi=120)
    plt.close(fig)
    return output


def resize_photo_image(image: PhotoImage, max_width: int = 360, max_height: int = 240) -> PhotoImage:
    # Scale the generated image to fit inside the GUI panel without overflowing the window.
    width = image.width()
    height = image.height()

    if width <= max_width and height <= max_height:
        return image

    scale_x = max(1, int(round(width / max_width)))
    scale_y = max(1, int(round(height / max_height)))
    scale = max(scale_x, scale_y)
    return image.subsample(scale, scale)


def launch_gui(db_path: Optional[Path | str] = None) -> None:
    # Open a richer Tkinter window so the tracker can be used without typing terminal commands.
    db_file = Path(db_path or DEFAULT_DB_PATH)
    init_db(db_file)

    root = Tk()
    root.title("Expense Tracker")
    root.geometry("900x620")
    root.resizable(False, False)

    style = ttk.Style(root)
    try:
        style.theme_use("clam")
    except Exception:
        pass
    style.configure("Card.TFrame", background="#f7f9fc")
    style.configure("Title.TLabel", font=("Segoe UI", 18, "bold"), foreground="#0f172a")
    style.configure("Subtitle.TLabel", font=("Segoe UI", 10), foreground="#64748b")
    style.configure("Accent.TButton", foreground="white", background="#2563eb")
    style.map("Accent.TButton", background=[("active", "#1d4ed8")])

    amount_var = StringVar(value="")
    type_var = StringVar(value="expense")
    category_var = StringVar(value="")
    description_var = StringVar(value="")
    date_var = StringVar(value=datetime.now().date().isoformat())
    status_var = StringVar(value="Ready")
    summary_var = StringVar(value="")

    def save_transaction() -> None:
        try:
            amount = float(amount_var.get())
            category = category_var.get().strip()
            if not category:
                raise ValueError("Category is required.")
            add_transaction(amount, type_var.get(), category, description_var.get(), date_var.get(), db_file)
            status_var.set("Transaction saved successfully")
            messagebox.showinfo("Saved", "Transaction saved successfully")
            amount_var.set("")
            description_var.set("")
            category_var.set("")
            refresh_categories()
            refresh_summary()
        except Exception as exc:  # pragma: no cover - GUI error handling path
            status_var.set(str(exc))
            messagebox.showerror("Error", str(exc))

    def show_monthly_summary() -> None:
        try:
            selected_date = datetime.strptime(date_var.get(), "%Y-%m-%d")
            summary = get_monthly_summary(selected_date.year, selected_date.month, db_file)
            messagebox.showinfo(
                "Monthly Summary",
                f"Income: {summary['income']:.2f}\nExpenses: {summary['expenses']:.2f}\nNet: {summary['net']:.2f}",
            )
            status_var.set("Summary displayed")
        except ValueError as exc:  # pragma: no cover - GUI error handling path
            status_var.set(str(exc))
            messagebox.showerror("Error", str(exc))

    def generate_chart() -> None:
        try:
            selected_date = datetime.strptime(date_var.get(), "%Y-%m-%d")
            output_path = plot_monthly_summary(selected_date.year, selected_date.month, db_path=db_file)
            chart_window = Toplevel(root)
            chart_window.title(f"Monthly Chart {selected_date.year}-{selected_date.month:02d}")
            chart_window.geometry("900x600")
            chart_window.transient(root)
            chart_window.grab_set()

            chart_image = PhotoImage(file=str(output_path))
            chart_image = resize_photo_image(chart_image, max_width=820, max_height=520)
            chart_label = ttk.Label(chart_window, image=chart_image)
            chart_label.pack(fill="both", expand=True, padx=12, pady=12)
            chart_label.image = chart_image

            ttk.Button(chart_window, text="Close", command=chart_window.destroy).pack(pady=(0, 12))
            status_var.set(f"Chart saved to {output_path}")
        except Exception as exc:  # pragma: no cover - GUI error handling path
            status_var.set(str(exc))
            messagebox.showerror("Error", str(exc))

    def load_demo_data() -> None:
        try:
            seed_demo_data(db_file)
            refresh_categories()
            refresh_summary()
            status_var.set("Demo data loaded")
            messagebox.showinfo("Demo data", "Sample transactions were added successfully")
        except Exception as exc:  # pragma: no cover - GUI error handling path
            status_var.set(str(exc))
            messagebox.showerror("Error", str(exc))

    def refresh_categories() -> None:
        values = [item["name"] for item in list_categories(db_file)]
        category_combo["values"] = values

    def refresh_summary() -> None:
        try:
            selected_date = datetime.strptime(date_var.get(), "%Y-%m-%d")
            summary = get_monthly_summary(selected_date.year, selected_date.month, db_file)
            summary_var.set(
                f"Income: {summary['income']:.2f}\nExpenses: {summary['expenses']:.2f}\nNet: {summary['net']:.2f}"
            )
        except ValueError:
            summary_var.set("Enter a valid date")

    root.configure(bg="#f4f7fb")

    header = ttk.Frame(root, style="Card.TFrame", padding=(18, 16))
    header.pack(fill="x", padx=16, pady=(16, 10))
    ttk.Label(header, text="Expense Tracker", style="Title.TLabel").pack(anchor="w")
    ttk.Label(header, text="Track income, expenses, and monthly results in one place.", style="Subtitle.TLabel").pack(anchor="w", pady=(4, 0))

    content = ttk.Frame(root, padding=(16, 0))
    content.pack(fill="both", expand=True)

    form_frame = ttk.LabelFrame(content, text="New transaction", padding=12)
    form_frame.grid(row=0, column=0, sticky="nsew", padx=(0, 10), pady=(0, 10))
    content.grid_columnconfigure(0, weight=1)
    content.grid_columnconfigure(1, weight=1)

    ttk.Label(form_frame, text="Amount").grid(row=0, column=0, sticky="w", pady=4)
    ttk.Entry(form_frame, textvariable=amount_var, width=24).grid(row=0, column=1, sticky="w", pady=4)

    ttk.Label(form_frame, text="Type").grid(row=1, column=0, sticky="w", pady=4)
    ttk.Combobox(form_frame, textvariable=type_var, values=["income", "expense"], state="readonly", width=22).grid(row=1, column=1, sticky="w", pady=4)

    ttk.Label(form_frame, text="Category").grid(row=2, column=0, sticky="w", pady=4)
    category_combo = ttk.Combobox(form_frame, textvariable=category_var, values=[], width=22)
    category_combo.grid(row=2, column=1, sticky="w", pady=4)

    ttk.Label(form_frame, text="Description").grid(row=3, column=0, sticky="w", pady=4)
    ttk.Entry(form_frame, textvariable=description_var, width=24).grid(row=3, column=1, sticky="w", pady=4)

    ttk.Label(form_frame, text="Date").grid(row=4, column=0, sticky="w", pady=4)
    ttk.Entry(form_frame, textvariable=date_var, width=24).grid(row=4, column=1, sticky="w", pady=4)

    button_frame = ttk.Frame(form_frame)
    button_frame.grid(row=5, column=0, columnspan=2, pady=(10, 0), sticky="w")
    ttk.Button(button_frame, text="Save", style="Accent.TButton", command=save_transaction).pack(side="left", padx=(0, 8))
    ttk.Button(button_frame, text="Summary", command=show_monthly_summary).pack(side="left", padx=4)
    ttk.Button(button_frame, text="Chart", command=generate_chart).pack(side="left", padx=4)
    ttk.Button(button_frame, text="Demo data", command=load_demo_data).pack(side="left", padx=4)

    summary_frame = ttk.LabelFrame(content, text="Monthly overview", padding=12)
    summary_frame.grid(row=0, column=1, sticky="nsew", padx=(10, 0), pady=(0, 10))
    ttk.Label(summary_frame, textvariable=summary_var, font=("Segoe UI", 12), justify="left").pack(anchor="w")
    ttk.Label(summary_frame, text="Tip: choose a date and review the month at a glance.", foreground="#64748b").pack(anchor="w", pady=(8, 0))

    chart_hint = ttk.Label(summary_frame, text="The chart will open in a separate window for better visibility.", foreground="#64748b")
    chart_hint.pack(fill="x", pady=(12, 0))

    status_bar = ttk.Frame(root, padding=(16, 8))
    status_bar.pack(fill="x")
    ttk.Label(status_bar, textvariable=status_var, foreground="#2563eb").pack(anchor="w")

    refresh_categories()
    refresh_summary()
    root.mainloop()


# Command-line interface
def build_cli() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Simple expense tracker with SQLite and Matplotlib")
    parser.add_argument("--db", dest="db_path", default=str(DEFAULT_DB_PATH), help="Path to the SQLite database file")

    subparsers = parser.add_subparsers(dest="command")

    subparsers.add_parser("init", help="Initialize the database and seed default categories")

    add_category_parser = subparsers.add_parser("category", help="Add a category")
    add_category_parser.add_argument("name")
    add_category_parser.add_argument("type", choices=["income", "expense"])

    add_transaction_parser = subparsers.add_parser("transaction", help="Register a new income or expense")
    add_transaction_parser.add_argument("amount", type=float)
    add_transaction_parser.add_argument("type", choices=["income", "expense"])
    add_transaction_parser.add_argument("category")
    add_transaction_parser.add_argument("description", nargs="?", default="")
    add_transaction_parser.add_argument("date", nargs="?", default=None)

    summary_parser = subparsers.add_parser("summary", help="Show a monthly summary")
    summary_parser.add_argument("year", type=int)
    summary_parser.add_argument("month", type=int)

    chart_parser = subparsers.add_parser("chart", help="Generate a monthly chart")
    chart_parser.add_argument("year", type=int)
    chart_parser.add_argument("month", type=int)
    chart_parser.add_argument("--output", default=None)

    subparsers.add_parser("demo", help="Load sample transactions for testing")

    parser.add_argument("--gui", action="store_true", help="Open the graphical interface")

    return parser


def main() -> None:
    # Parse the command-line arguments and dispatch the corresponding action.
    parser = build_cli()
    args = parser.parse_args()

    if args.gui or not args.command:
        launch_gui(args.db_path)
        return

    if args.command == "init":
        init_db(args.db_path)
        print(f"Database initialized at {args.db_path}")
        return

    if args.command == "demo":
        seed_demo_data(args.db_path)
        print("Demo data loaded")
        return

    if args.command == "category":
        category = add_category(args.name, args.type, args.db_path)
        print(f"Category ready: {category['name']} ({category['type']})")
        return

    if args.command == "transaction":
        transaction = add_transaction(args.amount, args.type, args.category, args.description, args.date, args.db_path)
        print(f"Saved {transaction['type']} of {transaction['amount']:.2f} in {transaction['category']}")
        return

    if args.command == "summary":
        summary = get_monthly_summary(args.year, args.month, args.db_path)
        print(f"Income: {summary['income']:.2f}")
        print(f"Expenses: {summary['expenses']:.2f}")
        print(f"Net: {summary['net']:.2f}")
        return

    if args.command == "chart":
        output_path = plot_monthly_summary(args.year, args.month, args.output, args.db_path)
        print(f"Chart saved to {output_path}")
        return

    parser.print_help()


if __name__ == "__main__":
    main()
