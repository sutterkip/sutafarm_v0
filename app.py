from datetime import datetime
import os

from flask import Flask, redirect, render_template_string, request, url_for
from flask_mail import Mail, Message
from flask_sqlalchemy import SQLAlchemy


db = SQLAlchemy()
mail = Mail()


GOAT_DATA = [
    {
        "name": "Boer Billy",
        "price": "$450",
        "status": "Available",
        "status_class": "available",
        "img": "/static/goats/goat1.jpg",
    },
    {
        "name": "Nubian Nelly",
        "price": "$380",
        "status": "Sold",
        "status_class": "sold",
        "img": "/static/goats/goat2.jpg",
    },
    {
        "name": "Kiko King",
        "price": "$400",
        "status": "Available",
        "status_class": "available",
        "img": "/static/goats/goat3.jpg",
    },
    {
        "name": "Alpine Alice",
        "price": "$350",
        "status": "Available",
        "status_class": "available",
        "img": "/static/goats/goat4.jpg",
    },
]


class Inquiry(db.Model):
    __tablename__ = "inquiries"

    id = db.Column(db.Integer, primary_key=True)
    goat_interest = db.Column(db.String(100), nullable=False)
    name = db.Column(db.String(100), nullable=False)
    contact = db.Column(db.String(100), nullable=False)
    message_body = db.Column(db.Text, nullable=True)
    inquiry_date = db.Column(db.DateTime, default=datetime.utcnow)


def create_app():
    app = Flask(__name__, instance_relative_config=True)
    os.makedirs(app.instance_path, exist_ok=True)

    app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "change-this-on-the-vm")
    app.config["SQLALCHEMY_DATABASE_URI"] = os.environ.get(
        "DATABASE_URL", f"sqlite:///{os.path.join(app.instance_path, 'inquiries.db')}"
    )
    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

    app.config["MAIL_SERVER"] = os.environ.get("MAIL_SERVER", "smtp.gmail.com")
    app.config["MAIL_PORT"] = int(os.environ.get("MAIL_PORT", "587"))
    app.config["MAIL_USE_TLS"] = os.environ.get("MAIL_USE_TLS", "true").lower() == "true"
    app.config["MAIL_USERNAME"] = os.environ.get("MAIL_USERNAME")
    app.config["MAIL_PASSWORD"] = os.environ.get("MAIL_PASSWORD")
    app.config["MAIL_DEFAULT_SENDER"] = os.environ.get(
        "MAIL_DEFAULT_SENDER", app.config["MAIL_USERNAME"]
    )
    app.config["INQUIRY_RECIPIENT"] = os.environ.get(
        "INQUIRY_RECIPIENT", app.config["MAIL_USERNAME"]
    )

    db.init_app(app)
    mail.init_app(app)

    with app.app_context():
        db.create_all()

    register_routes(app)
    return app


def register_routes(app):
    @app.route("/")
    def index():
        return render_template_string(MARKET_TEMPLATE, goats=GOAT_DATA)

    @app.route("/donate")
    def donate():
        return render_template_string(DONATION_TEMPLATE)

    @app.route("/submit_inquiry", methods=["POST"])
    def submit_inquiry():
        goat_interest = request.form.get("goat_interest", "General Inquiry")
        name = request.form.get("name", "").strip()
        contact = request.form.get("contact", "").strip()
        message_body = request.form.get("message", "").strip()

        if not name or not contact:
            return redirect(url_for("index"))

        inquiry = Inquiry(
            goat_interest=goat_interest,
            name=name,
            contact=contact,
            message_body=message_body,
        )
        try:
            db.session.add(inquiry)
            db.session.commit()
        except Exception:
            db.session.rollback()
            app.logger.exception("Inquiry database save failed.")

        send_inquiry_email(app, inquiry)
        return redirect(
            url_for(
                "thank_you",
                goat=goat_interest,
                name=name,
                contact=contact,
            )
        )

    @app.route("/thank_you")
    def thank_you():
        return render_template_string(
            THANK_YOU_TEMPLATE,
            goat_name=request.args.get("goat", "your inquiry"),
            name=request.args.get("name", "customer"),
            contact=request.args.get("contact", "your email or phone"),
        )


