import os
from datetime import datetime, timedelta
from flask import render_template, request, redirect, url_for, flash, current_app, jsonify, make_response, Response
from werkzeug.utils import secure_filename
from models import db, Product, Sale, Order, Category
from utils import (
    get_sales_stats, 
    get_monthly_comparison, 
    get_yearly_comparison,
    get_chart_data,
    get_stock_stats,
    allowed_file
)
from . import admin_bp
from .decorators import admin_required

@admin_bp.route('/dashboard')
@admin_required
def dashboard():
    """Analytics dashboard"""
    stats_1_day = get_sales_stats(1)
    stats_7_days = get_sales_stats(7)
    stats_30_days = get_sales_stats(30)
    monthly_comparison = get_monthly_comparison()
    yearly_comparison = get_yearly_comparison()
    chart_data = get_chart_data(30)
    stock_stats = get_stock_stats()
    
    all_orders = Order.query.all()
    total_orders = len(all_orders)
    total_order_revenue = sum(order.total_amount for order in all_orders)
    total_order_profit = sum(order.total_profit for order in all_orders)
    pending_orders = sum(1 for order in all_orders if order.order_status == 'Pending')
    
    return render_template(
        'admin/dashboard.html',
        stats_1_day=stats_1_day,
        stats_7_days=stats_7_days,
        stats_30_days=stats_30_days,
        monthly_comparison=monthly_comparison,
        yearly_comparison=yearly_comparison,
        chart_data=chart_data,
        stock_stats=stock_stats,
        total_orders=total_orders,
        total_order_revenue=total_order_revenue,
        total_order_profit=total_order_profit,
        pending_orders=pending_orders
    )

@admin_bp.route('/products')
@admin_required
def products():
    """Product management page"""
    products = Product.query.order_by(Product.created_at.desc()).all()
    return render_template('admin/products.html', products=products)

@admin_bp.route('/products/add', methods=['GET', 'POST'])
@admin_required
def add_product():
    """Add new product"""
    if request.method == 'POST':
        name = request.form.get('name')
        category_id = request.form.get('category_id')
        
        if not name or name.strip() == '':
            flash('Product name is required.', 'danger')
            return redirect(url_for('admin.add_product'))
        
        try:
            cost_price = float(request.form.get('cost_price') or 0)
            selling_price = float(request.form.get('selling_price') or 0)
            stock_quantity = int(request.form.get('stock_quantity') or 0)
            category_id = int(category_id) if category_id else None
        except ValueError:
            flash('Invalid inputs. Please check your data.', 'danger')
            return redirect(url_for('admin.add_product'))
        
        image_path = None
        if 'image' in request.files:
            file = request.files['image']
            if file and file.filename and allowed_file(file.filename, current_app.config['ALLOWED_EXTENSIONS']):
                filename = secure_filename(file.filename)
                filename = f"{datetime.now().timestamp()}_{filename}"
                filepath = os.path.join(current_app.config['UPLOAD_FOLDER'], filename)
                file.save(filepath)
                image_path = f"uploads/{filename}"
        
        product = Product(
            name=name,
            category_id=category_id,
            cost_price=cost_price,
            selling_price=selling_price,
            stock_quantity=stock_quantity,
            image_path=image_path
        )
        
        try:
            db.session.add(product)
            db.session.commit()
            flash(f'Product "{name}" added successfully!', 'success')
        except Exception as e:
            db.session.rollback()
            flash(f'Error adding product: {str(e)}', 'danger')
        
        return redirect(url_for('admin.products'))
    
    categories = Category.query.order_by(Category.name).all()
    return render_template('admin/add_product.html', categories=categories)

@admin_bp.route('/products/edit/<int:product_id>', methods=['GET', 'POST'])
@admin_required
def edit_product(product_id):
    """Edit product"""
    product = Product.query.get_or_404(product_id)
    
    if request.method == 'POST':
        product.name = request.form.get('name')
        category_id = request.form.get('category_id')
        
        if not product.name or product.name.strip() == '':
            flash('Product name is required.', 'danger')
            return redirect(url_for('admin.edit_product', product_id=product_id))
        
        try:
            product.cost_price = float(request.form.get('cost_price') or 0)
            product.selling_price = float(request.form.get('selling_price') or 0)
            product.stock_quantity = int(request.form.get('stock_quantity') or 0)
            product.category_id = int(category_id) if category_id else None
        except ValueError:
            flash('Invalid inputs. Please check your data.', 'danger')
            return redirect(url_for('admin.edit_product', product_id=product_id))
        
        if 'image' in request.files:
            file = request.files['image']
            if file and file.filename and allowed_file(file.filename, current_app.config['ALLOWED_EXTENSIONS']):
                if product.image_path:
                    old_image_path = os.path.join('static', product.image_path)
                    if os.path.exists(old_image_path):
                        try:
                            os.remove(old_image_path)
                        except OSError:
                            pass
                
                filename = secure_filename(file.filename)
                filename = f"{datetime.now().timestamp()}_{filename}"
                filepath = os.path.join(current_app.config['UPLOAD_FOLDER'], filename)
                file.save(filepath)
                product.image_path = f"uploads/{filename}"
        
        try:
            db.session.commit()
            flash(f'Product "{product.name}" updated successfully!', 'success')
        except Exception as e:
            db.session.rollback()
            flash(f'Error updating product: {str(e)}', 'danger')
        
        return redirect(url_for('admin.products'))
    
    categories = Category.query.order_by(Category.name).all()
    return render_template('admin/edit_product.html', product=product, categories=categories)

