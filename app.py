
from flask import Flask, render_template
from dotenv import load_dotenv
import os

from routes.auth import auth
from routes.customer import customer
from routes.admin import admin

load_dotenv()

app = Flask(__name__)

app.secret_key = os.getenv("SECRET_KEY")

# Register Blueprints
app.register_blueprint(auth)
app.register_blueprint(customer)
app.register_blueprint(admin)


@app.route("/")
def home():
    return render_template("index.html")


if __name__ == "__main__":
    app.run(debug=True)