def send_inquiry_email(app, inquiry):
    recipient = app.config.get("INQUIRY_RECIPIENT")
    if not recipient or not app.config.get("MAIL_USERNAME") or not app.config.get("MAIL_PASSWORD"):
        app.logger.warning("Inquiry email skipped because mail environment variables are not set.")
        return

    body = f"""New Goat Inquiry Received

Goat of Interest: {inquiry.goat_interest}
Inquirer Name: {inquiry.name}
Contact Info: {inquiry.contact}

Message:
---
{inquiry.message_body or ''}
---
"""

    msg = Message(
        subject=f"NEW GOAT INQUIRY: {inquiry.goat_interest}",
        recipients=[recipient],
        body=body,
    )
    try:
        mail.send(msg)
    except Exception:
        app.logger.exception("Inquiry email failed.")


BASE_STYLES = """
body {
    font-family: "Segoe UI", Arial, sans-serif;
    background-color: #f5f5f5;
    margin: 0;
    padding: 0;
}
header {
    background-color: #2b6e3f;
    color: white;
    text-align: center;
    padding: 1.5rem 0;
}
h1 { margin: 0; }
nav { margin-top: 10px; }
nav a { color: white; text-decoration: none; margin: 0 15px; }
nav a.active { color: #ffc107; font-weight: bold; }
main {
    display: flex;
    flex-wrap: wrap;
    justify-content: center;
    gap: 20px;
    padding: 30px;
}
.goat-card {
    background-color: white;
    border-radius: 8px;
    box-shadow: 0 2px 5px rgba(0,0,0,0.15);
    overflow: hidden;
    width: 280px;
    transition: transform 0.2s ease;
}
.goat-card:hover { transform: scale(1.03); }
.goat-card img {
    width: 100%;
    height: 200px;
    object-fit: cover;
}
.info { padding: 15px; }
.info h2 {
    font-size: 1.2rem;
    margin: 0 0 10px 0;
    color: #333;
}
.price {
    font-size: 1.1rem;
    color: #2b6e3f;
    font-weight: bold;
    margin-bottom: 5px;
}
.status {
    display: inline-block;
    margin-top: 8px;
    padding: 5px 10px;
    border-radius: 5px;
    font-size: 0.9rem;
    font-weight: bold;
    margin-bottom: 10px;
}
.available { background-color: #c7f5d9; color: #155724; }
.sold { background-color: #f8d7da; color: #721c24; }
.inquire-btn {
    display: block;
    width: 100%;
    padding: 10px;
    background-color: #4caf50;
    color: white;
    text-align: center;
    border: none;
    border-radius: 5px;
    cursor: pointer;
    font-size: 1rem;
    transition: background-color 0.3s;
}
.inquire-btn:hover { background-color: #45a049; }
.inquire-btn:disabled { background-color: #777; cursor: not-allowed; }
footer {
    padding: 20px;
    background-color: #2b6e3f;
    color: white;
    text-align: center;
}
.contact-section {
    max-width: 600px;
    margin: 0 auto;
    padding-bottom: 15px;
}
.contact-section h2 {
    color: white;
    margin-top: 0;
    margin-bottom: 20px;
    font-size: 1.5rem;
    border-bottom: 1px solid rgba(255, 255, 255, 0.3);
    padding-bottom: 10px;
}
.contact-form {
    display: flex;
    flex-direction: column;
    gap: 10px;
    text-align: left;
}
.contact-form label { font-weight: bold; }
.contact-form input[type="text"],
.contact-form textarea {
    width: 100%;
    padding: 10px;
    border: none;
    border-radius: 5px;
    box-sizing: border-box;
}
.contact-form button,
.payment-link {
    background-color: #ffc107;
    color: #333;
    padding: 10px 15px;
    border: none;
    border-radius: 5px;
    cursor: pointer;
    font-size: 1rem;
    font-weight: bold;
    text-decoration: none;
}
.donation-content {
    max-width: 800px;
    margin: 40px auto;
    padding: 20px;
    background: white;
    border-radius: 8px;
    box-shadow: 0 4px 8px rgba(0,0,0,0.1);
    text-align: left;
}
.donation-content h2 {
    color: #2b6e3f;
    border-bottom: 2px solid #ddd;
    padding-bottom: 10px;
    margin-top: 30px;
}
.donation-tier {
    margin-bottom: 20px;
    padding: 15px;
    border: 1px solid #c7f5d9;
    border-radius: 8px;
    background-color: #f7fffb;
}
.donation-tier h3 { color: #4caf50; margin-top: 0; }
.payment-methods {
    margin-top: 30px;
    padding: 20px;
    background-color: #fff8e1;
    border: 1px solid #ffe0b2;
    border-radius: 8px;
}
.payment-methods h3 {
    color: #e65100;
    margin-top: 0;
    text-align: center;
}
.payment-item {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 16px;
    padding: 10px 0;
    border-bottom: 1px dashed #ffd54f;
}
.payment-item:last-child { border-bottom: none; }
.payment-details { font-weight: bold; color: #333; }
@media (max-width: 640px) {
    .payment-item {
        align-items: flex-start;
        flex-direction: column;
    }
}
"""


