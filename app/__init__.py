from flask import Flask
from datetime import timedelta
from dotenv import load_dotenv
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from flask_wtf.csrf import CSRFProtect
from werkzeug.middleware.proxy_fix import ProxyFix
import os

limiter = Limiter(
    key_func=get_remote_address,
    default_limits=["200 per day", "50 per hour"],
    storage_uri="memory://"
)

#Rejects any form post that does not carry the secret token from our own page
csrf = CSRFProtect()


def create_app():
    load_dotenv()
    app = Flask(__name__, static_folder="static", template_folder="templates")
    app.secret_key = os.environ.get("SECRET_KEY")
    
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
    app.config["SESSION_PERMANENT"] = False
    app.config["PERMANENT_SESSION_LIFETIME"] = timedelta(minutes=15)

    #Login cookie rules
    app.config["SESSION_COOKIE_SECURE"] = True         #Only sent over HTTPS (run.py turns this off for local use)
    app.config["SESSION_COOKIE_HTTPONLY"] = True       #Page scripts cannot read it
    app.config["SESSION_COOKIE_SAMESITE"] = "Lax"      #Not sent when another site posts a form to us

    #The form token lasts as long as the login session instead of a fixed hour
    app.config["WTF_CSRF_TIME_LIMIT"] = None

    #On the live site, visitors arrive through the host's proxies, so rate limits need the visitor's IP from
    #the X-Forwarded-For header. Visitors can fake that header, so only the last entries, the ones added by
    #the host's own proxies, are trusted. TRUSTED_PROXIES is how many there are (0 when run locally)
    trusted_proxies = int(os.environ.get("TRUSTED_PROXIES") or 0)
    if trusted_proxies:
        app.wsgi_app = ProxyFix(app.wsgi_app, x_for=trusted_proxies, x_proto=0, x_host=0)

    #Initialize limiter and form protection
    limiter.init_app(app)
    csrf.init_app(app)


    from app.routes import register_blueprint
    register_blueprint(app)

    #The host checks this page to see that the app is running. No rate limit, because it checks often.
    #It skips the database on purpose: constant checks would use up the free database hours
    @app.route("/healthz")
    @limiter.exempt
    def healthz():
        return "ok"

    return app


