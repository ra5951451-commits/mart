from flask import render_template, request, redirect, url_for, flash, session
from werkzeug.security import generate_password_hash, check_password_hash
from models import db, User
from . import auth_bp

@auth_bp.route('/admin/login', methods=['GET', 'POST'])
def login():
    """Admin login page"""
    if 'user_id' in session:
        if session.get('user_role') == 'admin':
            return redirect(url_for('admin.dashboard'))
        else:
            flash('You are logged in as a customer. Please logout to access admin login.', 'warning')
            return redirect(url_for('customer.shop'))
            
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        
        user = User.query.filter_by(username=username).first()
        
        if user and check_password_hash(user.password_hash, password):
            if user.role != 'admin':
                flash('Admin access only. Please use customer login.', 'warning')
                return redirect(url_for('auth.customer_login'))
            
            session['user_id'] = user.id
            session['username'] = user.username
            session['user_role'] = user.role
            flash('Login successful!', 'success')
            return redirect(url_for('admin.dashboard'))
        else:
            flash('Invalid username or password.', 'danger')
    
    return render_template('admin/login.html')

@auth_bp.route('/logout')
def logout():
    """Logout user"""
    session.clear()
    flash('You have been logged out.', 'info')
    return redirect(url_for('auth.customer_login'))

@auth_bp.route('/register', methods=['GET', 'POST'])
def customer_register():
    """Customer registration page"""
    if request.method == 'POST':
        try:
            username = request.form.get('username')
            email = request.form.get('email')
            password = request.form.get('password')
            confirm_password = request.form.get('confirm_password')
            full_name = request.form.get('full_name')
            phone = request.form.get('phone')
            address = request.form.get('address')
            
            if not username or not email or not password:
                flash('Username, email, and password are required.', 'danger')
                return redirect(url_for('auth.customer_register'))
            
            if password != confirm_password:
                flash('Passwords do not match.', 'danger')
                return redirect(url_for('auth.customer_register'))
            
            if len(password) < 6:
                flash('Password must be at least 6 characters long.', 'danger')
                return redirect(url_for('auth.customer_register'))
            
            existing_user = User.query.filter(
                (User.username == username) | (User.email == email)
            ).first()
            
            if existing_user:
                if existing_user.username == username:
                    flash('Username already exists. Please choose another.', 'danger')
                else:
                    flash('Email already registered. Please use another email.', 'danger')
                return redirect(url_for('auth.customer_register'))
            
            new_user = User(
                username=username,
                email=email,
                password_hash=generate_password_hash(password),
                role='customer',
                full_name=full_name,
                phone=phone,
                address=address
            )
            
            db.session.add(new_user)
            db.session.commit()
            flash('Registration successful! Please login.', 'success')
            return redirect(url_for('auth.customer_login'))
        except Exception as e:
            db.session.rollback()
            flash(f'Error during registration: {str(e)}', 'danger')
    
    return render_template('customer/customer_register.html')

@auth_bp.route('/login', methods=['GET', 'POST'])
def customer_login():
    """Customer login page"""
    if 'user_id' in session:
        if session.get('user_role') == 'customer':
            return redirect(url_for('customer.shop'))
        else:
            flash('You are logged in as an admin. Please logout to access customer login.', 'warning')
            return redirect(url_for('admin.dashboard'))
            
    if request.method == 'POST':
        email = request.form.get('email')
        password = request.form.get('password')
        
        user = User.query.filter_by(email=email).first()
        
        if user and check_password_hash(user.password_hash, password):
            if user.role != 'customer':
                flash('Please use admin login for administrator access.', 'warning')
                return redirect(url_for('auth.login'))
            
            session['user_id'] = user.id
            session['username'] = user.username
            session['user_role'] = user.role
            session['user_email'] = user.email
            flash(f'Welcome back, {user.full_name or user.username}!', 'success')
            return redirect(url_for('customer.shop'))
        else:
            flash('Invalid email or password.', 'danger')
    
    return render_template('customer/customer_login.html')