SITE_STYLES = """
:root {
    --green: #2d5a27;
    --green-light: #4a7c40;
    --green-pale: #e8f0e6;
    --gold: #c8a84b;
    --cream: #fdf8f0;
    --dark: #1a1a1a;
    --text: #3a3a3a;
}
* { margin: 0; padding: 0; box-sizing: border-box; }
html { scroll-behavior: smooth; }
body {
    font-family: "Lato", Arial, sans-serif;
    background: var(--cream);
    color: var(--text);
    overflow-x: hidden;
}
.site-nav {
    position: fixed;
    top: 0;
    left: 0;
    right: 0;
    z-index: 100;
    background: rgba(26, 26, 26, 0.92);
    backdrop-filter: blur(10px);
    display: flex;
    align-items: center;
    justify-content: space-between;
    padding: 12px 40px;
    border-bottom: 2px solid var(--gold);
}
.nav-logo {
    display: flex;
    align-items: center;
    gap: 14px;
}
.nav-logo img {
    width: 52px;
    height: 52px;
    object-fit: cover;
    border-radius: 50%;
    border: 2px solid var(--gold);
}
.nav-logo span {
    font-family: "Playfair Display", Georgia, serif;
    color: var(--gold);
    font-size: 1.4rem;
    font-weight: 700;
    letter-spacing: 1px;
}
.site-nav ul {
    list-style: none;
    display: flex;
    gap: 28px;
    align-items: center;
}
.site-nav a {
    color: #fff;
    text-decoration: none;
    font-size: 0.88rem;
    letter-spacing: 1.4px;
    text-transform: uppercase;
    transition: color 0.2s;
}
.site-nav a:hover { color: var(--gold); }
.hero {
    height: 100vh;
    position: relative;
    display: flex;
    align-items: center;
    justify-content: center;
    overflow: hidden;
}
.hero-bg {
    position: absolute;
    inset: 0;
    background-image: url("/static/site/ai-hero-goats.jpg");
    background-size: cover;
    background-position: center 30%;
    filter: brightness(0.45);
    transform: scale(1.05);
    animation: slowzoom 20s ease-in-out infinite alternate;
}
@keyframes slowzoom {
    from { transform: scale(1.05); }
    to { transform: scale(1.12); }
}
.hero-content {
    position: relative;
    z-index: 2;
    text-align: center;
    padding: 0 20px;
    animation: fadeup 1.2s ease both;
}
@keyframes fadeup {
    from { opacity: 0; transform: translateY(40px); }
    to { opacity: 1; transform: translateY(0); }
}
.hero-logo {
    width: 130px;
    height: 130px;
    object-fit: cover;
    border-radius: 50%;
    border: 4px solid var(--gold);
    margin: 0 auto 24px;
    box-shadow: 0 0 40px rgba(200, 168, 75, 0.4);
}
.hero h1 {
    font-family: "Playfair Display", Georgia, serif;
    font-size: clamp(3rem, 8vw, 6rem);
    color: #fff;
    line-height: 1.05;
    text-shadow: 0 4px 30px rgba(0, 0, 0, 0.6);
}
.hero h1 span { color: var(--gold); }
.hero p {
    font-size: 1.2rem;
    color: rgba(255, 255, 255, 0.85);
    margin-top: 16px;
    font-weight: 300;
    letter-spacing: 1px;
}
.hero-cta {
    display: inline-block;
    margin-top: 36px;
    padding: 16px 44px;
    background: var(--gold);
    color: var(--dark);
    text-decoration: none;
    font-weight: 700;
    font-size: 0.95rem;
    letter-spacing: 2px;
    text-transform: uppercase;
    border-radius: 2px;
    transition: background 0.25s, transform 0.2s;
    box-shadow: 0 8px 25px rgba(200, 168, 75, 0.35);
}
.hero-cta:hover {
    background: #e5c05e;
    transform: translateY(-2px);
}
section { padding: 90px 40px; }
.section-label {
    text-align: center;
    font-size: 0.75rem;
    letter-spacing: 4px;
    text-transform: uppercase;
    color: var(--green-light);
    font-weight: 700;
    margin-bottom: 10px;
}
.section-title {
    font-family: "Playfair Display", Georgia, serif;
    font-size: clamp(2rem, 4vw, 2.8rem);
    text-align: center;
    color: var(--dark);
    margin-bottom: 12px;
}
.section-line {
    width: 60px;
    height: 3px;
    background: var(--gold);
    margin: 0 auto 50px;
}
.about { background: var(--cream); }
.about-grid {
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 60px;
    max-width: 1100px;
    margin: 0 auto;
    align-items: center;
}
.about-imgs {
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 12px;
}
.about-imgs img {
    width: 100%;
    height: 220px;
    object-fit: cover;
    border-radius: 6px;
    transition: transform 0.35s;
}
.about-imgs img:hover { transform: scale(1.03); }
.about-imgs img:first-child {
    grid-column: 1 / -1;
    height: 260px;
}
.about-text h2 {
    font-family: "Playfair Display", Georgia, serif;
    font-size: 2.2rem;
    color: var(--dark);
    margin-bottom: 20px;
}
.about-text p {
    font-size: 1.05rem;
    line-height: 1.8;
    color: #555;
    margin-bottom: 16px;
}
.products,
.contact {
    background: var(--green);
}
.products .section-label,
.contact .section-label {
    color: var(--gold);
}
.products .section-title,
.contact .section-title {
    color: #fff;
}
.products-grid {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(230px, 1fr));
    gap: 30px;
    max-width: 1100px;
    margin: 0 auto;
}
.product-card {
    background: rgba(255, 255, 255, 0.07);
    border: 1px solid rgba(255, 255, 255, 0.15);
    border-radius: 8px;
    overflow: hidden;
    transition: transform 0.3s, box-shadow 0.3s;
}
.product-card:hover {
    transform: translateY(-6px);
    box-shadow: 0 20px 40px rgba(0, 0, 0, 0.3);
}
.product-card img {
    width: 100%;
    height: 200px;
    object-fit: cover;
}
.product-card-body { padding: 22px; }
.product-card h3 {
    font-family: "Playfair Display", Georgia, serif;
    font-size: 1.4rem;
    color: #fff;
    margin-bottom: 8px;
}
.product-card p {
    font-size: 0.9rem;
    color: rgba(255, 255, 255, 0.7);
    line-height: 1.6;
}
.goats { background: var(--cream); }
.goat-grid {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(240px, 1fr));
    gap: 28px;
    max-width: 1100px;
    margin: 0 auto;
}
.goat-card {
    background: #fff;
    border-radius: 8px;
    box-shadow: 0 10px 28px rgba(26, 26, 26, 0.12);
    overflow: hidden;
    transition: transform 0.25s, box-shadow 0.25s;
}
.goat-card:hover {
    transform: translateY(-5px);
    box-shadow: 0 18px 36px rgba(26, 26, 26, 0.16);
}
.goat-card img {
    width: 100%;
    height: 210px;
    object-fit: cover;
}
.goat-card-body { padding: 20px; }
.goat-card h3 {
    font-family: "Playfair Display", Georgia, serif;
    color: var(--dark);
    font-size: 1.45rem;
    margin-bottom: 8px;
}
.price {
    color: var(--green);
    font-weight: 700;
    font-size: 1.1rem;
    margin-bottom: 10px;
}
.status {
    display: inline-block;
    margin-bottom: 16px;
    padding: 5px 10px;
    border-radius: 4px;
    font-size: 0.8rem;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 1px;
}
.available {
    background-color: #c7f5d9;
    color: #155724;
}
.sold {
    background-color: #f8d7da;
    color: #721c24;
}
.inquire-btn,
.inquiry-form button {
    display: block;
    width: 100%;
    padding: 12px 16px;
    background: var(--gold);
    color: var(--dark);
    border: none;
    border-radius: 4px;
    cursor: pointer;
    font-size: 0.9rem;
    font-weight: 700;
    letter-spacing: 1px;
    text-transform: uppercase;
    text-align: center;
    text-decoration: none;
    transition: background 0.25s, transform 0.2s;
}
.inquire-btn:hover,
.inquiry-form button:hover {
    background: #e5c05e;
    transform: translateY(-1px);
}
.inquire-btn:disabled {
    background: #999;
    cursor: not-allowed;
    transform: none;
}
.gallery { background: var(--green-pale); }
.gallery-grid {
    display: grid;
    grid-template-columns: repeat(3, 1fr);
    gap: 14px;
    max-width: 1100px;
    margin: 0 auto;
}
.gallery-item {
    overflow: hidden;
    border-radius: 6px;
    cursor: pointer;
    position: relative;
}
.gallery-item::after {
    content: "";
    position: absolute;
    inset: 0;
    background: rgba(45, 90, 39, 0);
    transition: background 0.3s;
}
.gallery-item:hover::after {
    background: rgba(45, 90, 39, 0.35);
}
.gallery-item img {
    width: 100%;
    height: 240px;
    object-fit: cover;
    display: block;
    transition: transform 0.5s ease;
}
.gallery-item:hover img { transform: scale(1.07); }
.gallery-item.tall img { height: 360px; }
.contact {
    background: var(--dark);
    text-align: center;
}
.contact-card {
    max-width: 680px;
    margin: 0 auto;
    background: rgba(255, 255, 255, 0.05);
    border: 1px solid rgba(200, 168, 75, 0.3);
    border-radius: 10px;
    padding: 44px 40px;
}
.contact-card p {
    color: rgba(255, 255, 255, 0.74);
    font-size: 1.05rem;
    line-height: 1.8;
    margin-bottom: 26px;
}
.inquiry-form {
    display: grid;
    gap: 14px;
    text-align: left;
}
.inquiry-form label {
    color: rgba(255, 255, 255, 0.88);
    font-weight: 700;
    font-size: 0.9rem;
}
.inquiry-form input,
.inquiry-form textarea {
    width: 100%;
    padding: 13px 14px;
    border: 1px solid rgba(200, 168, 75, 0.35);
    border-radius: 4px;
    background: rgba(255, 255, 255, 0.95);
    color: var(--dark);
    font: inherit;
}
.direct-contact {
    margin-top: 24px;
    color: rgba(255, 255, 255, 0.72);
}
.direct-contact a {
    color: var(--gold);
    text-decoration: none;
    font-weight: 700;
}
.site-footer {
    background: #0f0f0f;
    text-align: center;
    padding: 30px 20px;
    color: rgba(255, 255, 255, 0.4);
    font-size: 0.85rem;
    border-top: 1px solid #333;
}
.site-footer span { color: var(--gold); }
@media (max-width: 900px) {
    .site-nav ul { gap: 16px; }
    .site-nav a { font-size: 0.78rem; }
}
@media (max-width: 768px) {
    .site-nav ul { display: none; }
    .site-nav { padding: 12px 20px; }
    section { padding: 60px 20px; }
    .about-grid {
        grid-template-columns: 1fr;
        gap: 30px;
    }
    .gallery-grid { grid-template-columns: 1fr 1fr; }
    .hero h1 { font-size: 2.8rem; }
    .contact-card { padding: 34px 22px; }
}
@media (max-width: 480px) {
    .gallery-grid,
    .products-grid,
    .goat-grid {
        grid-template-columns: 1fr;
    }
}
"""


