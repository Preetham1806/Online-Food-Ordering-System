import os

from flask import (
    Flask, render_template, request,
    redirect, url_for, flash, session
)

from flask_wtf.csrf import CSRFProtect
from werkzeug.security import generate_password_hash, check_password_hash

from config import Config
from extensions import db

from models import User, Category, Food, Cart, Order, OrderItem


# INITIALIZE FLASK
app = Flask(__name__)
app.config.from_object(Config)

db.init_app(app)
csrf = CSRFProtect(app)


# HOME PAGE
@app.route("/")
def home():
    return render_template("index.html")


# FOOD CATEGORIES
@app.route("/categories")
def categories():

    all_categories = Category.query.all()

    return render_template(
        "categories.html",
        categories=all_categories
    )


# SEARCH FOOD BY NAME OR CATEGORY
@app.route("/search")
def search_food():

    search_query = request.args.get("q", "").strip()

    if not search_query:
        flash("Please enter a food name or category.")
        return redirect(url_for("home"))

    matching_foods = Food.query.join(Category).filter(
        db.or_(
            Food.name.ilike(f"%{search_query}%"),
            Category.name.ilike(f"%{search_query}%")
        )
    ).all()

    return render_template(
        "search_results.html",
        foods=matching_foods,
        search_query=search_query
    )


# VIEW FOODS BY CATEGORY
@app.route("/category/<int:category_id>")
def category_foods(category_id):

    category = Category.query.get_or_404(category_id)

    foods = Food.query.filter_by(
        category_id=category.id,
        is_available=True
    ).all()

    return render_template(
        "category_foods.html",
        category=category,
        foods=foods
    )


# CUSTOMER REGISTRATION
@app.route("/register", methods=["GET", "POST"])
def register():

    if request.method == "POST":

        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        phone = request.form.get("phone", "").strip()
        address = request.form.get("address", "").strip()

        if not name or not email or not password:
            flash("Please fill in all required fields.")
            return redirect(url_for("register"))

        if len(password) < 8:
            flash("Password must contain at least 8 characters.")
            return redirect(url_for("register"))

        existing_user = User.query.filter_by(
            email=email
        ).first()

        if existing_user:
            flash("This email is already registered.")
            return redirect(url_for("register"))

        hashed_password = generate_password_hash(password)

        new_user = User(
            name=name,
            email=email,
            password=hashed_password,
            phone=phone,
            address=address
        )

        db.session.add(new_user)
        db.session.commit()

        flash("Registration successful! Please log in.")

        return redirect(url_for("login"))

    return render_template("register.html")


# CUSTOMER LOGIN
@app.route("/login", methods=["GET", "POST"])
def login():

    if request.method == "POST":

        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        user = User.query.filter_by(
            email=email
        ).first()

        if user and check_password_hash(user.password, password):

            session.clear()

            session["user_id"] = user.id
            session["user_name"] = user.name
            session["role"] = user.role

            flash("Login successful!")

            return redirect(url_for("home"))

        flash("Invalid email or password.")

        return redirect(url_for("login"))

    return render_template("login.html")


# ADMIN LOGIN
@app.route("/admin-login", methods=["GET", "POST"])
def admin_login():

    if request.method == "POST":

        email = request.form.get(
            "email", ""
        ).strip().lower()

        password = request.form.get("password", "")

        admin = User.query.filter_by(
            email=email,
            role="admin"
        ).first()

        if admin and check_password_hash(
            admin.password, password
        ):

            session.clear()

            session["user_id"] = admin.id
            session["user_name"] = admin.name
            session["role"] = "admin"

            flash("Admin login successful!")

            return redirect(url_for("admin_dashboard"))

        flash("Invalid admin email or password.")

        return redirect(url_for("admin_login"))

    return render_template("admin_login.html")


# ADMIN DASHBOARD
@app.route("/admin-dashboard")
def admin_dashboard():

    # CHECK ADMIN LOGIN
    if "user_id" not in session or session.get("role") != "admin":

        flash("Admin access required.")

        return redirect(url_for("admin_login"))

    # GET ALL ORDERS
    orders = Order.query.order_by(
        Order.created_at.desc()
    ).all()

    # ORDER COUNTS
    total_orders = Order.query.count()

    pending_orders = Order.query.filter_by(
        status="Pending"
    ).count()

    delivered_orders = Order.query.filter_by(
        status="Delivered"
    ).count()

    cancelled_orders = Order.query.filter_by(
        status="Cancelled"
    ).count()

    return render_template(
        "admin_dashboard.html",
        orders=orders,
        total_orders=total_orders,
        pending_orders=pending_orders,
        delivered_orders=delivered_orders,
        cancelled_orders=cancelled_orders
    )


