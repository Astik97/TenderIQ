import os
from flask import Flask
from dotenv import load_dotenv
from config import Config

load_dotenv()

app = Flask(__name__)
app.config.from_object(Config)

# Ensure upload folder exists on fresh cloud deployments
os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)

from backend.routes.auth_routes import auth_bp
from backend.routes.tender_routes import tender_bp
from backend.routes.compare_routes import compare_bp

app.register_blueprint(auth_bp)
app.register_blueprint(tender_bp)
app.register_blueprint(compare_bp)

if __name__ == "__main__":
    app.run(debug=True)
    # debug_mode = os.getenv("FLASK_DEBUG", "false").lower() == "true"
    # port = int(os.getenv("PORT", 5000))
    # app.run(host="0.0.0.0", port=port, debug=debug_mode)