MARKET_TEMPLATE = f"""
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title>Suta Farm</title>
    <link rel="preconnect" href="https://fonts.googleapis.com">
    <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
    <link href="https://fonts.googleapis.com/css2?family=Playfair+Display:wght@400;700;900&family=Lato:wght@300;400;700&display=swap" rel="stylesheet">
    <style>{SITE_STYLES}</style>
</head>
<body>
    <nav class="site-nav">
        <div class="nav-logo">
            <img src="/static/site/logo.jpg" alt="Suta Farm Logo">
            <span>Suta Farm</span>
        </div>
        <ul>
            <li><a href="#products">Products</a></li>
            <li><a href="#goats">Available Goats</a></li>
            <li><a href="#gallery">Gallery</a></li>
            <li><a href="#contact">Contact</a></li>
            <li><a href="/donate">Donate</a></li>
        </ul>
    </nav>

    <section class="hero" id="home">
        <div class="hero-bg"></div>
        <div class="hero-content">
            <img class="hero-logo" src="/static/site/hero-logo.jpg" alt="Suta Farm">
            <h1>Suta <span>Farm</span></h1>
            <p>Pasture-Raised | Naturally Fed | Farm Fresh</p>
            <a href="#products" class="hero-cta">Shop Our Products</a>
        </div>
    </section>

    <section class="about" id="about">
        <p class="section-label">Our Story</p>
        <h2 class="section-title">A Farm with Heart</h2>
        <div class="section-line"></div>
        <div class="about-grid">
            <div class="about-imgs">
                <img src="/static/site/about-1.jpg" alt="Farmer with goat">
                <img src="/static/site/about-2.jpg" alt="Farmer holding newborn lamb">
                <img src="/static/site/about-3.jpg" alt="Goats on pasture">
            </div>
            <div class="about-text">
                <h2>Raised with Care, Grown with Pride</h2>
                <p>At Suta Farm, we believe in raising animals the right way: with open pastures, clean land, and plenty of room to roam. Our herd thrives in a natural, low-stress environment year round.</p>
                <p>From tender goat meat and lamb to fresh seasonal vegetables and farm-raised ducks, everything we offer comes straight from our land to your table.</p>
                <p>Every animal is pasture-raised and naturally fed. We know our herd by name, and that care shows in every product we offer.</p>
            </div>
        </div>
    </section>

    <section class="products" id="products">
        <p class="section-label">What We Offer</p>
        <h2 class="section-title">Farm Fresh Products</h2>
        <div class="section-line"></div>
        <div class="products-grid">
            <div class="product-card">
                <img src="/static/site/product-goat.jpg" alt="Goat Meat">
                <div class="product-card-body">
                    <h3>Goat Meat</h3>
                    <p>Pasture-raised, naturally fed goat meat. Lean, flavorful, and harvested with care right here on the farm.</p>
                </div>
            </div>
            <div class="product-card">
                <img src="/static/site/product-lamb.jpg" alt="Lamb">
                <div class="product-card-body">
                    <h3>Lamb</h3>
                    <p>Tender, farm-raised lamb with rich flavor. Our lambs graze freely on lush pastures for the best quality meat.</p>
                </div>
            </div>
            <div class="product-card">
                <img src="/static/site/product-duck.jpg" alt="Ducks">
                <div class="product-card-body">
                    <h3>Ducks</h3>
                    <p>Free-range farm ducks raised in a natural setting. Available fresh and full of wholesome, natural goodness.</p>
                </div>
            </div>
            <div class="product-card">
                <img src="/static/site/ai-farm-products.jpg" alt="Vegetables and farm products">
                <div class="product-card-body">
                    <h3>Vegetables</h3>
                    <p>Seasonal, garden-fresh vegetables grown right on our farm. Pure, natural, and picked at peak freshness.</p>
                </div>
            </div>
        </div>
    </section>

    <section class="goats" id="goats">
        <p class="section-label">Available Goats</p>
        <h2 class="section-title">Goat Market</h2>
        <div class="section-line"></div>
        <div class="goat-grid">
            {{% for goat in goats %}}
            <div class="goat-card">
                <img src="{{{{ goat.img }}}}" alt="{{{{ goat.name }}}}">
                <div class="goat-card-body">
                    <h3>{{{{ goat.name }}}}</h3>
                    <p class="price">{{{{ goat.price }}}}</p>
                    <span class="status {{{{ goat.status_class }}}}">{{{{ goat.status }}}}</span>
                    {{% if goat.status_class == "sold" %}}
                    <button class="inquire-btn" disabled>Sold</button>
                    {{% else %}}
                    <a
                        class="inquire-btn"
                        href="#contact"
                        onclick="openContactForm({{{{ goat.name|tojson }}}})"
                    >Send Inquiry</a>
                    {{% endif %}}
                </div>
            </div>
            {{% endfor %}}
        </div>
    </section>

    <section class="gallery" id="gallery">
        <p class="section-label">Life on the Farm</p>
        <h2 class="section-title">Photo Gallery</h2>
        <div class="section-line"></div>
        <div class="gallery-grid">
            <div class="gallery-item tall"><img src="/static/site/gallery-1.jpg" alt="Goats grazing"></div>
            <div class="gallery-item"><img src="/static/site/ai-gallery-goats.jpg" alt="Goats near a pasture fence"></div>
            <div class="gallery-item"><img src="/static/site/gallery-3.jpg" alt="Baby lamb"></div>
            <div class="gallery-item"><img src="/static/site/gallery-4.jpg" alt="Herd grazing"></div>
            <div class="gallery-item"><img src="/static/site/gallery-5.jpg" alt="Large herd in field"></div>
            <div class="gallery-item"><img src="/static/site/gallery-6.jpg" alt="Farmer and goat"></div>
            <div class="gallery-item"><img src="/static/site/gallery-7.jpg" alt="Autumn herd"></div>
            <div class="gallery-item"><img src="/static/site/gallery-8.jpg" alt="Goats on green pasture"></div>
        </div>
    </section>

    <section class="contact" id="contact">
        <p class="section-label">Get In Touch</p>
        <h2 class="section-title">Contact Us</h2>
        <div class="section-line"></div>
        <div class="contact-card">
            <p>Interested in purchasing goat meat, lamb, ducks, fresh vegetables, or one of our available goats? Send an inquiry and we will get back to you as soon as possible.</p>
            <form id="contactForm" class="inquiry-form" action="/submit_inquiry" method="POST">
                <input type="hidden" name="goat_interest" id="goatInterest" value="General Inquiry">

                <label for="name">Your Name</label>
                <input type="text" id="name" name="name" required>

                <label for="contactInfo">Email or Phone Number</label>
                <input type="text" id="contactInfo" name="contact" placeholder="nana@gmail.com or (704) 123-4567" required>

                <label for="message">Message</label>
                <textarea id="message" name="message" placeholder="Tell us what you are interested in." rows="5"></textarea>

                <button type="submit">Send Inquiry</button>
            </form>
            <p class="direct-contact">
                Or contact us directly at <a href="mailto:sutafarm960@gmail.com">sutafarm960@gmail.com</a>
                or call / text <strong>(860) 987-2236</strong>.
            </p>
        </div>
    </section>

    <footer class="site-footer">
        <p>&copy; 2026 <span>Suta Farm</span>. All rights reserved. Pasture-raised with pride.</p>
    </footer>

    <script>
        function openContactForm(goatName) {{
            document.getElementById("goatInterest").value = goatName;
            document.getElementById("message").value = "I am interested in " + goatName + ".";
            document.getElementById("contactForm").scrollIntoView({{ behavior: "smooth" }});
            document.getElementById("name").focus({{ preventScroll: true }});
        }}
    </script>
</body>
</html>
"""


