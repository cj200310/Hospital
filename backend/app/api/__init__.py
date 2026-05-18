from flask import Blueprint

api_bp = Blueprint('api', __name__)

from app.api import auth, devices, environment, alerts, admin, window_control, device_config
