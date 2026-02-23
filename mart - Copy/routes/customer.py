from flask import render_template, request, redirect, url_for, flash, session, current_app
from models import db, Product, Cart, Order, OrderItem, User, Category, Sale, Review
from . import customer_bp
from .decorators import customer_required

@customer_bp.route('/')
def index():
    """Landing page"""
    return render_template('landing.html')

@customer_bp.route('/shop')
def shop():
    """Customer shop page with products"""
    search = request.args.get('search', '')
    category = request.args.get('category', '')
    sort_by = request.args.get('sort', '')
    
    query = Product.query
    if search:
        query = query.filter(Product.name.like(f'%{search}%'))
    if category:
        query = query.join(Product.category_rel).filter(Category.name == category)
    
    if sort_by == 'price_low':
        query = query.order_by(Product.selling_price.asc())
    elif sort_by == 'price_high':
        query = query.order_by(Product.selling_price.desc())
    elif sort_by == 'latest':
        query = query.order_by(Product.created_at.desc())
    else:
        query = query.order_by(Product.name.asc())
    
    products = query.all()
    categories = Category.query.order_by(Category.name).all()
    
    return render_template('customer/shop.html', 
                         products=products,
                         categories=categories,
                         search=search,
                         selected_category=category,
                         sort_by=sort_by)

@customer_bp.route('/product/<int:product_id>')
def product_detail(product_id):
    """Product detail page"""
    product = Product.query.get_or_404(product_id)
    return render_template('customer/product_detail.html', product=product)

@customer_bp.route('/cart/add/<int:product_id>', methods=['POST'])
@customer_required
def add_to_cart(product_id):
    """Add product to cart"""
    try:
        quantity = int(request.form.get('quantity', 1))
        if quantity <= 0:
            flash('Invalid quantity.', 'danger')
            return redirect(url_for('customer.product_detail', product_id=product_id))
        
        product = Product.query.get_or_404(product_id)
        if product.stock_quantity < quantity:
            flash(f'Only {product.stock_quantity} units available.', 'danger')
            return redirect(url_for('customer.product_detail', product_id=product_id))
        
        cart_item = Cart.query.filter_by(
            user_id=session['user_id'],
            product_id=product_id
        ).first()
        
        if cart_item:
            new_quantity = cart_item.quantity + quantity
            if new_quantity > product.stock_quantity:
                flash(f'Cannot add more. Only {product.stock_quantity} units available.', 'danger')
                return redirect(url_for('customer.product_detail', product_id=product_id))
            cart_item.quantity = new_quantity
        else:
            cart_item = Cart(
                user_id=session['user_id'],
                product_id=product_id,
                quantity=quantity
            )
            db.session.add(cart_item)
        
        db.session.commit()
        flash(f'{product.name} added to cart!', 'success')
    except Exception as e:
        db.session.rollback()
        flash(f'Error adding to cart: {str(e)}', 'danger')
    
    return redirect(url_for('customer.view_cart'))

@customer_bp.route('/cart')
@customer_required
def view_cart():
    """View shopping cart"""
    cart_items = Cart.query.filter_by(user_id=session['user_id']).all()
    total = sum(item.subtotal for item in cart_items)
    return render_template('customer/cart.html', cart_items=cart_items, total=total)

@customer_bp.route('/cart/update/<int:cart_id>', methods=['POST'])
@customer_required
def update_cart(cart_id):
    """Update cart item quantity"""
    try:
        quantity = int(request.form.get('quantity', 1))
        cart_item = Cart.query.get_or_404(cart_id)
        if cart_item.user_id != session['user_id']:
            flash('Unauthorized access.', 'danger')
            return redirect(url_for('customer.view_cart'))
        
        if quantity <= 0:
            db.session.delete(cart_item)
            db.session.commit()
            flash('Item removed from cart.', 'info')
            return redirect(url_for('customer.view_cart'))
        
        if quantity > cart_item.product.stock_quantity:
            flash(f'Only {cart_item.product.stock_quantity} units available.', 'danger')
            return redirect(url_for('customer.view_cart'))
        
        cart_item.quantity = quantity
        db.session.commit()
        flash('Cart updated.', 'success')
    except Exception as e:
        db.session.rollback()
        flash(f'Error updating cart: {str(e)}', 'danger')
    return redirect(url_for('customer.view_cart'))

