# Jay Goga Kirana Store Management System

A comprehensive web-based Store Management application for shop owners to manage products, track sales, and analyze profit metrics with interactive visualizations.

## 🎯 Features

### Product Management
- ✅ Add, edit, and delete products
- ✅ Upload product images
- ✅ Track cost price, selling price, and stock quantity
- ✅ Automatic profit margin calculation
- ✅ Low stock alerts

### Sales Management
- ✅ Record sales transactions
- ✅ Automatic stock reduction
- ✅ Real-time profit calculation
- ✅ Sales history with detailed records

### Analytics Dashboard
- ✅ Sales & profit stats for last 1, 7, and 30 days
- ✅ Monthly comparison (current vs last month)
- ✅ Yearly comparison (current vs last year)
- ✅ Interactive Chart.js visualizations
- ✅ Percentage change indicators

### User Interface
- ✅ Modern, responsive Bootstrap 5 design
- ✅ Vibrant gradients and smooth animations
- ✅ Glassmorphism effects
- ✅ Mobile-friendly layout

## 🛠️ Technology Stack

- **Backend**: Python Flask
- **Database**: SQLite with SQLAlchemy ORM
- **Frontend**: HTML5, CSS3, JavaScript
- **UI Framework**: Bootstrap 5
- **Charts**: Chart.js
- **Authentication**: Flask session-based with password hashing

## 📋 Prerequisites

- Python 3.8 or higher
- pip (Python package manager)

## 🚀 Installation & Setup

### 1. Clone or navigate to the project directory
```bash
cd d:\mart
```

### 2. Create a virtual environment
```bash
python -m venv venv
```

### 3. Activate the virtual environment
**Windows:**
```bash
venv\Scripts\activate
```

**Linux/Mac:**
```bash
source venv/bin/activate
```

### 4. Install dependencies
```bash
pip install -r requirements.txt
```

### 5. Configure environment variables
Edit the `.env` file to customize settings (optional):
- Change `SECRET_KEY` for production
- Update `ADMIN_USERNAME` and `ADMIN_PASSWORD`

### 6. Run the application
```bash
python app.py
```

The application will be available at: **http://localhost:5000**

## 🔐 Default Credentials

- **Username**: admin
- **Password**: admin123

⚠️ **Important**: Change these credentials after first login!

## 📁 Project Structure

```
d:\mart\
├── app.py                 # Main Flask application
├── models.py              # Database models
├── utils.py               # Utility functions for analytics
├── config.py              # Configuration settings
├── requirements.txt       # Python dependencies
├── .env                   # Environment variables
├── .gitignore            # Git ignore file
├── static/
│   ├── css/
│   │   └── style.css     # Custom styles
│   ├── js/
│   │   └── main.js       # JavaScript utilities
│   └── uploads/          # Product images
└── templates/
    ├── base.html         # Base template
    ├── login.html        # Login page
    ├── dashboard.html    # Analytics dashboard
    ├── products.html     # Product list
    ├── add_product.html  # Add product form
    ├── edit_product.html # Edit product form
    ├── sales.html        # Record sale
    └── sales_history.html # Sales history
```

## 💡 Usage Guide

### Adding Products
1. Navigate to **Products** page
2. Click **Add New Product**
3. Fill in product details (name, category, prices, stock)
4. Upload product image (optional)
5. Click **Add Product**

### Recording Sales
1. Go to **Record Sale** page
2. Select product from dropdown
3. Enter quantity
4. Review calculated totals and profit
5. Click **Record Sale**

### Viewing Analytics
1. Access **Dashboard** from navigation
2. View quick stats for different time periods
3. Analyze trends with interactive charts
4. Compare monthly and yearly performance

## 📊 Database Schema

### Users Table
- id (Primary Key)
- username (Unique)
- password_hash
- created_at

### Products Table
- id (Primary Key)
- name
- category
- cost_price
- selling_price
- stock_quantity
- image_path
- created_at

### Sales Table
- id (Primary Key)
- product_id (Foreign Key)
- quantity
- total_price
- profit
- sale_date

## 🔧 Configuration

Edit `.env` file to customize:

```env
SECRET_KEY=your-secret-key-here
DATABASE_URI=sqlite:///store.db
UPLOAD_FOLDER=static/uploads
MAX_FILE_SIZE=5242880
ALLOWED_EXTENSIONS=png,jpg,jpeg,gif
ADMIN_USERNAME=admin
ADMIN_PASSWORD=admin123
```

## 🎨 Customization

### Changing Colors
Edit `static/css/style.css` and modify CSS variables:

```css
:root {
    --primary-gradient: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
    /* Add your custom colors here */
}
```

### Adding New Features
1. Add routes in `app.py`
2. Create templates in `templates/`
3. Update models in `models.py` if needed
4. Add styling in `static/css/style.css`

## 🐛 Troubleshooting

### Database Issues
If you encounter database errors, delete `store.db` and restart:
```bash
rm store.db
python app.py
```

### Image Upload Issues
Ensure `static/uploads/` directory has write permissions

### Port Already in Use
Change the port in `app.py`:
```python
app.run(debug=True, host='0.0.0.0', port=5001)
```

## 📝 License

This project is open source and available under the MIT License.

## 👨‍💻 Developer

Built with ❤️ using Flask and modern web technologies.

## 🙏 Acknowledgments

- Bootstrap 5 for UI components
- Chart.js for data visualization
- Flask community for excellent documentation

---

**Happy Selling! 🛒**