@admin_bp.route('/products/delete/<int:product_id>', methods=['POST'])
@admin_required
def delete_product(product_id):
    """Delete product"""
    product = Product.query.get_or_404(product_id)
    name = product.name
    
    if product.image_path:
        image_full_path = os.path.join('static', product.image_path)
        if os.path.exists(image_full_path):
            os.remove(image_full_path)
    
    db.session.delete(product)
    db.session.commit()
    
    flash(f'Product "{name}" deleted successfully!', 'success')
    return redirect(url_for('admin.products'))

@admin_bp.route('/sales', methods=['GET', 'POST'])
@admin_required
def sales():
    """Sales entry page"""
    if request.method == 'POST':
        try:
            product_id = int(request.form.get('product_id'))
            quantity = int(request.form.get('quantity'))
        except (ValueError, TypeError):
            flash('Invalid product or quantity selection.', 'danger')
            return redirect(url_for('admin.sales'))
        
        if quantity <= 0:
            flash('Quantity must be greater than zero.', 'danger')
            return redirect(url_for('admin.sales'))
        
        product = Product.query.get_or_404(product_id)
        
        if product.stock_quantity < quantity:
            flash(f'Insufficient stock! Only {product.stock_quantity} units available.', 'danger')
            return redirect(url_for('admin.sales'))
        
        total_price = product.selling_price * quantity
        profit = (product.selling_price - product.cost_price) * quantity
        
        sale = Sale(
            product_id=product_id,
            quantity=quantity,
            total_price=total_price,
            profit=profit
        )
        
        product.stock_quantity -= quantity
        
        try:
            db.session.add(sale)
            db.session.commit()
            flash(f'Sale recorded! Profit: ₹{profit:.2f}', 'success')
            return redirect(url_for('admin.view_bill', sale_id=sale.id, print=1))
        except Exception as e:
            db.session.rollback()
            flash(f'Error recording sale: {str(e)}', 'danger')
        
        return redirect(url_for('admin.sales'))
    
    products = Product.query.filter(Product.stock_quantity > 0).order_by(Product.name).all()
    return render_template('admin/sales.html', products=products)

@admin_bp.route('/sales/history')
@admin_required
def sales_history():
    """Sales history page"""
    sales = Sale.query.order_by(Sale.sale_date.desc()).limit(100).all()
    return render_template('admin/sales_history.html', sales=sales)

@admin_bp.route('/sales/export')
@admin_required
def export_sales():
    """Export sales data as CSV or PDF"""
    from utils import generate_sales_csv, generate_sales_pdf
    
    start_date_str = request.args.get('start_date')
    end_date_str = request.args.get('end_date')
    export_format = request.args.get('format', 'csv')
    
    query = Sale.query
    
    if start_date_str:
        try:
            start_date = datetime.strptime(start_date_str, '%Y-%m-%d')
            query = query.filter(Sale.sale_date >= start_date)
        except ValueError:
            flash('Invalid start date format.', 'danger')
            return redirect(url_for('admin.sales_history'))
    
    if end_date_str:
        try:
            # Include the full end day
            end_date = datetime.strptime(end_date_str, '%Y-%m-%d') + timedelta(days=1)
            query = query.filter(Sale.sale_date < end_date)
        except ValueError:
            flash('Invalid end date format.', 'danger')
            return redirect(url_for('admin.sales_history'))
        
    sales = query.order_by(Sale.sale_date.desc()).all()
    
    if not sales:
        flash('No sales records found for the selected period.', 'info')
        return redirect(url_for('admin.sales_history'))
        
    filename_prefix = f"sales_report_{datetime.now().strftime('%Y%m%d')}"
    
    if export_format == 'csv':
        csv_data = generate_sales_csv(sales)
        return Response(
            csv_data,
            mimetype="text/csv",
            headers={"Content-disposition": f"attachment; filename={filename_prefix}.csv"}
        )
    elif export_format == 'pdf':
        pdf_data = generate_sales_pdf(sales, start_date_str, end_date_str)
        response = make_response(pdf_data)
        response.headers['Content-Type'] = 'application/pdf'
        response.headers['Content-Disposition'] = f'attachment; filename={filename_prefix}.pdf'
        return response
        
    return redirect(url_for('admin.sales_history'))

@admin_bp.route('/sales/bill/<int:sale_id>')
@admin_required
def view_bill(sale_id):
    """Printable bill for a sale"""
    sale = Sale.query.get_or_404(sale_id)
    return render_template('admin/bill.html', sale=sale)