@customer_bp.route('/cart/remove/<int:cart_id>', methods=['POST'])
@customer_required
def remove_from_cart(cart_id):
    """Remove item from cart"""
    try:
        cart_item = Cart.query.get_or_404(cart_id)
        if cart_item.user_id != session['user_id']:
            flash('Unauthorized access.', 'danger')
            return redirect(url_for('customer.view_cart'))
        
        product_name = cart_item.product.name if cart_item.product else 'Item'
        db.session.delete(cart_item)
        db.session.commit()
        flash(f'{product_name} removed from cart.', 'info')
    except Exception as e:
        db.session.rollback()
        flash(f'Error removing item: {str(e)}', 'danger')
    return redirect(url_for('customer.view_cart'))

@customer_bp.route('/checkout', methods=['GET', 'POST'])
@customer_required
def checkout():
    """Checkout page"""
    if request.method == 'POST':
        try:
            cart_items = Cart.query.filter_by(user_id=session['user_id']).all()
            if not cart_items:
                flash('Your cart is empty.', 'warning')
                return redirect(url_for('customer.shop'))
            
            for item in cart_items:
                if item.quantity > item.product.stock_quantity:
                    flash(f'Insufficient stock for {item.product.name}. Only {item.product.stock_quantity} available.', 'danger')
                    return redirect(url_for('customer.view_cart'))
            
            shipping_address = request.form.get('shipping_address')
            payment_method = request.form.get('payment_method', 'COD')

            if not shipping_address or len(shipping_address.strip()) < 15:
                flash('Please enter a complete shipping address (minimum 15 characters).', 'danger')
                return redirect(url_for('customer.checkout'))
            
            total_amount = sum(item.subtotal for item in cart_items)
            order = Order(
                user_id=session['user_id'],
                total_amount=total_amount,
                payment_method=payment_method,
                payment_status='Pending',
                order_status='Pending',
                shipping_address=shipping_address
            )
            db.session.add(order)
            db.session.flush()
            
            for item in cart_items:
                rows_affected = Product.query.filter(
                    Product.id == item.product_id,
                    Product.stock_quantity >= item.quantity
                ).update({
                    Product.stock_quantity: Product.stock_quantity - item.quantity
                }, synchronize_session=False)

                if rows_affected == 0:
                    db.session.rollback()
                    flash(f'Insufficient stock for {item.product.name} during processing.', 'danger')
                    return redirect(url_for('customer.view_cart'))

                profit = (item.product.selling_price - item.product.cost_price) * item.quantity
                order_item = OrderItem(
                    order_id=order.id,
                    product_id=item.product_id,
                    quantity=item.quantity,
                    price=item.product.selling_price,
                    profit=profit
                )
                db.session.add(order_item)
            
            for item in cart_items:
                db.session.delete(item)
            
            db.session.commit()
            
            # Simplified flow: Digital payments go to a processing page
            if payment_method in ['UPI', 'CARD']:
                return redirect(url_for('customer.process_payment', order_id=order.id))
            
            # COD Flow: Send order confirmation email immediately
            try:
                from flask_mail import Message
                from app import mail
                user = User.query.get(session['user_id'])
                msg = Message(
                    f"Order Confirmation - #{order.id} | Jay Goga Kirana Store",
                    recipients=[user.email]
                )
                msg.html = render_template('emails/order_confirmation.html', order=order, user=user)
                mail.send(msg)
            except Exception as e:
                print(f"Error sending email: {str(e)}")
            
            flash(f'Order placed successfully! Order ID: #{order.id}', 'success')
            return redirect(url_for('customer.order_confirmation', order_id=order.id))
        except Exception as e:
            db.session.rollback()
            flash(f'Error placing order: {str(e)}', 'danger')
            return redirect(url_for('customer.checkout'))
    
    cart_items = Cart.query.filter_by(user_id=session['user_id']).all()
    if not cart_items:
        flash('Your cart is empty.', 'warning')
        return redirect(url_for('customer.shop'))
    
    total = sum(item.subtotal for item in cart_items)
    user = User.query.get(session['user_id'])
    return render_template('customer/checkout.html', cart_items=cart_items, total=total, user=user)

@customer_bp.route('/order/confirmation/<int:order_id>')
@customer_required
def order_confirmation(order_id):
    """Order confirmation page"""
    order = Order.query.get_or_404(order_id)
    if order.user_id != session['user_id']:
        flash('Unauthorized access.', 'danger')
        return redirect(url_for('customer.shop'))
    return render_template('customer/order_confirmation.html', order=order)

@customer_bp.route('/orders')
@customer_required
def my_orders():
    """Customer order history"""
    orders = Order.query.filter_by(user_id=session['user_id']).order_by(Order.created_at.desc()).all()
    return render_template('customer/orders.html', orders=orders)