DONATION_TEMPLATE = f"""
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title>Suta Farm - Support & Donation</title>
    <style>{BASE_STYLES}</style>
</head>
<body>
    <header>
        <h1>Support Suta Farm</h1>
        <p>Help us raise healthy goats and maintain sustainable farming practices.</p>
        <nav>
            <a href="/">Goat Market</a>
            <a href="/donate" class="active">Donate</a>
        </nav>
    </header>

    <main>
        <div class="donation-content">
            <h2>Join Our Herd of Supporters</h2>
            <p>Suta Farm is dedicated to raising happy, healthy goats and promoting sustainable agricultural practices. Your gift helps care for our herd, sustain our operations, and preserve our commitment to ethical, small-batch traditions.</p>

            <h2>Why Donate?</h2>
            <p>Suta Farm is more than just a place to buy goats; it is a community dedicated to humane animal husbandry and environmental stewardship.</p>

            <h2>How Your Donation Helps</h2>

            <div class="donation-tier">
                <h3>Animal Care & Well-Being</h3>
                <p>Every dollar helps feed the herd balanced nutrition, provide preventative veterinary care, and maintain year-round pasture.</p>
            </div>

            <div class="donation-tier">
                <h3>Sustainable Farm Infrastructure</h3>
                <p>Your support funds projects such as solar power, rainwater harvesting, barn repairs, and fencing upgrades.</p>
            </div>

            <div class="donation-tier">
                <h3>Goat Sponsorship Program</h3>
                <p>Consider sponsoring a specific animal or contributing to hay, feed, and emergency veterinary care for the herd.</p>
            </div>

            <div class="payment-methods">
                <h3>Choose Your Donation Method</h3>
                <p style="text-align: center; margin-bottom: 20px;">Every contribution makes a real difference to our herd and farm.</p>

                <div class="payment-item">
                    <span><strong>PayPal / Credit Card</strong></span>
                    <a href="https://www.paypal.com/donate/?business=QZD2JKU87EZPY&no_recurring=0&item_name=Your+gift+helps+care+for+our+herd%2C+sustain+our+operations%2C+and+preserve+our+commitment+to+ethical%2C+small-batch+traditions.%0A%0A&currency_code=USD" class="payment-link" target="_blank" rel="noopener noreferrer">Donate Now</a>
                </div>

                <div class="payment-item">
                    <span><strong>Zelle</strong></span>
                    <span class="payment-details">kipsutter@gmail.com</span>
                </div>

                <div class="payment-item">
                    <span><strong>Cash App</strong></span>
                    <span class="payment-details">$kipsutter</span>
                </div>
            </div>
        </div>
    </main>

    <footer>
        <p>Thank you for supporting Suta Farm's mission.</p>
        <p>Contact us directly at <strong>sutafarm960@gmail.com</strong> or call / text <strong>(860) 987-2236</strong></p>
    </footer>
</body>
</html>
"""


THANK_YOU_TEMPLATE = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title>Thank You</title>
</head>
<body style="font-family: Arial, sans-serif; text-align: center; padding: 50px;">
    <h1 style="color: #2b6e3f;">Inquiry Sent and Saved</h1>
    <p>Thank you, <strong>{{ name }}</strong>, for your interest in <strong>{{ goat_name }}</strong>.</p>
    <p>Your inquiry has been recorded and a notification has been sent to the farm staff if email is configured.</p>
    <p>We will contact you shortly at: <strong>{{ contact }}</strong>.</p>
    <p><a href="{{ url_for('index') }}">Go back to the Goat Market</a></p>
</body>
</html>
"""


app = create_app()


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=int(os.environ.get("PORT", "5000")), debug=True)
