from flask import Flask, render_template, request, redirect, url_for, flash
from flask_sqlalchemy import SQLAlchemy
from datetime import datetime
import os

app = Flask(__name__)
# Secret key for flash messages (use a stronger key in production)
app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY', 'dev-secret-key')

# SQLite DB file placed next to the app
base_dir = os.path.abspath(os.path.dirname(__file__))
db_path = os.path.join(base_dir, 'expenses.db')
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///' + db_path
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)

# Expense model (inside this file to avoid circular import)
class Expense(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    amount = db.Column(db.Float, nullable=False)
    date = db.Column(db.DateTime, default=datetime.utcnow)
    category = db.Column(db.String(100), nullable=True)
    notes = db.Column(db.Text, nullable=True)

    def __repr__(self):
        return f'<Expense {self.title} {self.amount}>'

# create tables explicitly inside app context (avoid decorator issues)
with app.app_context():
    db.create_all()

@app.route('/')
def index():
    total = db.session.query(db.func.sum(Expense.amount)).scalar() or 0
    recent = Expense.query.order_by(Expense.date.desc()).limit(5).all()
    return render_template('index.html', total=total, recent=recent)

@app.route('/expenses')
def view_expenses():
    expenses = Expense.query.order_by(Expense.date.desc()).all()
    total = sum(e.amount for e in expenses)
    return render_template('expenses.html', expenses=expenses, total=total)

@app.route('/add', methods=['GET', 'POST'])
def add_expense():
    if request.method == 'POST':
        title = request.form.get('title', '').strip()
        amount = request.form.get('amount', '').strip()
        date_str = request.form.get('date', '').strip()
        category = request.form.get('category', '').strip()

        # basic validation
        if not title or not amount:
            flash('Title and amount are required.', 'danger')
            return redirect(url_for('add_expense'))

        try:
            amount_val = float(amount)
        except ValueError:
            flash('Amount must be a number (e.g. 12.50).', 'danger')
            return redirect(url_for('add_expense'))

        # parse date if provided, else now
        if date_str:
            try:
                date_val = datetime.strptime(date_str, '%Y-%m-%d')
            except ValueError:
                flash('Date must be YYYY-MM-DD.', 'danger')
                return redirect(url_for('add_expense'))
        else:
            date_val = datetime.utcnow()

        new_expense = Expense(title=title, amount=amount_val, date=date_val, category=category)
        db.session.add(new_expense)
        db.session.commit()
        flash('Expense added successfully.', 'success')
        return redirect(url_for('view_expenses'))

    # GET
    return render_template('add_expense.html')

@app.route('/delete/<int:expense_id>', methods=['POST'])
def delete_expense(expense_id):
    expense = Expense.query.get_or_404(expense_id)
    db.session.delete(expense)
    db.session.commit()
    flash('Expense deleted.', 'info')
    return redirect(url_for('view_expenses'))

# health check
@app.route('/health')
def health():
    return 'OK', 200

if __name__ == '__main__':
    # local dev
    app.run(host='0.0.0.0', port=5000, debug=True)

# Expose for WSGI servers
application = app
