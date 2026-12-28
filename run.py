from app import create_app
import os

app = create_app()  

if __name__ == "__main__":
    app.config["SESSION_COOKIE_SECURE"] = False     #Local development uses http, not https
    port = int(os.environ.get('PORT', 5000))
    app.run(host='127.0.0.1', port=port, debug=True)