# UPDATE ORDER STATUS
@app.route(
    "/admin/update-order/<int:order_id>",
    methods=["POST"]
)
def update_order_status(order_id):

    if "user_id" not in session or session.get("role") != "admin":
        flash("Admin access required.")
        return redirect(url_for("admin_login"))

    order = Order.query.get_or_404(order_id)

    new_status = request.form.get("status", "").strip()

    allowed_statuses = [
        "Confirmed",
        "Preparing",
        "Out for Delivery",
        "Delivered"
    ]

    if order.status in ["Cancelled", "Delivered"]:
        flash("This order cannot be updated.")

    elif new_status in allowed_statuses:
        order.status = new_status
        db.session.commit()
        flash("Order status updated successfully!")

    else:
        flash("Invalid order status.")

    return redirect(url_for("admin_dashboard"))


# ADD NEW CATEGORY
@app.route("/admin/add-category", methods=["GET", "POST"])
def add_category():

    # CHECK ADMIN LOGIN
    if "user_id" not in session or session.get("role") != "admin":
        flash("Admin access required.")
        return redirect(url_for("admin_login"))

    if request.method == "POST":

        name = request.form.get("name", "").strip()
        description = request.form.get("description", "").strip()
        image = request.form.get("image", "").strip()

        # VALIDATE CATEGORY NAME
        if not name:
            flash("Category name is required.")
            return redirect(url_for("add_category"))

        # CHECK DUPLICATE CATEGORY
        existing_category = Category.query.filter(
            db.func.lower(Category.name) == name.lower()
        ).first()

        if existing_category:
            flash("This category already exists.")
            return redirect(url_for("add_category"))

        # CREATE CATEGORY
        new_category = Category(
            name=name,
            description=description,
            image=image or None
        )

        db.session.add(new_category)
        db.session.commit()

        flash("New category added successfully!")

        return redirect(url_for("manage_categories"))

    return render_template("add_category.html")


# MANAGE FOOD CATEGORIES
@app.route("/admin/categories")
def manage_categories():

    # CHECK ADMIN LOGIN
    if "user_id" not in session or session.get("role") != "admin":
        flash("Admin access required.")
        return redirect(url_for("admin_login"))

    categories = Category.query.order_by(
        Category.name
    ).all()

    total_categories = Category.query.count()

    return render_template(
        "manage_categories.html",
        categories=categories,
        total_categories=total_categories
    )


# EDIT CATEGORY
@app.route(
    "/admin/edit-category/<int:category_id>",
    methods=["GET", "POST"]
)
def edit_category(category_id):

    # CHECK ADMIN LOGIN
    if "user_id" not in session or session.get("role") != "admin":
        flash("Admin access required.")
        return redirect(url_for("admin_login"))

    category = Category.query.get_or_404(category_id)

    if request.method == "POST":

        name = request.form.get("name", "").strip()
        description = request.form.get("description", "").strip()
        image = request.form.get("image", "").strip()

        if not name:
            flash("Category name is required.")
            return redirect(
                url_for("edit_category", category_id=category.id)
            )

        # CHECK DUPLICATE CATEGORY NAME
        existing_category = Category.query.filter(
            db.func.lower(Category.name) == name.lower(),
            Category.id != category.id
        ).first()

        if existing_category:
            flash("This category name already exists.")
            return redirect(
                url_for("edit_category", category_id=category.id)
            )

        category.name = name
        category.description = description
        category.image = image or None

        db.session.commit()

        flash("Category updated successfully!")

        return redirect(url_for("manage_categories"))

    return render_template(
        "edit_category.html",
        category=category
    )


