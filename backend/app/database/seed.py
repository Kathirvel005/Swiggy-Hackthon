"""Idempotent database seed script for local development and demo workflows."""

from datetime import datetime, timedelta, timezone
from decimal import Decimal

from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.security import hash_password
from app.database.session import SessionLocal
from app.models.ai import Notification
from app.models.cart import Cart, CartItem
from app.models.group import Group, GroupInvitation, GroupMember
from app.models.order import Order, OrderEvent, OrderItem, Payment, PaymentAllocation
from app.models.restaurant import MenuCategory, MenuItem, Restaurant
from app.models.user import Address, User, UserPreference, UserProfile


SAMPLE_RESTAURANTS = [
    {
        "name": "Spice Route Biryani House (Sample)",
        "slug": "spice-route-biryani-house",
        "description": "Slow-cooked Hyderabadi dum biryanis, kebabs, and hostel combo bowls.",
        "cuisine_type": "Biryani",
        "rating": Decimal("4.60"),
        "rating_count": 480,
        "delivery_time_mins": 28,
        "delivery_fee": Decimal("30.00"),
        "min_order_amount": Decimal("199.00"),
        "tax_rate": Decimal("0.0500"),
        "discount_percent": Decimal("15.00"),
        "discount_cap": Decimal("120.00"),
        "min_discount_order": Decimal("599.00"),
        "is_veg_only": False,
        "image_url": "https://images.unsplash.com/photo-1563379091339-03b21ab4a4f8?auto=format&fit=crop&w=900&q=80",
        "address_text": "12th Main, Koramangala Campus Road",
        "categories": [
            {
                "name": "Signature Biryanis",
                "items": [
                    ("Hyderabadi Chicken Dum Biryani", "Fragrant basmati rice layered with marinated chicken and saffron.", "249.00", "289.00", "non_veg", False, "spicy", ["dairy"], ["bestseller", "biryani"], 680, True, "4.70"),
                    ("Paneer Tikka Dum Biryani", "Smoky grilled paneer cubes folded into spiced dum rice.", "219.00", "249.00", "veg", True, "medium", ["dairy"], ["veg", "bestseller"], 610, True, "4.55"),
                    ("Subz Nizami Veg Biryani", "Garden vegetables cooked with whole spices, mint, and raita.", "179.00", None, "veg", True, "medium", ["dairy"], ["veg", "budget"], 540, False, "4.35"),
                ],
            },
            {
                "name": "Kebabs & Sides",
                "items": [
                    ("Tandoori Chicken Half", "Char-grilled spiced chicken served with mint chutney.", "269.00", None, "non_veg", False, "medium", ["dairy"], ["protein", "shareable"], 520, False, "4.50"),
                    ("Crispy Veg Galouti Slider", "Melt-in-mouth spiced vegetable patty with mini paratha.", "149.00", None, "veg", True, "mild", ["gluten"], ["veg", "starter"], 380, False, "4.25"),
                    ("Double Ka Meetha", "Warm saffron bread pudding topped with toasted nuts.", "99.00", None, "veg", True, "mild", ["dairy", "nuts"], ["dessert", "veg"], 320, False, "4.40"),
                ],
            },
        ],
    },
    {
        "name": "GreenBowl Campus Kitchen (Sample)",
        "slug": "greenbowl-campus-kitchen",
        "description": "100% vegetarian wholesome grain bowls, paneer wraps, and protein salads.",
        "cuisine_type": "Healthy Bowls",
        "rating": Decimal("4.55"),
        "rating_count": 310,
        "delivery_time_mins": 22,
        "delivery_fee": Decimal("25.00"),
        "min_order_amount": Decimal("149.00"),
        "tax_rate": Decimal("0.0500"),
        "discount_percent": Decimal("10.00"),
        "discount_cap": Decimal("100.00"),
        "min_discount_order": Decimal("399.00"),
        "is_veg_only": True,
        "image_url": "https://images.unsplash.com/photo-1546069901-ba9599a7e63c?auto=format&fit=crop&w=900&q=80",
        "address_text": "University Innovation Hub, Block C",
        "categories": [
            {
                "name": "Power Bowls",
                "items": [
                    ("Peri Peri Paneer Quinoa Bowl", "Grilled paneer, quinoa, roasted corn, and herb dressing.", "229.00", "259.00", "veg", True, "medium", ["dairy"], ["veg", "high-protein", "bestseller"], 490, True, "4.65"),
                    ("Falafel & Hummus Mezze Bowl", "Crispy chickpea falafel, creamy hummus, pita, and pickled veggies.", "199.00", None, "vegan", True, "mild", ["sesame", "gluten"], ["vegan", "veg"], 460, False, "4.45"),
                    ("Dal Khichdi Comfort Bowl", "Ghee-tempered moong dal khichdi with roasted papad and curd.", "149.00", None, "veg", True, "mild", ["dairy"], ["veg", "budget"], 430, True, "4.50"),
                ],
            },
            {
                "name": "Fresh Smoothies & Wraps",
                "items": [
                    ("Chipotle Tofu Burrito Wrap", "Smoked tofu, black beans, salsa, and brown rice in spinach wrap.", "169.00", None, "vegan", True, "medium", ["soy", "gluten"], ["vegan", "veg"], 410, False, "4.30"),
                    ("Peanut Butter Banana Shake", "Thick oat milk shake with roasted peanuts and cocoa nibs.", "119.00", None, "vegan", True, "mild", ["peanuts"], ["beverage", "veg"], 310, False, "4.40"),
                    ("Mint Cucumber Cooler", "Refreshing zero-sugar campus cooler with lime and basil seeds.", "79.00", None, "vegan", True, "mild", [], ["beverage", "budget"], 95, False, "4.20"),
                ],
            },
        ],
    },
    {
        "name": "Pizzeria Vesuvio Express (Sample)",
        "slug": "pizzeria-vesuvio-express",
        "description": "Stone-baked thin crust pizzas, garlic breadsticks, and late-night study boxes.",
        "cuisine_type": "Pizza & Italian",
        "rating": Decimal("4.45"),
        "rating_count": 520,
        "delivery_time_mins": 30,
        "delivery_fee": Decimal("35.00"),
        "min_order_amount": Decimal("199.00"),
        "tax_rate": Decimal("0.0500"),
        "discount_percent": Decimal("20.00"),
        "discount_cap": Decimal("150.00"),
        "min_discount_order": Decimal("699.00"),
        "is_veg_only": False,
        "image_url": "https://images.unsplash.com/photo-1513104890138-7c749659a591?auto=format&fit=crop&w=900&q=80",
        "address_text": "Hostel Gate Market, Shop 4",
        "categories": [
            {
                "name": "Artisan Pizzas",
                "items": [
                    ("Margherita Classica (Medium)", "San Marzano tomato sauce, fresh mozzarella, and basil leaves.", "229.00", None, "veg", True, "mild", ["dairy", "gluten"], ["veg", "bestseller"], 640, True, "4.55"),
                    ("Smoked Chicken Pepperoni Pizza", "Wood-fired crust topped with chicken pepperoni and mozzarella.", "299.00", "339.00", "non_veg", False, "medium", ["dairy", "gluten"], ["bestseller", "pizza"], 740, True, "4.65"),
                    ("Farmhouse Veggie Overload", "Bell peppers, mushrooms, olives, and caramelized onions.", "249.00", None, "veg", True, "mild", ["dairy", "gluten"], ["veg", "pizza"], 660, False, "4.40"),
                ],
            },
            {
                "name": "Sides & Pastas",
                "items": [
                    ("Cheesy Garlic Breadsticks", "Six warm breadsticks brushed with herb garlic butter and dip.", "129.00", None, "veg", True, "mild", ["dairy", "gluten"], ["veg", "shareable", "budget"], 390, False, "4.45"),
                    ("Arrabbiata Penne Pasta", "Spicy tomato garlic penne tossed with olives and herbs.", "189.00", None, "veg", True, "spicy", ["gluten"], ["veg", "pasta"], 510, False, "4.30"),
                    ("Chicken Alfredo Penne", "Creamy parmesan penne pasta with herb-grilled chicken strips.", "239.00", None, "non_veg", False, "mild", ["dairy", "gluten"], ["pasta"], 590, False, "4.50"),
                ],
            },
        ],
    },
    {
        "name": "Dosa Plaza & Filter Coffee (Sample)",
        "slug": "dosa-plaza-filter-coffee",
        "description": "Crispy South Indian dosas, fluffy idlis, and authentic Kumbakonam filter coffee.",
        "cuisine_type": "South Indian",
        "rating": Decimal("4.70"),
        "rating_count": 640,
        "delivery_time_mins": 20,
        "delivery_fee": Decimal("20.00"),
        "min_order_amount": Decimal("99.00"),
        "tax_rate": Decimal("0.0500"),
        "discount_percent": Decimal("10.00"),
        "discount_cap": Decimal("75.00"),
        "min_discount_order": Decimal("349.00"),
        "is_veg_only": True,
        "image_url": "https://images.unsplash.com/photo-1630383249896-424e482df921?auto=format&fit=crop&w=900&q=80",
        "address_text": "1st Cross, Vidyanagar Lane",
        "categories": [
            {
                "name": "Dosas & Uttapam",
                "items": [
                    ("Ghee Roast Masala Dosa", "Golden crispy dosa roasted in pure ghee with spiced potato masala.", "129.00", None, "veg", True, "medium", ["dairy"], ["veg", "bestseller", "budget"], 410, True, "4.75"),
                    ("Mysore Cheese Paneer Dosa", "Fiery Mysore chutney dosa stuffed with grated paneer and cheese.", "159.00", None, "veg", True, "spicy", ["dairy"], ["veg"], 490, False, "4.55"),
                    ("Onion Rava Dosa", "Crispy semolina crepe studded with onions, cumin, and curry leaves.", "119.00", None, "veg", True, "mild", ["gluten"], ["veg", "budget"], 360, False, "4.40"),
                ],
            },
            {
                "name": "Idli, Vada & Coffee",
                "items": [
                    ("Idli Vada Sambar Combo", "Two fluffy steamed idlis and one medu vada with piping hot sambar.", "99.00", None, "veg", True, "mild", [], ["veg", "budget", "bestseller"], 340, True, "4.65"),
                    ("Bisibele Bath Bowl", "Traditional Karnataka spiced rice-lentil medley with boondi.", "119.00", None, "veg", True, "medium", ["dairy"], ["veg"], 420, False, "4.45"),
                    ("Strong Filter Coffee Flask (Serves 2)", "Aromatic chicory filter decoction coffee in a hot flask.", "89.00", None, "veg", True, "mild", ["dairy"], ["beverage", "veg"], 140, False, "4.80"),
                ],
            },
        ],
    },
    {
        "name": "Wok & Flame Asian Street (Sample)",
        "slug": "wok-flame-asian-street",
        "description": "Wok-tossed Hakka noodles, dim sums, and Sichuan rice bowls made fresh to order.",
        "cuisine_type": "Chinese & Asian",
        "rating": Decimal("4.40"),
        "rating_count": 395,
        "delivery_time_mins": 26,
        "delivery_fee": Decimal("30.00"),
        "min_order_amount": Decimal("179.00"),
        "tax_rate": Decimal("0.0500"),
        "discount_percent": Decimal("12.00"),
        "discount_cap": Decimal("100.00"),
        "min_discount_order": Decimal("499.00"),
        "is_veg_only": False,
        "image_url": "https://images.unsplash.com/photo-1585032226651-759b368d7246?auto=format&fit=crop&w=900&q=80",
        "address_text": "Tech Park Food Court, Level 1",
        "categories": [
            {
                "name": "Noodles & Rice Bowls",
                "items": [
                    ("Veg Hakka Noodles & Manchurian", "Street-style smoky wok noodles paired with veg manchurian gravy.", "179.00", None, "veg", True, "medium", ["soy", "gluten"], ["veg", "bestseller", "budget"], 580, True, "4.50"),
                    ("Chilli Chicken Fried Rice Bowl", "Aromatic burnt-garlic fried rice topped with diced chilli chicken.", "219.00", "249.00", "non_veg", False, "spicy", ["soy", "gluten"], ["bestseller"], 650, True, "4.60"),
                    ("Schezwan Paneer Rice Bowl", "Spicy Schezwan rice topped with crispy tossed paneer cubes.", "199.00", None, "veg", True, "spicy", ["dairy", "soy"], ["veg"], 590, False, "4.35"),
                ],
            },
            {
                "name": "Momos & Starters",
                "items": [
                    ("Steamed Veg Momos (8 pcs)", "Delicate dumplings filled with cabbage, carrot, and ginger.", "119.00", None, "veg", True, "medium", ["gluten"], ["veg", "budget"], 310, False, "4.45"),
                    ("Kurkure Chicken Momos (6 pcs)", "Crunchy golden-fried chicken dumplings with fiery red dip.", "159.00", None, "non_veg", False, "spicy", ["gluten"], ["starter"], 430, False, "4.55"),
                    ("Honey Chilli Potato", "Crispy potato fingers glazed in sesame honey chilli sauce.", "139.00", None, "vegan", True, "medium", ["sesame"], ["vegan", "veg", "shareable"], 420, False, "4.40"),
                ],
            },
        ],
    },
    {
        "name": "Punjabi Tandoor Express (Sample)",
        "slug": "punjabi-tandoor-express",
        "description": "Hearty North Indian thalis, butter chicken, dal makhani, and stuffed parathas.",
        "cuisine_type": "North Indian",
        "rating": Decimal("4.50"),
        "rating_count": 430,
        "delivery_time_mins": 32,
        "delivery_fee": Decimal("35.00"),
        "min_order_amount": Decimal("199.00"),
        "tax_rate": Decimal("0.0500"),
        "discount_percent": Decimal("15.00"),
        "discount_cap": Decimal("120.00"),
        "min_discount_order": Decimal("549.00"),
        "is_veg_only": False,
        "image_url": "https://images.unsplash.com/photo-1585937421612-70a008356fbe?auto=format&fit=crop&w=900&q=80",
        "address_text": "80 Feet Road, Indiranagar North",
        "categories": [
            {
                "name": "Thalis & Meals",
                "items": [
                    ("Student Deluxe Veg Thali", "Paneer butter masala, dal makhani, 2 rotis, jeera rice & gulab jamun.", "199.00", "229.00", "veg", True, "mild", ["dairy", "gluten"], ["veg", "bestseller"], 720, True, "4.60"),
                    ("Butter Chicken & 2 Naan Combo", "Velvety tomato-butter chicken curry with 2 butter naans.", "259.00", None, "non_veg", False, "mild", ["dairy", "gluten"], ["bestseller"], 780, True, "4.65"),
                    ("Amritsari Chole Kulche", "Tangy spiced chickpeas served with 2 buttery baked kulchas.", "149.00", None, "veg", True, "medium", ["dairy", "gluten"], ["veg", "budget"], 540, False, "4.40"),
                ],
            },
            {
                "name": "Curries & Lassi",
                "items": [
                    ("Dal Makhani & Jeera Rice", "24-hour slow-simmered black lentils with cumin basmati rice.", "169.00", None, "veg", True, "mild", ["dairy"], ["veg"], 560, False, "4.45"),
                    ("Kadai Chicken Half", "Bell pepper and coriander-spiced chicken curry.", "249.00", None, "non_veg", False, "spicy", [], ["curry"], 520, False, "4.35"),
                    ("Mango Sweet Lassi", "Chilled yogurt lassi blended with Alphonso mango pulp.", "89.00", None, "veg", True, "mild", ["dairy"], ["beverage", "veg"], 220, False, "4.55"),
                ],
            },
        ],
    },
    {
        "name": "BurgerCraft & Fries Co. (Sample)",
        "slug": "burgercraft-fries-co",
        "description": "Smashed burgers, crispy peri-peri fries, and student meal boxes.",
        "cuisine_type": "Burgers & Fast Food",
        "rating": Decimal("4.35"),
        "rating_count": 370,
        "delivery_time_mins": 25,
        "delivery_fee": Decimal("25.00"),
        "min_order_amount": Decimal("149.00"),
        "tax_rate": Decimal("0.0500"),
        "discount_percent": Decimal("10.00"),
        "discount_cap": Decimal("90.00"),
        "min_discount_order": Decimal("449.00"),
        "is_veg_only": False,
        "image_url": "https://images.unsplash.com/photo-1568901346375-23c9450c58cd?auto=format&fit=crop&w=900&q=80",
        "address_text": "Campus Circle Plaza, Unit 9",
        "categories": [
            {
                "name": "Craft Burgers",
                "items": [
                    ("Crispy Herb Veg Burger", "Crunchy potato-herb patty, cheddar slice, lettuce, and house mayo.", "129.00", None, "veg", True, "mild", ["dairy", "gluten"], ["veg", "budget"], 460, True, "4.35"),
                    ("Double Smash Chicken Burger", "Two juicy spiced chicken patties with caramelized onions & smoky sauce.", "209.00", "239.00", "non_veg", False, "medium", ["dairy", "gluten"], ["bestseller"], 640, True, "4.55"),
                    ("Nashville Hot Paneer Burger", "Crispy spiced paneer fillet with slaw and jalapeño ranch.", "179.00", None, "veg", True, "spicy", ["dairy", "gluten"], ["veg"], 540, False, "4.45"),
                ],
            },
            {
                "name": "Fries & Wings",
                "items": [
                    ("Peri Peri Loaded Fries", "Golden crinkle fries tossed in peri-peri spice with cheese sauce.", "119.00", None, "veg", True, "medium", ["dairy"], ["veg", "shareable"], 380, False, "4.40"),
                    ("BBQ Chicken Wings (6 pcs)", "Glazed tender chicken wings with garlic ranch dip.", "199.00", None, "non_veg", False, "mild", ["dairy"], ["starter"], 490, False, "4.50"),
                    ("Classic Cold Coffee", "Blended espresso cold coffee topped with chocolate drizzle.", "99.00", None, "veg", True, "mild", ["dairy"], ["beverage", "veg"], 210, False, "4.30"),
                ],
            },
        ],
    },
    {
        "name": "Kathi Roll Republic (Sample)",
        "slug": "kathi-roll-republic",
        "description": "Kolkata-style flaky paratha rolls, quick hostel wraps, and masala chaas.",
        "cuisine_type": "Rolls & Street Food",
        "rating": Decimal("4.42"),
        "rating_count": 290,
        "delivery_time_mins": 18,
        "delivery_fee": Decimal("20.00"),
        "min_order_amount": Decimal("99.00"),
        "tax_rate": Decimal("0.0500"),
        "discount_percent": Decimal("10.00"),
        "discount_cap": Decimal("75.00"),
        "min_discount_order": Decimal("350.00"),
        "is_veg_only": False,
        "image_url": "https://images.unsplash.com/photo-1626700051175-6818013e1d4f?auto=format&fit=crop&w=900&q=80",
        "address_text": "North Hostel Footbridge",
        "categories": [
            {
                "name": "Signature Rolls",
                "items": [
                    ("Double Egg Chicken Tikka Roll", "Flaky lachha paratha wrapped around egg and smoky chicken tikka.", "169.00", None, "non_veg", False, "medium", ["egg", "gluten"], ["bestseller"], 520, True, "4.60"),
                    ("Paneer Bhurji Masala Roll", "Spiced scrambled paneer, pickled onions, and green chutney.", "139.00", None, "veg", True, "medium", ["dairy", "gluten"], ["veg", "bestseller", "budget"], 460, True, "4.50"),
                    ("Aloo Masala Budget Roll", "Crisp spiced potato filling with tangy tamarind & mint chutney.", "89.00", None, "vegan", True, "mild", ["gluten"], ["vegan", "veg", "budget"], 350, False, "4.25"),
                ],
            },
            {
                "name": "Snacks & Drinks",
                "items": [
                    ("Double Chicken Cheese Roll", "Extra chicken chunks melted with cheddar inside toasted paratha.", "199.00", None, "non_veg", False, "medium", ["dairy", "gluten"], ["roll"], 610, False, "4.45"),
                    ("Punjabi Samosa (2 pcs)", "Crisp flaky samosas served with imli and mint chutneys.", "59.00", None, "vegan", True, "medium", ["gluten"], ["vegan", "veg", "budget"], 290, False, "4.35"),
                    ("Jeera Masala Chaas", "Spiced buttermilk with roasted cumin and fresh coriander.", "49.00", None, "veg", True, "mild", ["dairy"], ["beverage", "budget"], 80, False, "4.40"),
                ],
            },
        ],
    },
    {
        "name": "Coastal Spice Shack (Sample)",
        "slug": "coastal-spice-shack",
        "description": "Mangalorean ghee roast, Malabar parotta combos, and coconut curries.",
        "cuisine_type": "Coastal & South",
        "rating": Decimal("4.58"),
        "rating_count": 215,
        "delivery_time_mins": 34,
        "delivery_fee": Decimal("35.00"),
        "min_order_amount": Decimal("199.00"),
        "tax_rate": Decimal("0.0500"),
        "discount_percent": Decimal("15.00"),
        "discount_cap": Decimal("125.00"),
        "min_discount_order": Decimal("599.00"),
        "is_veg_only": False,
        "image_url": "https://images.unsplash.com/photo-1589302168068-964664d93dc0?auto=format&fit=crop&w=900&q=80",
        "address_text": "4th Block, HSR Campus Link",
        "categories": [
            {
                "name": "Coastal Combos",
                "items": [
                    ("Chicken Ghee Roast & 2 Neer Dosa", "Fiery roasted spices in ghee paired with lacy rice crepes.", "259.00", None, "non_veg", False, "spicy", ["dairy"], ["bestseller"], 640, True, "4.70"),
                    ("Malabar Veg Kurma & 2 Parotta", "Coconut-cashew vegetable kurma with flaky Malabar parottas.", "179.00", None, "veg", True, "mild", ["nuts", "gluten"], ["veg"], 560, False, "4.45"),
                    ("Egg Roast & Appam Combo", "Caramelized onion-tomato egg roast with 2 soft hoppers.", "169.00", None, "non_veg", False, "medium", ["egg"], ["combo"], 510, False, "4.50"),
                ],
            },
            {
                "name": "Rice & Sides",
                "items": [
                    ("Kori Rotti Chicken Curry", "Crispy rice wafers served with spiced Mangalorean chicken curry.", "249.00", None, "non_veg", False, "spicy", [], ["specialty"], 620, False, "4.55"),
                    ("Curd Rice with Pomegranate", "Cooling tempered curd rice with mustard seeds and ginger.", "119.00", None, "veg", True, "mild", ["dairy"], ["veg", "budget"], 390, False, "4.40"),
                    ("Tender Coconut Payasam", "Chilled creamy coconut dessert sweetened with jaggery.", "109.00", None, "vegan", True, "mild", ["nuts"], ["dessert", "vegan"], 260, False, "4.60"),
                ],
            },
        ],
    },
    {
        "name": "Midnight Cravings Dessert Bar (Sample)",
        "slug": "midnight-cravings-dessert-bar",
        "description": "Warm Belgian waffles, brownie sundaes, thick shakes, and group dessert boxes.",
        "cuisine_type": "Desserts & Beverages",
        "rating": Decimal("4.65"),
        "rating_count": 340,
        "delivery_time_mins": 22,
        "delivery_fee": Decimal("25.00"),
        "min_order_amount": Decimal("149.00"),
        "tax_rate": Decimal("0.0500"),
        "discount_percent": Decimal("12.00"),
        "discount_cap": Decimal("100.00"),
        "min_discount_order": Decimal("449.00"),
        "is_veg_only": True,
        "image_url": "https://images.unsplash.com/photo-1551024601-bec78aea704b?auto=format&fit=crop&w=900&q=80",
        "address_text": "Campus High Street, Ground Floor",
        "categories": [
            {
                "name": "Waffles & Brownies",
                "items": [
                    ("Belgian Dark Chocolate Waffle", "Crisp golden waffle drenched in molten 55% dark chocolate.", "159.00", None, "veg", True, "mild", ["dairy", "gluten"], ["veg", "bestseller", "dessert"], 450, True, "4.75"),
                    ("Hot Fudge Brownie Sundae", "Warm walnut chocolate brownie topped with vanilla bean scoop.", "179.00", None, "veg", True, "mild", ["dairy", "gluten", "nuts"], ["veg", "dessert"], 520, True, "4.65"),
                    ("Mini Pancake Box (12 pcs)", "Shareable fluffy mini pancakes with Nutella and white chocolate.", "219.00", None, "veg", True, "mild", ["dairy", "gluten", "nuts"], ["veg", "shareable"], 610, False, "4.60"),
                ],
            },
            {
                "name": "Thick Shakes",
                "items": [
                    ("Oreo Crumble Thick Shake", "Creamy milkshake blended with crushed Oreo cookies.", "139.00", None, "veg", True, "mild", ["dairy", "gluten"], ["beverage", "veg"], 380, False, "4.55"),
                    ("KitKat Crunch Shake", "Rich chocolate shake topped with crispy wafer crumble.", "149.00", None, "veg", True, "mild", ["dairy", "gluten"], ["beverage", "veg"], 400, False, "4.50"),
                    ("Classic Lemon Iced Tea", "Chilled brewed black tea with fresh lemon zest.", "89.00", None, "vegan", True, "mild", [], ["beverage", "vegan", "budget"], 110, False, "4.35"),
                ],
            },
        ],
    },
]


