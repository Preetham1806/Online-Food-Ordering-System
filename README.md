🍔 Foodie – Online Food Ordering System

Foodie is a modern and user-friendly Online Food Ordering System developed using Python Flask. It allows customers to explore food items, search for dishes, add items to their cart, and place orders online.

The system also provides an Admin Dashboard to manage food items, categories, customers, and customer orders.

🌟 Project Features

👤 Customer Features

- Customer Registration and Login
- Browse Food Categories
- View Available Food Items
- Search Food by Name or Category
- Add Food Items to Cart
- Increase or Decrease Cart Quantity
- Select Items for Checkout
- Place Food Orders
- View Order History
- Cancel Orders
- Change Delivery Address

🔐 Admin Features

- Secure Admin Login
- Admin Dashboard
- View Dashboard Statistics
- Manage Food Items
- Add New Food Items
- Edit Food Details
- Delete Food Items
- Manage Food Availability
- Manage Food Categories
- Manage Customer Details
- View and Manage Customer Orders
- Update Order Status

🛠️ Technologies Used

Technology| Purpose
Python| Backend Programming
Flask| Web Framework
Flask-SQLAlchemy| Database ORM
PostgreSQL| Production Database
SQLite| Local Development Database
HTML5| Page Structure
CSS3| Styling and Responsive UI
JavaScript| Frontend Functionality
Jinja2| HTML Templating
Git & GitHub| Version Control
Render| Web Deployment
Neon| Cloud Database Hosting

📂 Project Structure

Online-Food-Ordering-System/
│
├── app.py
├── config.py
├── extensions.py
├── models.py
├── create_admin.py
├── requirements.txt
├── .gitignore
├── README.md
│
├── static/
│   ├── css/
│   │   └── style.css
│   └── images/
│       ├── foods/
│       └── categories/
│
└── templates/
    ├── base.html
    ├── index.html
    ├── login.html
    ├── register.html
    ├── admin_login.html
    ├── admin_dashboard.html
    ├── categories.html
    ├── category_foods.html
    ├── cart.html
    ├── checkout.html
    ├── my_orders.html
    ├── admin_foods.html
    ├── add_food.html
    ├── edit_food.html
    ├── manage_categories.html
    ├── add_category.html
    ├── edit_category.html
    ├── manage_customers.html
    └── search_results.html

⚙️ Installation and Setup

Follow these steps to run the project on your local computer.

Step 1: Clone the Repository

git clone https://github.com/Preetham1806/Online-Food-Ordering-System.git

Step 2: Open the Project Folder

cd Online-Food-Ordering-System

Step 3: Create a Virtual Environment

python -m venv venv

Step 4: Activate the Virtual Environment

Windows PowerShell:

.\venv\Scripts\Activate.ps1

Step 5: Install Required Packages

pip install -r requirements.txt

Step 6: Configure Environment Variables

Create a ".env" file in the project folder if you want to configure your database and secret key locally.

Example:

SECRET_KEY=your-secret-key

For local development, the project uses SQLite by default when "DATABASE_URL" is not configured.

For PostgreSQL, configure "DATABASE_URL" with your own database connection string.

Important: Never upload database credentials or secret keys to GitHub.

Step 7: Run the Application

python app.py

Step 8: Open the Website

Open your browser and visit:

http://127.0.0.1:5000

🗄️ Database Information

The application uses Flask-SQLAlchemy for database management.

Main database models:

- User
- Category
- Food
- Cart
- Order
- OrderItem

SQLite is used for local development, while PostgreSQL is used for production deployment.

🚀 Deployment

The application is deployed using:

- Render: Hosting the Flask web application.
- Neon: Hosting the PostgreSQL database.
- GitHub: Storing and managing project source code.

The Render service uses Gunicorn to run the Flask application.

🔒 Security Features

- Password hashing
- Session-based authentication
- Role-based access control
- CSRF protection
- Secure session cookie settings
- Environment-based configuration

🎨 User Interface

Foodie features a modern white-and-orange design with responsive layouts to provide a user-friendly experience across desktop and mobile devices.

👨‍💻 Developer

Developed by: Preetham H.

Project Name: Foodie – Online Food Ordering System

Programming Language: Python

Framework: Flask

📄 License

This project was developed for educational and academic purposes.

---

⭐ If you find this project useful, consider giving the repository a star!