# ADD NEW FOOD
@app.route("/admin/add-food", methods=["GET", "POST"])
def add_food():

    # CHECK ADMIN LOGIN
    if "user_id" not in session or session.get("role") != "admin":
        flash("Admin access required.")
        return redirect(url_for("admin_login"))

    # GET ALL CATEGORIES
    categories = Category.query.order_by(
        Category.name
    ).all()

    if request.method == "POST":

        name = request.form.get("name", "").strip()
        description = request.form.get("description", "").strip()
        price_text = request.form.get("price", "").strip()
        image = request.form.get("image", "").strip()
        category_id = request.form.get("category_id", "").strip()

        # VALIDATE REQUIRED FIELDS
        if not name or not price_text or not category_id:
            flash("Please fill in all required fields.")
            return redirect(url_for("add_food"))

        # VALIDATE PRICE
        try:
            price = float(price_text)

            if price <= 0:
                flash("Price must be greater than zero.")
                return redirect(url_for("add_food"))

        except ValueError:
            flash("Please enter a valid price.")
            return redirect(url_for("add_food"))

        # CHECK CATEGORY
        if not category_id.isdigit():
            flash("Please select a valid category.")
            return redirect(url_for("add_food"))

        category = db.session.get(Category, int(category_id))

        if category is None:
            flash("Selected category was not found.")
            return redirect(url_for("add_food"))

        # CREATE FOOD ITEM
        new_food = Food(
            name=name,
            description=description,
            price=price,
            image=image or None,
            category_id=category.id,
            is_available=True
        )

        db.session.add(new_food)
        db.session.commit()

        flash("New food item added successfully!")

        return redirect(url_for("add_food"))

    return render_template(
        "add_food.html",
        categories=categories
    )


# VIEW ALL FOODS WITH SEARCH AND FILTER
@app.route("/admin/foods")
def admin_foods():

    if "user_id" not in session or session.get("role") != "admin":
        flash("Admin access required.")
        return redirect(url_for("admin_login"))

    # SEARCH AND FILTER VALUES
    search = request.args.get("search", "").strip()
    category_id = request.args.get("category", "").strip()
    availability = request.args.get("availability", "").strip()

    # ALL FOOD STATISTICS
    all_foods = Food.query.all()

    total_foods = len(all_foods)

    available_foods = sum(
        1 for food in all_foods if food.is_available
    )

    unavailable_foods = total_foods - available_foods

    # FILTER QUERY
    query = Food.query

    if search:
        query = query.filter(
            Food.name.ilike(f"%{search}%")
        )

    if category_id.isdigit():
        query = query.filter(
            Food.category_id == int(category_id)
        )

    if availability == "available":
        query = query.filter(
            Food.is_available == True
        )

    elif availability == "unavailable":
        query = query.filter(
            Food.is_available == False
        )

    foods = query.order_by(
        Food.category_id,
        Food.name
    ).all()

    categories = Category.query.order_by(
        Category.name
    ).all()

    return render_template(
        "admin_foods.html",
        foods=foods,
        categories=categories,
        search=search,
        selected_category=category_id,
        selected_availability=availability,
        total_foods=total_foods,
        available_foods=available_foods,
        unavailable_foods=unavailable_foods
    )


# EDIT FOOD
@app.route(
    "/admin/edit-food/<int:food_id>",
    methods=["GET", "POST"]
)
def edit_food(food_id):

    if "user_id" not in session or session.get("role") != "admin":
        flash("Admin access required.")
        return redirect(url_for("admin_login"))

    food = Food.query.get_or_404(food_id)

    categories = Category.query.order_by(
        Category.name
    ).all()

    if request.method == "POST":

        name = request.form.get("name", "").strip()
        description = request.form.get("description", "").strip()
        price_text = request.form.get("price", "").strip()
        image = request.form.get("image", "").strip()
        category_id = request.form.get("category_id", "").strip()

        if not name or not price_text or not category_id:
            flash("Please fill in all required fields.")
            return redirect(url_for("edit_food", food_id=food.id))

        try:
            price = float(price_text)

            if price <= 0:
                flash("Price must be greater than zero.")
                return redirect(url_for("edit_food", food_id=food.id))

        except ValueError:
            flash("Please enter a valid price.")
            return redirect(url_for("edit_food", food_id=food.id))

        if not category_id.isdigit():
            flash("Please select a valid category.")
            return redirect(url_for("edit_food", food_id=food.id))

        category = db.session.get(Category, int(category_id))

        if category is None:
            flash("Selected category was not found.")
            return redirect(url_for("edit_food", food_id=food.id))

        food.name = name
        food.description = description
        food.price = price
        food.image = image or None
        food.category_id = category.id

        db.session.commit()

        flash("Food item updated successfully!")

        return redirect(url_for("admin_foods"))

    return render_template(
        "edit_food.html",
        food=food,
        categories=categories
    )