def seed_database(db: Session) -> dict:
    settings = get_settings()
    existing_admin = db.query(User).filter(User.email == "admin@groupbite.in").first()
    if existing_admin:
        return {"seeded": False, "message": "Database already seeded"}

    # 1. Seed Demo Users (Admin, Group Admin, 5 Students)
    users_spec = [
        ("Platform Admin", "admin@groupbite.in", "Admin@123", "platform_admin", "GroupBite HQ", "Admin Office", "veg", "medium", ["North Indian", "Healthy Bowls"], []),
        ("Arjun Mehta", "arjun@groupbite.in", "Student@123", "group_admin", "National Institute of Tech", "Hostel Block B - Room 204", "non_veg", "spicy", ["Biryani", "North Indian", "Pizza & Italian"], []),
        ("Priya Sharma", "priya@groupbite.in", "Student@123", "student", "National Institute of Tech", "Girls Hostel A - Room 112", "veg", "medium", ["South Indian", "Healthy Bowls", "Desserts & Beverages"], ["peanuts"]),
        ("Rahul Verma", "rahul@groupbite.in", "Student@123", "student", "National Institute of Tech", "Hostel Block B - Room 208", "non_veg", "medium", ["Burgers & Fast Food", "Chinese & Asian"], []),
        ("Sneha Iyer", "sneha@groupbite.in", "Student@123", "student", "National Institute of Tech", "Girls Hostel A - Room 305", "veg", "mild", ["South Indian", "Pizza & Italian"], ["nuts"]),
        ("Vikram Nair", "vikram@groupbite.in", "Student@123", "student", "National Institute of Tech", "Hostel Block C - Room 101", "non_veg", "spicy", ["Biryani", "Coastal & South"], []),
        ("Ananya Das", "ananya@groupbite.in", "Student@123", "student", "National Institute of Tech", "Hostel Block D - Room 409", "vegan", "medium", ["Healthy Bowls", "Rolls & Street Food"], ["dairy"]),
    ]

    users_by_email: dict[str, User] = {}
    for full_name, email, pwd, role, college, hostel, diet, spice, cuisines, allergies in users_spec:
        u = User(
            full_name=full_name,
            email=email,
            password_hash=hash_password(pwd),
            role=role,
            is_active=True,
        )
        db.add(u)
        db.flush()
        db.add(
            UserProfile(
                user_id=u.id,
                college_name=college,
                phone_number="+91-9876543210",
                hostel_or_area=hostel,
                bio=f"{role.replace('_', ' ').title()} at {college}",
                monthly_budget=Decimal("4500.00"),
            )
        )
        db.add(
            UserPreference(
                user_id=u.id,
                dietary_type=diet,
                spice_level=spice,
                favorite_cuisines=cuisines,
                favorite_categories=["Combos", "Bowls"],
                allergies=allergies,
                disliked_ingredients=[],
                favorite_restaurant_ids=[],
                preferred_budget_per_meal=Decimal("220.00"),
            )
        )
        db.add(
            Address(
                user_id=u.id,
                label="Hostel Room",
                street=college,
                hostel_block=hostel,
                landmark="Main Campus Gate",
                city="Bengaluru",
                pincode="560064",
                is_default=True,
            )
        )
        users_by_email[email] = u

    # 2. Seed 10 Sample Restaurants & 60 Menu Items
    seeded_restaurants: list[Restaurant] = []
    biryani_items: list[MenuItem] = []
    dosa_items: list[MenuItem] = []

    for r_data in SAMPLE_RESTAURANTS:
        restaurant = Restaurant(
            name=r_data["name"],
            slug=r_data["slug"],
            description=r_data["description"],
            cuisine_type=r_data["cuisine_type"],
            rating=r_data["rating"],
            rating_count=r_data["rating_count"],
            delivery_time_mins=r_data["delivery_time_mins"],
            delivery_fee=r_data["delivery_fee"],
            min_order_amount=r_data["min_order_amount"],
            tax_rate=r_data["tax_rate"],
            discount_percent=r_data["discount_percent"],
            discount_cap=r_data["discount_cap"],
            min_discount_order=r_data["min_discount_order"],
            is_veg_only=r_data["is_veg_only"],
            is_open=True,
            is_sample_data=True,
            image_url=r_data["image_url"],
            address_text=r_data["address_text"],
        )
        db.add(restaurant)
        db.flush()
        seeded_restaurants.append(restaurant)

        for idx, cat_data in enumerate(r_data["categories"]):
            category = MenuCategory(
                restaurant_id=restaurant.id,
                name=cat_data["name"],
                description=f"{cat_data['name']} from {r_data['name']}",
                display_order=idx,
            )
            db.add(category)
            db.flush()

            for item_tuple in cat_data["items"]:
                (
                    i_name,
                    i_desc,
                    i_price,
                    i_orig,
                    i_diet,
                    i_veg,
                    i_spice,
                    i_allergens,
                    i_tags,
                    i_cal,
                    i_best,
                    i_rating,
                ) = item_tuple
                mi = MenuItem(
                    restaurant_id=restaurant.id,
                    category_id=category.id,
                    name=i_name,
                    description=i_desc,
                    price=Decimal(i_price),
                    original_price=Decimal(i_orig) if i_orig else None,
                    dietary_type=i_diet,
                    is_veg=i_veg,
                    spice_level=i_spice,
                    allergens=i_allergens,
                    tags=i_tags,
                    calories=i_cal,
                    is_available=True,
                    is_bestseller=i_best,
                    rating=Decimal(i_rating),
                    image_url=r_data["image_url"],
                    prep_time_mins=20,
                )
                db.add(mi)
                db.flush()
                if r_data["slug"] == "spice-route-biryani-house":
                    biryani_items.append(mi)
                if r_data["slug"] == "dosa-plaza-filter-coffee":
                    dosa_items.append(mi)

    # 3. Seed an Active Sample Group + Shared Cart
    arjun = users_by_email["arjun@groupbite.in"]
    priya = users_by_email["priya@groupbite.in"]
    rahul = users_by_email["rahul@groupbite.in"]
    sneha = users_by_email["sneha@groupbite.in"]

    spice_route = seeded_restaurants[0]
    dosa_plaza = seeded_restaurants[3]

    active_group = Group(
        name="Hostel Block-B Friday Feast",
        description="End-of-week dinner order for Block B & Girls Hostel A friends!",
        creator_id=arjun.id,
        restaurant_id=spice_route.id,
        max_members=8,
        total_budget=Decimal("1200.00"),
        individual_budget_limit=Decimal("300.00"),
        delivery_location="Hostel Block B Main Lobby",
        order_deadline=datetime.now(timezone.utc) + timedelta(hours=4),
        status="open",
        is_locked=False,
        invitation_code="CAMPUS24",
        split_method="proportional",
    )
    db.add(active_group)
    db.flush()

    for member_user, m_role, note in [
        (arjun, "admin", "Loves spicy biryani"),
        (priya, "member", "Strictly vegetarian, no peanuts"),
        (rahul, "member", "Non-veg, medium spice"),
        (sneha, "member", "Vegetarian, mild spice"),
    ]:
        db.add(
            GroupMember(
                group_id=active_group.id,
                user_id=member_user.id,
                role=m_role,
                individual_budget=Decimal("300.00"),
                dietary_note=note,
                status="active",
            )
        )

    db.add(
        GroupInvitation(
            group_id=active_group.id,
            code="CAMPUS24",
            created_by=arjun.id,
            invite_url=f"{settings.NEXT_PUBLIC_APP_URL}/groups?code=CAMPUS24",
            expires_at=datetime.now(timezone.utc) + timedelta(days=3),
            max_uses=50,
            use_count=3,
            is_active=True,
        )
    )

    cart = Cart(group_id=active_group.id, restaurant_id=spice_route.id, status="active")
    db.add(cart)
    db.flush()

    db.add(
        CartItem(
            cart_id=cart.id,
            group_id=active_group.id,
            user_id=arjun.id,
            menu_item_id=biryani_items[0].id,
            quantity=1,
            unit_price=biryani_items[0].price,
            special_instructions="Extra raita please",
        )
    )
    db.add(
        CartItem(
            cart_id=cart.id,
            group_id=active_group.id,
            user_id=priya.id,
            menu_item_id=biryani_items[1].id,
            quantity=1,
            unit_price=biryani_items[1].price,
            special_instructions="Less oil",
        )
    )

    # 4. Seed 1 Completed Historical Group Order for Analytics & Order History
    past_group = Group(
        name="Late-Night Hackathon Breakfast",
        description="Completed sample group order from Dosa Plaza.",
        creator_id=priya.id,
        restaurant_id=dosa_plaza.id,
        max_members=6,
        total_budget=Decimal("600.00"),
        individual_budget_limit=Decimal("200.00"),
        delivery_location="Innovation Lab, Ground Floor",
        status="ordered",
        is_locked=True,
        invitation_code="HACK88",
        split_method="equal",
    )
    db.add(past_group)
    db.flush()
    db.add(GroupMember(group_id=past_group.id, user_id=priya.id, role="admin", status="active"))
    db.add(GroupMember(group_id=past_group.id, user_id=arjun.id, role="member", status="active"))
    db.add(GroupMember(group_id=past_group.id, user_id=rahul.id, role="member", status="active"))

    # Subtotal: 129 + 159 + 99 = 387.00; Discount (10% above 349) = 38.70; Tax 5% on (387-38.70=348.30)=17.42; Delivery=20.00 -> Total=385.72
    past_order = Order(
        order_number="GB-2026-1001",
        group_id=past_group.id,
        restaurant_id=dosa_plaza.id,
        created_by=priya.id,
        delivery_location="Innovation Lab, Ground Floor",
        split_method="equal",
        items_subtotal=Decimal("387.00"),
        discount_amount=Decimal("38.70"),
        delivery_fee=Decimal("20.00"),
        tax_amount=Decimal("17.42"),
        total_amount=Decimal("385.72"),
        status="delivered",
        estimated_delivery_mins=20,
        is_simulated=True,
    )
    db.add(past_order)
    db.flush()

    for u, item in [(priya, dosa_items[0]), (arjun, dosa_items[1]), (rahul, dosa_items[3])]:
        db.add(
            OrderItem(
                order_id=past_order.id,
                user_id=u.id,
                menu_item_id=item.id,
                item_name=item.name,
                restaurant_name=dosa_plaza.name,
                is_veg=item.is_veg,
                quantity=1,
                unit_price=item.price,
                total_price=item.price,
            )
        )

    for ev_status, ev_title, ev_desc in [
        ("confirmed", "Group Order Confirmed", "All 3 members finalized the group cart."),
        ("preparing", "Kitchen Preparing Order", "Dosa Plaza started preparing your fresh dosas."),
        ("ready", "Packed & Ready", "Order packed and handed to campus runner."),
        ("out_for_delivery", "Out for Delivery", "Runner is heading to Innovation Lab."),
        ("delivered", "Delivered (Demo)", "Order delivered and bills settled."),
    ]:
        db.add(
            OrderEvent(
                order_id=past_order.id,
                status=ev_status,
                title=ev_title,
                description=ev_desc,
                actor_id=priya.id,
            )
        )

    payment = Payment(
        order_id=past_order.id,
        user_id=priya.id,
        amount=Decimal("385.72"),
        currency="INR",
        method="simulated_online",
        status="paid",
        provider_order_id="sim_order_1001",
        provider_payment_id="sim_pay_1001",
        is_simulated=True,
        metadata_json={"note": "Seeded simulated transaction"},
    )
    db.add(payment)
    db.flush()

    alloc_specs = [
        (priya, Decimal("129.00"), Decimal("12.90"), Decimal("6.67"), Decimal("5.81"), Decimal("128.58")),
        (arjun, Decimal("159.00"), Decimal("15.90"), Decimal("6.67"), Decimal("5.81"), Decimal("155.58")),
        (rahul, Decimal("99.00"), Decimal("9.90"), Decimal("6.66"), Decimal("5.80"), Decimal("101.56")),
    ]
    for u, sub, disc, deliv, tax, final in alloc_specs:
        db.add(
            PaymentAllocation(
                order_id=past_order.id,
                user_id=u.id,
                payment_id=payment.id,
                item_subtotal=sub,
                discount_share=disc,
                delivery_share=deliv,
                tax_share=tax,
                extra_charges=Decimal("0.00"),
                final_amount=final,
                status="paid",
            )
        )

    # 5. Seed Welcome Notifications
    for u in [arjun, priya, rahul, sneha]:
        db.add(
            Notification(
                user_id=u.id,
                group_id=active_group.id,
                title="Welcome to GroupBite AI!",
                message="You are in 'Hostel Block-B Friday Feast' (Code: CAMPUS24). Add items or try the AI Budget Optimizer!",
                type="group",
                link_url=f"/group/{active_group.id}",
            )
        )

    db.commit()
    return {"seeded": True, "restaurants": len(seeded_restaurants), "users": len(users_spec)}


if __name__ == "__main__":
    session = SessionLocal()
    try:
        result = seed_database(session)
        print(result)
    finally:
        session.close()
