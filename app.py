import os
from flask import Flask, render_template, request, redirect, url_for, session, flash
from datetime import timedelta
from models import db, User, create_user, get_user_by_email, add_transaction, get_transactions, get_user_name
from werkzeug.middleware.proxy_fix import ProxyFix

app = Flask(__name__, static_folder="static", template_folder="templates")

# Use env var for secret key, fallback to safe default for dev
app.secret_key = os.environ.get("FLASK_SECRET_KEY", "dev-super-secret-key-change-me")

# ===================== Config =====================
basedir = os.path.abspath(os.path.dirname(__file__))
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///' + os.path.join(basedir, 'bank_account.db')
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['PERMANENT_SESSION_LIFETIME'] = timedelta(minutes=30)

db.init_app(app)

# Fix for some deployment setups (optional)
app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_host=1)

with app.app_context():
    db.create_all()

# ===================== Helpers =====================
def current_user():
    user_id = session.get('user_id')
    if not user_id:
        return None
    return db.session.get(User, user_id)

# ===================== Routes =====================
@app.route('/')
def home():
    return render_template('home.html')

@app.route('/account_details')
def account_details():
    user = current_user()
    if not user:
        flash("Please login first.", "warning")
        return redirect(url_for('login'))
    return render_template('account_details.html', user=user)