# DELETE FOOD
@app.route("/admin/delete-food/<int:food_id>", methods=["POST"])
def delete_food(food_id):

    # CHECK ADMIN LOGIN
    if "user_id" not in session or session.get("role") != "admin":
        flash("Admin access required.")
        return redirect(url_for("admin_login"))

    food = Food.query.get_or_404(food_id)

    # CHECK WHETHER FOOD IS USED IN ORDERS
    order_item = OrderItem.query.filter_by(
        food_id=food.id
    ).first()

    if order_item:
        flash(
            "This food item belongs to an existing order. "
            "It cannot be deleted."
        )
        return redirect(url_for("admin_foods"))

    # DELETE FOOD FROM CARTS
    Cart.query.filter_by(food_id=food.id).delete()

    # DELETE FOOD
    db.session.delete(food)
    db.session.commit()

    flash("Food item deleted successfully!")

    return redirect(url_for("admin_foods"))


# TOGGLE FOOD AVAILABILITY
@app.route(
    "/admin/toggle-food/<int:food_id>",
    methods=["POST"]
)
def toggle_food_availability(food_id):

    # CHECK ADMIN LOGIN
    if "user_id" not in session or session.get("role") != "admin":
        flash("Admin access required.")
        return redirect(url_for("admin_login"))

    food = Food.query.get_or_404(food_id)

    # CHANGE AVAILABILITY
    food.is_available = not food.is_available

    db.session.commit()

    if food.is_available:
        flash(f"{food.name} is now Available!")
    else:
        flash(f"{food.name} is now Unavailable!")

    return redirect(url_for("admin_foods"))


# MANAGE CUSTOMERS
@app.route("/admin/customers")
def manage_customers():

    if "user_id" not in session or session.get("role") != "admin":
        flash("Admin access required.")
        return redirect(url_for("admin_login"))

    customers = User.query.filter_by(
        role="customer"
    ).order_by(User.created_at.desc()).all()

    return render_template(
        "manage_customers.html",
        customers=customers
    )


# LOGOUT
@app.route("/logout", methods=["POST"])
def logout():

    session.clear()

    flash("You have logged out successfully.")

    return redirect(url_for("home"))


# TEST ROUTE
@app.route("/test")
def test():

    return "Online Food Ordering System is working successfully!"


