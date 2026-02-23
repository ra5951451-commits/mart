from flask import Blueprint

# Initialize blueprints
auth_bp = Blueprint('auth', __name__)
admin_bp = Blueprint('admin', __name__)
customer_bp = Blueprint('customer', __name__)

from . import auth, admin, customer
