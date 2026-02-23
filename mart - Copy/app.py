import os
from flask import Flask, session
from flask_wtf.csrf import CSRFProtect
from flask_mail import Mail
from werkzeug.security import generate_password_hash

from config import Config
from models import db, User, Cart
from routes import auth_bp, admin_bp, customer_bp

# Initialize Flask app
app = Flask(__name__)
app.config.from_object(Config)

# Initialize database
db.init_app(app)

# Initialize CSRF protection
csrf = CSRFProtect(app)

# Initialize Mail
mail = Mail(app)

# Ensure upload folder exists
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

# Register Blueprints
app.register_blueprint(auth_bp)
app.register_blueprint(admin_bp)
app.register_blueprint(customer_bp)

# Initialize database and create admin user
def init_db():
    """Initialize database and create default admin user"""
    with app.app_context():
        db.create_all()
        
        # 2. Seed Categories and Migrate Products
        from models import Category, Product
        
        # Get unique category strings from existing products
        existing_cat_strings = db.session.query(Product.category).distinct().all()
        existing_cat_strings = [c[0] for c in existing_cat_strings if c[0]]
        
        # Add default categories if empty store
        if not existing_cat_strings:
            existing_cat_strings = ['Vegetables', 'Fruits', 'Dairy', 'Spices', 'Household']
            
        for cat_name in existing_cat_strings:
            if not Category.query.filter_by(name=cat_name).first():
                new_cat = Category(name=cat_name)
                db.session.add(new_cat)
        db.session.commit()
        
        # Migrate products to use category_id
        products_to_migrate = Product.query.filter(Product.category_id == None).all()
        for p in products_to_migrate:
            if p.category:
                cat = Category.query.filter_by(name=p.category).first()
                if cat:
                    p.category_id = cat.id
        db.session.commit()

        # Check if admin user exists
        admin = User.query.filter_by(username=app.config['ADMIN_USERNAME']).first()
        if not admin:
            # Create admin user
            admin = User(
                username=app.config['ADMIN_USERNAME'],
                email='admin@mart.com',
                password_hash=generate_password_hash(app.config['ADMIN_PASSWORD']),
                role='admin',
                full_name='Administrator'
            )
            db.session.add(admin)
            db.session.commit()
            print(f"Admin user created: {app.config['ADMIN_USERNAME']}")

# Context processor to add cart count to all templates
@app.context_processor
def inject_cart_count():
    """Make cart count available in all templates"""
    cart_count = 0
    if 'user_id' in session and session.get('user_role') == 'customer':
        cart_count = Cart.query.filter_by(user_id=session['user_id']).count()
    return {'cart_count': cart_count}

if __name__ == '__main__':
    init_db()
    print("\n" + "="*50)
    print("Jay Goga Kirana Store Management System")
    print("="*50)
    print(f"Admin Username: {app.config['ADMIN_USERNAME']}")
    print(f"Admin Password: {app.config['ADMIN_PASSWORD']}")
    print("="*50 + "\n")
    app.run(debug=True, host='0.0.0.0', port=5000)