# CREATE DATABASE AND SAMPLE DATA
def create_sample_data():

    db.create_all()

    # SAMPLE CATEGORIES
    sample_categories = [

        {
            "name": "Pizza",
            "description": "Delicious pizzas with amazing toppings.",
            "image": "pizza.jpg"
        },

        {
            "name": "Burgers",
            "description": "Fresh and tasty burgers.",
            "image": "burger.jpg"
        },

        {
            "name": "Asian Food",
            "description": "Explore delicious Asian dishes.",
            "image": "asian.jpg"
        },

        {
            "name": "Grill & More",
            "description": "Enjoy grilled and special meals.",
            "image": "grill.jpg"
        }

    ]

    # INSERT CATEGORIES
    for item in sample_categories:

        existing = Category.query.filter_by(
            name=item["name"]
        ).first()

        if not existing:

            category = Category(**item)

            db.session.add(category)

    db.session.flush()

    # SAMPLE FOOD ITEMS
    sample_foods = [

        # PIZZA (10 ITEMS)

        ("Margherita Pizza", "Classic pizza with cheese and tomato.", 199, "foods/margherita.jpg", "Pizza"),

        ("Farmhouse Pizza", "Pizza loaded with fresh vegetables.", 249, "foods/farmhouse.jpg", "Pizza"),

        ("Paneer Tikka Pizza", "Pizza topped with spicy paneer.", 279, "foods/paneer_tikka.jpg", "Pizza"),

        ("Veggie Delight Pizza", "A mix of fresh garden vegetables.", 229, "foods/veggie_delight.jpg", "Pizza"),

        ("Cheese Burst Pizza", "Pizza filled with delicious cheese.", 299, "foods/cheese_burst.jpg", "Pizza"),

        ("Corn Cheese Pizza", "Sweet corn with melted cheese.", 219, "foods/corn_cheese.jpg", "Pizza"),

        ("Mushroom Pizza", "Pizza topped with fresh mushrooms.", 239, "foods/mushroom.jpg", "Pizza"),

        ("Mexican Pizza", "Mexican-style spicy vegetable pizza.", 269, "foods/mexican.jpg", "Pizza"),

        ("Double Cheese Pizza", "Extra cheese with classic toppings.", 289, "foods/double_cheese.jpg", "Pizza"),

        ("Spicy Paneer Pizza", "Spicy paneer with special sauce.", 279, "foods/spicy_paneer.jpg", "Pizza"),

        # BURGERS (10 ITEMS)

        ("Classic Burger", "Fresh burger with vegetables.", 129, "foods/classic_burger.jpg", "Burgers"),

        ("Cheese Burger", "Burger with delicious melted cheese.", 159, "foods/cheese_burger.jpg", "Burgers"),

        ("Veggie Burger", "Crispy vegetable patty burger.", 119, "foods/veggie_burger.jpg", "Burgers"),

        ("Paneer Burger", "Burger filled with grilled paneer.", 169, "foods/paneer_burger.jpg", "Burgers"),

        ("Double Cheese Burger", "Burger with extra cheese.", 189, "foods/double_cheese_burger.jpg", "Burgers"),

        ("Spicy Burger", "Spicy burger with special sauce.", 149, "foods/spicy_burger.jpg", "Burgers"),

        ("Mushroom Burger", "Burger with tasty mushrooms.", 159, "foods/mushroom_burger.jpg", "Burgers"),

        ("Corn Burger", "Burger with sweet corn filling.", 139, "foods/corn_burger.jpg", "Burgers"),

        ("Crispy Veg Burger", "Crunchy vegetable patty burger.", 149, "foods/crispy_veg_burger.jpg", "Burgers"),

        ("Deluxe Burger", "Special burger with fresh toppings.", 199, "foods/deluxe_burger.jpg", "Burgers"),

        # ASIAN FOOD (10 ITEMS)

        ("Veg Noodles", "Delicious Asian-style noodles.", 149, "foods/veg_noodles.jpg", "Asian Food"),

        ("Veg Fried Rice", "Delicious vegetable fried rice.", 139, "foods/veg_fried_rice.jpg", "Asian Food"),

        ("Schezwan Noodles", "Spicy Schezwan noodles.", 169, "foods/schezwan_noodles.jpg", "Asian Food"),

        ("Veg Manchurian", "Vegetable balls in Manchurian sauce.", 149, "foods/veg_manchurian.jpg", "Asian Food"),

        ("Spring Rolls", "Crispy vegetable spring rolls.", 129, "foods/spring_rolls.jpg", "Asian Food"),

        ("Hakka Noodles", "Classic vegetable Hakka noodles.", 159, "foods/hakka_noodles.jpg", "Asian Food"),

        ("Chilli Paneer", "Paneer tossed in spicy sauce.", 189, "foods/chilli_paneer.jpg", "Asian Food"),

        ("Garlic Fried Rice", "Fried rice with delicious garlic flavour.", 159, "foods/garlic_fried_rice.jpg", "Asian Food"),

        ("Veg Momos", "Steamed vegetable dumplings.", 119, "foods/veg_momos.jpg", "Asian Food"),

        ("Paneer Chilli Noodles", "Noodles tossed with paneer and spicy sauce.", 179, "foods/paneer_chilli_noodles.jpg", "Asian Food"),

        # GRILL & MORE (10 ITEMS)

        ("Grilled Sandwich", "Freshly grilled vegetable sandwich.", 119, "foods/grilled_sandwich.jpg", "Grill & More"),

        ("Grilled Paneer", "Tasty grilled paneer.", 189, "foods/grilled_paneer.jpg", "Grill & More"),

        ("Paneer Tikka", "Grilled paneer with spices.", 199, "foods/paneer_tikka_grill.jpg", "Grill & More"),

        ("Veg Grilled Sandwich", "Sandwich with fresh vegetables.", 129, "foods/veg_grilled_sandwich.jpg", "Grill & More"),

        ("Cheese Sandwich", "Grilled sandwich with cheese.", 139, "foods/cheese_sandwich.jpg", "Grill & More"),

        ("Garlic Bread", "Toasted bread with garlic butter.", 109, "foods/garlic_bread.jpg", "Grill & More"),

        ("Cheese Garlic Bread", "Garlic bread topped with cheese.", 149, "foods/cheese_garlic_bread.jpg", "Grill & More"),

        ("Grilled Corn", "Delicious grilled sweet corn.", 99, "foods/grilled_corn.jpg", "Grill & More"),

        ("Paneer Sandwich", "Grilled sandwich with paneer.", 159, "foods/paneer_sandwich.jpg", "Grill & More"),

        ("Veg Seekh Kebab", "Grilled vegetable kebabs.", 179, "foods/veg_seekh_kebab.jpg", "Grill & More")

    ]

    # REMOVE OLD ASIAN FOOD ITEMS
    old_food_names = [
        "Schezwan Fried Rice",
        "Garlic Noodles",
        "Paneer Fried Rice"
    ]

    asian_category = Category.query.filter_by(
        name="Asian Food"
    ).first()

    if asian_category:

        Food.query.filter(
            Food.name.in_(old_food_names),
            Food.category_id == asian_category.id
        ).delete(synchronize_session=False)

        db.session.commit()

    # INSERT FOOD ITEMS
    for name, description, price, image, category_name in sample_foods:

        category = Category.query.filter_by(
            name=category_name
        ).first()

        if category is None:
            continue

        existing_food = Food.query.filter_by(
            name=name,
            category_id=category.id
        ).first()

        if existing_food:

            existing_food.description = description
            existing_food.price = price
            existing_food.image = image

        else:

            food = Food(
                name=name,
                description=description,
                price=price,
                image=image,
                category_id=category.id
            )

            db.session.add(food)

    db.session.commit()

    print("Database and sample food data are ready!")