@app.route('/signup', methods=['GET', 'POST'])
def signup():
    if request.method == 'POST':
        name = request.form['name'].strip()
        email = request.form['email'].strip()
        password = request.form['password']
        success, message = create_user(name, email, password)
        flash(message, "success" if success else "danger")
        if success:
            return redirect(url_for('login'))
    return render_template('signup.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form['email'].strip()
        password = request.form['password']
        user = get_user_by_email(email)
        if user and user.check_password(password):
            session.permanent = True
            session['user_id'] = user.id
            session['name'] = user.name
            flash(f"👋 Welcome {user.name}!", "success")
            return redirect(url_for('dashboard'))
        flash("❌ Invalid email or password.", "danger")
    return render_template('login.html')

@app.route('/dashboard')
def dashboard():
    user = current_user()
    if not user:
        flash("Please login first.", "warning")
        return redirect(url_for('login'))
    return render_template('dashboard.html', balance=f"{user.balance:,.2f}")

@app.route('/deposit', methods=['GET', 'POST'])
def deposit():
    user = current_user()
    if not user:
        flash("Please login first.", "warning")
        return redirect(url_for('login'))

    if request.method == 'POST':
        try:
            amount = float(request.form['amount'])
        except (ValueError, TypeError):
            flash("❌ Enter a valid number.", "danger")
            return redirect(url_for('deposit'))
        if amount <= 0:
            flash("❌ Amount must be positive.", "danger")
            return redirect(url_for('deposit'))

        user.balance += amount
        db.session.commit()
        add_transaction(user.id, f"Deposited ₹{amount:,.2f} 💵")
        flash(f"✅ ₹{amount:,.2f} Deposited Successfully.", "success")
        return redirect(url_for('dashboard'))

    return render_template('deposit.html', balance=f"{user.balance:,.2f}")

@app.route('/withdraw', methods=['GET', 'POST'])
def withdraw():
    user = current_user()
    if not user:
        flash("Please login first.", "warning")
        return redirect(url_for('login'))

    if request.method == 'POST':
        try:
            amount = float(request.form['amount'])
        except (ValueError, TypeError):
            flash("❌ Enter a valid number.", "danger")
            return redirect(url_for('withdraw'))
        if amount <= 0:
            flash("❌ Amount must be positive.", "danger")
            return redirect(url_for('withdraw'))
        if user.balance < amount:
            flash("⚠️ Insufficient balance.", "danger")
            return redirect(url_for('withdraw'))

        user.balance -= amount
        db.session.commit()
        add_transaction(user.id, f"Withdrawn ₹{amount:,.2f} 💸")
        flash(f"✅ ₹{amount:,.2f} Withdrawn Successfully.", "success")
        return redirect(url_for('dashboard'))

    return render_template('withdraw.html', balance=f"{user.balance:,.2f}")

@app.route('/transfer', methods=['GET', 'POST'])
def transfer():
    user = current_user()
    if not user:
        flash("Please login first.", "warning")
        return redirect(url_for('login'))

    if request.method == 'POST':
        receiver_email = request.form['email'].strip()
        try:
            amount = float(request.form['amount'])
        except (ValueError, TypeError):
            flash("❌ Enter a valid number.", "danger")
            return redirect(url_for('transfer'))

        receiver = get_user_by_email(receiver_email)
        if receiver == user.email:
            flash("❌ Cannot transfer to self.", "danger")
            return redirect(url_for('transfer'))    
        if not receiver:
            flash("⚠️ Receiver not found.", "danger")
            return redirect(url_for('transfer'))
        if amount <= 0:
            flash("❌ Amount must be positive.", "danger")
            return redirect(url_for('transfer'))
        if user.balance < amount:
            flash("⚠️ Insufficient balance.", "danger")
            return redirect(url_for('transfer'))

        user.balance -= amount
        receiver.balance += amount
        db.session.commit()
        add_transaction(user.id, f"Transferred ₹{amount:,.2f} to {receiver.name} 🔄")
        add_transaction(receiver.id, f"Received ₹{amount:,.2f} from {user.name} 🔄")
        flash(f"✅ ₹{amount:,.2f} transferred to {receiver.name}.", "success")
        return redirect(url_for('dashboard'))

    return render_template('transfer.html', balance=f"{user.balance:,.2f}")

@app.route('/transactions')
def transactions():
    user = current_user()
    if not user:
        flash("Please login first.", "warning")
        return redirect(url_for('login'))

    txns = get_transactions(user.id)
    return render_template('transactions.html', transactions=txns)

@app.route('/paybill', methods=['GET', 'POST'])
def paybill():
    user = current_user()
    if not user:
        flash("Please login first.", "warning")
        return redirect(url_for('login'))

    if request.method == 'POST':
        biller = request.form['biller'].strip()
        try:
            amount = float(request.form['amount'])
        except (ValueError, TypeError):
            flash("❌ Enter a valid number.", "danger")
            return redirect(url_for('paybill'))
        receiver_biller = get_user_name(biller)
        if not receiver_biller:
            flash("⚠️ Biller not found.", "danger")
            return redirect(url_for('paybill'))
        if receiver_biller == user.name:
            flash("❌ Cannot pay bill to self.", "danger")
            return redirect(url_for('paybill'))
        if amount <= 0:
            flash("❌ Amount must be positive.", "danger")
            return redirect(url_for('paybill'))
        if user.balance < amount:
            flash("⚠️ Insufficient balance.", "danger")
            return redirect(url_for('paybill'))

        user.balance -= amount
        db.session.commit()
        add_transaction(user.id, f"Paid ₹{amount:,.2f} to {biller} 🧾")
        flash(f"✅ ₹{amount:,.2f} paid to {biller}.", "success")
        return redirect(url_for('dashboard'))

    return render_template('paybill.html', balance=f"{user.balance:,.2f}")   

@app.route('/profile', methods=['GET'])
def profile():
    user = current_user()
    if not user:
        flash("Please login first.", "warning")
        return redirect(url_for('login'))
    return render_template('profile.html', user=user)

@app.route('/settings', methods=['GET', 'POST'])
def settings():
    user = current_user()
    if not user:
        flash("Please login first.", "warning")
        return redirect(url_for('login'))

    if request.method == 'POST':
        user.name = request.form['name'].strip().upper()
        user.address = request.form.get('address', '').strip()
        user.phone = request.form.get('phone', '').strip()

        new_password = request.form.get('password')
        if new_password:
            user.password = new_password  # setter hashes it

        db.session.commit()
        flash("✅ Profile updated successfully.", "success")
        return redirect(url_for('profile'))

    return render_template('settings.html', user=user)

@app.route('/support', methods=['GET'])
def support():
    user = current_user()
    if not user:
        flash("Please login first.", "warning")
        return redirect(url_for('login'))
    return render_template('support.html', user=user)

@app.route('/logout')
def logout():
    session.clear()
    flash("👋 Logged out successfully.", "info")
    return redirect(url_for('home'))

# ===================== Run App =====================
app.run(debug=True)