@customer_bp.route('/orders/<int:order_id>')
@customer_required
def order_detail(order_id):
    """Order detail page"""
    order = Order.query.get_or_404(order_id)
    if order.user_id != session['user_id']:
        flash('Unauthorized access.', 'danger')
        return redirect(url_for('customer.my_orders'))
    return render_template('customer/order_detail.html', order=order)

@customer_bp.route('/payment/process/<int:order_id>')
@customer_required
def process_payment(order_id):
    """Simulated payment processing page"""
    order = Order.query.get_or_404(order_id)
    if order.user_id != session['user_id']:
        flash('Unauthorized access.', 'danger')
        return redirect(url_for('customer.shop'))
    
    return render_template('customer/payment_processing.html', order=order)

@customer_bp.route('/payment/success/<int:order_id>')
@customer_required
def payment_success(order_id):
    """Update order after successful simulated payment"""
    order = Order.query.get_or_404(order_id)
    if order.user_id != session['user_id']:
        return redirect(url_for('customer.shop'))
    
    order.payment_status = 'Paid'
    db.session.commit()
    
    # Send order confirmation email
    if current_app.config.get('MAIL_USERNAME'):
        try:
            from flask_mail import Message
            from app import mail
            user = User.query.get(session['user_id'])
            msg = Message(
                f"Order Confirmation - #{order.id} | Jay Goga Kirana Store",
                recipients=[user.email]
            )
            msg.html = render_template('emails/order_confirmation.html', order=order, user=user)
            mail.send(msg)
        except Exception as e:
            print(f"Error sending email: {str(e)}")
    else:
        print("Skipping email: MAIL_USERNAME not configured.")
        
    flash('Payment successful! Your order has been placed.', 'success')
    return redirect(url_for('customer.order_confirmation', order_id=order.id))

@customer_bp.route('/profile')
@customer_required
def profile():
    """View customer profile"""
    user = User.query.get(session['user_id'])
    # Get recent orders
    recent_orders = Order.query.filter_by(user_id=user.id).order_by(Order.created_at.desc()).limit(5).all()
    return render_template('customer/profile.html', user=user, recent_orders=recent_orders)

@customer_bp.route('/profile/edit', methods=['GET', 'POST'])
@customer_required
def edit_profile():
    """Edit customer profile"""
    user = User.query.get(session['user_id'])
    
    if request.method == 'POST':
        full_name = request.form.get('full_name')
        email = request.form.get('email')
        phone = request.form.get('phone')
        address = request.form.get('address')
        
        # Validation
        if not full_name:
            flash('Full name is required.', 'danger')
            return render_template('customer/edit_profile.html', user=user)
        
        # Check if email is already taken by another user
        if email:
            existing_user = User.query.filter(User.email == email, User.id != user.id).first()
            if existing_user:
                flash('Email address is already in use.', 'danger')
                return render_template('customer/edit_profile.html', user=user)
        
        user.full_name = full_name
        user.email = email
        user.phone = phone
        user.address = address
        
        try:
            db.session.commit()
            flash('Profile updated successfully!', 'success')
            return redirect(url_for('customer.profile'))
        except Exception as e:
            db.session.rollback()
            flash(f'Error updating profile: {str(e)}', 'danger')
            
    return render_template('customer/edit_profile.html', user=user)

@customer_bp.route('/product/<int:product_id>/review', methods=['POST'])
@customer_required
def submit_review(product_id):
    """Submit a product review"""
    product = Product.query.get_or_404(product_id)
    
    rating = request.form.get('rating', type=int)
    comment = request.form.get('comment', '')
    
    if not rating or rating < 1 or rating > 5:
        flash('Please provide a valid rating (1-5).', 'danger')
        return redirect(url_for('customer.product_detail', product_id=product_id))
    
    # Check if user already reviewed this product
    existing_review = Review.query.filter_by(
        user_id=session['user_id'],
        product_id=product_id
    ).first()
    
    if existing_review:
        existing_review.rating = rating
        existing_review.comment = comment
        flash('Your review has been updated!', 'success')
    else:
        review = Review(
            user_id=session['user_id'],
            product_id=product_id,
            rating=rating,
            comment=comment
        )
        db.session.add(review)
        flash('Thank you for your review!', 'success')
    
    try:
        db.session.commit()
    except Exception as e:
        db.session.rollback()
        flash(f'Error submitting review: {str(e)}', 'danger')
    
    return redirect(url_for('customer.product_detail', product_id=product_id))