# ADD TO CART
@app.route("/add-to-cart/<int:food_id>", methods=["POST"])
def add_to_cart(food_id):

    if "user_id" not in session:
        flash("Please login to add food to your cart.")
        return redirect(url_for("login"))

    food = Food.query.get_or_404(food_id)

    if not food.is_available:

        flash("This food item is currently unavailable.")

        return redirect(
            url_for("category_foods", category_id=food.category_id)
        )

    cart_item = Cart.query.filter_by(
        user_id=session["user_id"],
        food_id=food.id
    ).first()

    if cart_item:

        cart_item.quantity += 1

    else:

        cart_item = Cart(
            user_id=session["user_id"],
            food_id=food.id,
            quantity=1
        )

        db.session.add(cart_item)

    db.session.commit()

    flash("Food added to your cart successfully!")

    return redirect(
        url_for("category_foods", category_id=food.category_id)
    )


# VIEW CART
@app.route("/cart")
def cart():

    if "user_id" not in session:
        flash("Please login to view your cart.")
        return redirect(url_for("login"))

    cart_items = Cart.query.filter_by(
        user_id=session["user_id"]
    ).all()

    total_amount = sum(
        item.food.price * item.quantity
        for item in cart_items
    )

    return render_template(
        "cart.html",
        cart_items=cart_items,
        total_amount=total_amount
    )


# ORDER NOW
@app.route("/order-now/<int:food_id>", methods=["POST"])
def order_now(food_id):

    if "user_id" not in session:
        flash("Please login to place your order.")
        return redirect(url_for("login"))

    food = Food.query.get_or_404(food_id)

    if not food.is_available:
        flash("This food item is currently unavailable.")
        return redirect(url_for("category_foods",
                                category_id=food.category_id))

    cart_item = Cart.query.filter_by(
        user_id=session["user_id"],
        food_id=food.id
    ).first()

    if not cart_item:
        cart_item = Cart(
            user_id=session["user_id"],
            food_id=food.id,
            quantity=1
        )

        db.session.add(cart_item)
        db.session.commit()

    return redirect(
        url_for(
            "checkout",
            selected_items=[cart_item.id]
        )
    )


