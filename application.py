from flask import Flask, render_template, request, redirect, url_for, jsonify
import sqlite3
from datetime import datetime

app = Flask(__name__)
DB = "expenses.db"

def get_conn():
    """Return a sqlite3 connection with Row factory for dict-like rows."""
    conn = sqlite3.connect(DB)
    conn.row_factory = sqlite3.Row
    return conn

@app.route("/", methods=["GET"])
def index():
    """Dashboard: list all expenses and a total."""
    conn = get_conn()
    cur = conn.cursor()
    cur.execute(
        "SELECT id, date, category, description, amount FROM expenses "
        "ORDER BY date DESC, id DESC"
    )
    rows = cur.fetchall()

    cur.execute("SELECT COALESCE(SUM(amount), 0) FROM expenses")
    total = cur.fetchone()[0]

    conn.close()
    expenses = [dict(r) for r in rows]
    return render_template("index.html", expenses=expenses, total=total)


# Keep view_expenses as a separate endpoint (not nested).
# For now it redirects to index (dashboard). If you want a separate page,
# replace redirect(url_for("index")) with rendering a dedicated template.
@app.route("/view_expenses", methods=["GET"], endpoint="view_expenses")
def view_expenses():
    """Show all expenses on a separate page."""
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("SELECT id, date, category, description, amount FROM expenses ORDER BY date DESC, id DESC")
    rows = cur.fetchall()
    conn.close()

    expenses = [dict(r) for r in rows]
    return render_template("view_expenses.html", expenses=expenses)


@app.route("/add_expense", methods=["POST"])
def add_expense():
    """
    Accepts form-encoded or JSON data:
      - date (YYYY-MM-DD) — optional (defaults to today)
      - category (string) — required
      - description (string) — optional
      - amount (number) — required
    """
    data = request.get_json() if request.is_json else request.form
    date_val = (data.get("date") or "").strip() or datetime.today().strftime("%Y-%m-%d")
    category = (data.get("category") or "").strip()
    description = (data.get("description") or "").strip()
    amount_raw = (data.get("amount") or "").strip()

    if not category:
        return jsonify({"status": "error", "message": "category required"}), 400

    try:
        amount = float(amount_raw)
    except Exception:
        return jsonify({"status": "error", "message": "invalid amount"}), 400

    conn = get_conn()
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO expenses (date, category, description, amount) VALUES (?, ?, ?, ?)",
        (date_val, category, description, amount)
    )
    conn.commit()
    last_id = cur.lastrowid
    conn.close()

    # If called from a form submit, redirect back to index
    if not request.is_json:
        return redirect(url_for("index"))

    return jsonify({"status": "ok", "id": last_id}), 201


@app.route("/api/expenses", methods=["GET"])
def api_list_expenses():
    """Return JSON list of expenses."""
    conn = get_conn()
    cur = conn.cursor()
    cur.execute(
        "SELECT id, date, category, description, amount FROM expenses "
        "ORDER BY date DESC, id DESC"
    )
    rows = cur.fetchall()
    conn.close()
    return jsonify([dict(r) for r in rows])


@app.route("/delete/<int:expense_id>", methods=["GET", "POST"])
def delete_expense(expense_id):
    """Delete an expense by id (GET for quick dev testing; POST recommended for production)."""
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("DELETE FROM expenses WHERE id = ?", (expense_id,))
    conn.commit()
    conn.close()
    return redirect(url_for("index"))


if __name__ == "__main__":
    # Debug True for development only
    app.run(debug=True, host="127.0.0.1", port=5000)