@admin_bp.route('/admin/orders')
@admin_required
def admin_orders():
    """Admin view of all customer orders"""
    orders = Order.query.order_by(Order.created_at.desc()).all()
    total_orders = len(orders)
    pending_orders = sum(1 for o in orders if o.order_status == 'Pending')
    total_revenue = sum(o.total_amount for o in orders)
    
    return render_template('admin/admin_orders.html', 
                         orders=orders,
                         total_orders=total_orders,
                         pending_orders=pending_orders,
                         total_revenue=total_revenue)

@admin_bp.route('/admin/orders/<int:order_id>')
@admin_required
def admin_order_detail(order_id):
    """Admin view of order details"""
    order = Order.query.get_or_404(order_id)
    return render_template('admin/admin_order_detail.html', order=order)

@admin_bp.route('/admin/orders/<int:order_id>/update-status', methods=['POST'])
@admin_required
def update_order_status(order_id):
    """Update order status"""
    ALLOWED_ORDER_STATUS = ['Pending', 'Processing', 'Shipped', 'Delivered', 'Cancelled']
    ALLOWED_PAYMENT_STATUS = ['Pending', 'Paid', 'Failed']
    
    order = Order.query.get_or_404(order_id)
    new_status = request.form.get('order_status')
    payment_status = request.form.get('payment_status')
    
    if new_status and new_status not in ALLOWED_ORDER_STATUS:
        flash(f'Invalid order status. Allowed: {", ".join(ALLOWED_ORDER_STATUS)}', 'danger')
        return redirect(url_for('admin.admin_order_detail', order_id=order_id))
    
    if payment_status and payment_status not in ALLOWED_PAYMENT_STATUS:
        flash(f'Invalid payment status. Allowed: {", ".join(ALLOWED_PAYMENT_STATUS)}', 'danger')
        return redirect(url_for('admin.admin_order_detail', order_id=order_id))
    
    if new_status:
        order.order_status = new_status
    if payment_status:
        order.payment_status = payment_status
    
    try:
        db.session.commit()
        flash(f'Order #{order.id} status updated successfully!', 'success')
    except Exception as e:
        db.session.rollback()
        flash(f'Error updating order: {str(e)}', 'danger')
    
    return redirect(url_for('admin.admin_order_detail', order_id=order_id))

@admin_bp.route('/api/product/<int:product_id>')
@admin_required
def get_product_api(product_id):
    """API endpoint to get product details"""
    product = Product.query.get_or_404(product_id)
    return jsonify(product.to_dict())

@admin_bp.route('/categories')
@admin_required
def categories():
    """Category management page"""
    categories = Category.query.order_by(Category.name).all()
    return render_template('admin/categories.html', categories=categories)

@admin_bp.route('/categories/add', methods=['GET', 'POST'])
@admin_required
def add_category():
    """Add new category"""
    if request.method == 'POST':
        name = request.form.get('name')
        description = request.form.get('description')
        
        if not name or name.strip() == '':
            flash('Category name is required.', 'danger')
            return redirect(url_for('admin.add_category'))
        
        existing = Category.query.filter_by(name=name).first()
        if existing:
            flash(f'Category "{name}" already exists.', 'warning')
            return redirect(url_for('admin.add_category'))
        
        category = Category(name=name, description=description)
        try:
            db.session.add(category)
            db.session.commit()
            flash(f'Category "{name}" added successfully!', 'success')
        except Exception as e:
            db.session.rollback()
            flash(f'Error adding category: {str(e)}', 'danger')
        
        return redirect(url_for('admin.categories'))
    
    return render_template('admin/add_category.html')

@admin_bp.route('/categories/edit/<int:category_id>', methods=['GET', 'POST'])
@admin_required
def edit_category(category_id):
    """Edit category"""
    category = Category.query.get_or_404(category_id)
    
    if request.method == 'POST':
        name = request.form.get('name')
        description = request.form.get('description')
        
        if not name or name.strip() == '':
            flash('Category name is required.', 'danger')
            return redirect(url_for('admin.edit_category', category_id=category_id))
        
        existing = Category.query.filter(Category.name == name, Category.id != category_id).first()
        if existing:
            flash(f'Category "{name}" already exists.', 'warning')
            return redirect(url_for('admin.edit_category', category_id=category_id))
        
        category.name = name
        category.description = description
        
        try:
            db.session.commit()
            flash(f'Category "{name}" updated successfully!', 'success')
        except Exception as e:
            db.session.rollback()
            flash(f'Error updating category: {str(e)}', 'danger')
        
        return redirect(url_for('admin.categories'))
    
    return render_template('admin/edit_category.html', category=category)

@admin_bp.route('/categories/delete/<int:category_id>', methods=['POST'])
@admin_required
def delete_category(category_id):
    """Delete category"""
    category = Category.query.get_or_404(category_id)
    name = category.name
    
    # Check if category is used by products
    if category.products:
        flash(f'Cannot delete category "{name}" because it is associated with products.', 'danger')
        return redirect(url_for('admin.categories'))
    
    try:
        db.session.delete(category)
        db.session.commit()
        flash(f'Category "{name}" deleted successfully!', 'success')
    except Exception as e:
        db.session.rollback()
        flash(f'Error deleting category: {str(e)}', 'danger')
        
    return redirect(url_for('admin.categories'))