# CHECKOUT PAGE
@app.route("/checkout", methods=["GET", "POST"])
def checkout():

    if "user_id" not in session:
        flash("Please login to continue.")
        return redirect(url_for("login"))

    selected_ids = request.values.getlist("selected_items")

    selected_ids = [
        int(item_id)
        for item_id in selected_ids
        if item_id.isdigit()
    ]

    # CHECK FOOD SELECTION
    if not selected_ids:

        flash("Please select at least one food item.")

        return redirect(url_for("cart"))

    # GET SELECTED CART ITEMS BELONGING TO CURRENT USER
    cart_items = Cart.query.filter(
        Cart.user_id == session["user_id"],
        Cart.id.in_(selected_ids)
    ).all()

    if not cart_items:

        flash("Selected food items were not found.")

        return redirect(url_for("cart"))

    # CALCULATE SELECTED ITEMS TOTAL
    total_amount = sum(
        item.food.price * item.quantity
        for item in cart_items
    )

    # PLACE ORDER
    if request.method == "POST":

        delivery_address = request.form.get(
            "delivery_address", ""
        ).strip()

        if not delivery_address:

            flash("Please enter your delivery address.")

            return redirect(
                url_for(
                    "checkout",
                    selected_items=selected_ids
                )
            )

        try:

            # CREATE NEW ORDER
            new_order = Order(
                user_id=session["user_id"],
                total_amount=total_amount,
                delivery_address=delivery_address,
                status="Pending",
                payment_status="Pending"
            )

            db.session.add(new_order)

            db.session.flush()

            # SAVE ORDER ITEMS
            for item in cart_items:

                order_item = OrderItem(
                    order_id=new_order.id,
                    food_id=item.food_id,
                    food_name=item.food.name,
                    price=item.food.price,
                    quantity=item.quantity
                )

                db.session.add(order_item)

                # REMOVE ORDERED FOOD FROM CART
                db.session.delete(item)

            db.session.commit()

            flash("Your order has been placed successfully!")

            return redirect(url_for("home"))

        except Exception:

            db.session.rollback()

            flash("Something went wrong. Please try again.")

            return redirect(
                url_for(
                    "checkout",
                    selected_items=selected_ids
                )
            )

    # DISPLAY CHECKOUT PAGE
    return render_template(
        "checkout.html",
        cart_items=cart_items,
        total_amount=total_amount,
        selected_ids=selected_ids
    )

# MY ORDERS
@app.route("/my-orders")
def my_orders():

    if "user_id" not in session:
        flash("Please login to view your orders.")
        return redirect(url_for("login"))

    orders = Order.query.filter_by(
        user_id=session["user_id"]
    ).order_by(
        Order.created_at.desc()
    ).all()

    return render_template(
        "my_orders.html",
        orders=orders
    )

# CANCEL ORDER
@app.route("/cancel-order/<int:order_id>", methods=["POST"])
def cancel_order(order_id):

    if "user_id" not in session:
        flash("Please login to continue.")
        return redirect(url_for("login"))

    order = Order.query.filter_by(
        id=order_id,
        user_id=session["user_id"]
    ).first_or_404()

    if order.status != "Pending":
        flash("Only pending orders can be cancelled.")
        return redirect(url_for("my_orders"))

    order.status = "Cancelled"

    db.session.commit()

    flash("Your order has been cancelled successfully.")

    return redirect(url_for("my_orders"))


# CHANGE DELIVERY ADDRESS
@app.route(
    "/change-order-address/<int:order_id>",
    methods=["POST"]
)
def change_order_address(order_id):

    if "user_id" not in session:
        flash("Please login to continue.")
        return redirect(url_for("login"))

    order = Order.query.filter_by(
        id=order_id,
        user_id=session["user_id"]
    ).first_or_404()

    if order.status != "Pending":
        flash("Address can only be changed for pending orders.")
        return redirect(url_for("my_orders"))

    new_address = request.form.get(
        "delivery_address", ""
    ).strip()

    if not new_address:
        flash("Please enter a valid delivery address.")
        return redirect(url_for("my_orders"))

    order.delivery_address = new_address

    db.session.commit()

    flash("Delivery address updated successfully.")

    return redirect(url_for("my_orders"))


# INCREASE CART QUANTITY
@app.route("/increase-cart/<int:cart_id>", methods=["POST"])
def increase_cart(cart_id):

    if "user_id" not in session:
        return redirect(url_for("login"))

    item = Cart.query.filter_by(
        id=cart_id,
        user_id=session["user_id"]
    ).first_or_404()

    item.quantity += 1

    db.session.commit()

    return redirect(url_for("cart"))


# DECREASE CART QUANTITY
@app.route("/decrease-cart/<int:cart_id>", methods=["POST"])
def decrease_cart(cart_id):

    if "user_id" not in session:
        return redirect(url_for("login"))

    item = Cart.query.filter_by(
        id=cart_id,
        user_id=session["user_id"]
    ).first_or_404()

    if item.quantity > 1:

        item.quantity -= 1

    else:

        db.session.delete(item)

    db.session.commit()

    return redirect(url_for("cart"))


# INITIALIZE DATABASE
with app.app_context():
    create_sample_data()


# RUN APPLICATION
if __name__ == "__main__":

    app.run(
        host="0.0.0.0",
        port=int(os.environ.get("PORT", 5000)),
        debug=False
    )