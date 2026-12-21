from sqlalchemy.orm import Session

from .models import MenuItem, Restaurant

CATALOG = [
    {
        "id": "r_night_kitchen",
        "name": "Hostel Night Kitchen",
        "cuisine": "Street food, rolls, chai",
        "rating": 44,
        "eta_mins": 22,
        "distance_km_x10": 8,
        "veg_only": False,
        "image_url": "https://images.unsplash.com/photo-1601050690597-df0568f70950?w=1200&q=80",
        "delivery_paise": 3900,
        "items": [
            ("nk_veg_roll", "Paneer Tikka Roll", "Toasted roomali with mint chutney.", "Rolls", 9900, True, False, "medium", "value,onion"),
            ("nk_chicken_roll", "Chicken Kathi Roll", "Kolkata-style egg-fried wrap.", "Rolls", 12900, False, False, "medium", "value,egg"),
            ("nk_maggi", "Masala Maggi Bowl", "Hostel classic, extra veg.", "Late night", 5900, True, False, "mild", "value"),
            ("nk_samosa", "Samosa Chat Duo", "Two samosas, curd and sev.", "Snacks", 6900, True, True, "mild", "value,share"),
            ("nk_chai", "Cutting Chai (2 cups)", "Ginger chai for the group.", "Drinks", 4900, True, True, "mild", "value,share"),
            ("nk_egg_bhurji", "Bun + Egg Bhurji", "Buttery pav, pepper bhurji.", "Late night", 8900, False, False, "medium", "egg"),
        ],
    },
    {
        "id": "r_biryani_bowl",
        "name": "Biryani Bowl Co.",
        "cuisine": "Hyderabadi, kebabs",
        "rating": 46,
        "eta_mins": 35,
        "distance_km_x10": 21,
        "veg_only": False,
        "image_url": "https://images.unsplash.com/photo-1563379091339-03b21ab4a4f8?w=1200&q=80",
        "delivery_paise": 4900,
        "items": [
            ("bb_veg_biryani", "Veg Dum Biryani (mini)", "Saffron rice, mirchi ka salan.", "Biryani", 14900, True, False, "medium", "combo"),
            ("bb_chicken_biryani", "Chicken Dum Biryani (mini)", "Bone-in dum, raita.", "Biryani", 17900, False, False, "medium", "combo"),
            ("bb_egg_biryani", "Egg Biryani", "Soft eggs, fried onions.", "Biryani", 13900, False, False, "medium", "egg,onion"),
            ("bb_kebab", "Chicken Seekh Kebab", "Two skewers.", "Starters", 15900, False, True, "hot", ""),
            ("bb_raita", "Burani Raita", "Garlic yogurt.", "Sides", 4900, True, True, "mild", "garlic,share"),
            ("bb_mirchi", "Mirchi Bajji", "Stuffed chilli fritters.", "Starters", 7900, True, True, "hot", "share"),
        ],
    },
    {
        "id": "r_pizza_commons",
        "name": "Pizza Commons",
        "cuisine": "Pizza, garlic bread",
        "rating": 43,
        "eta_mins": 28,
        "distance_km_x10": 14,
        "veg_only": False,
        "image_url": "https://images.unsplash.com/photo-1513104890138-7c749659a591?w=1200&q=80",
        "delivery_paise": 4500,
        "items": [
            ("pc_margherita", "Margherita Personal", "San Marzano, basil.", "Pizza", 12900, True, False, "mild", "value"),
            ("pc_farmhouse", "Farmhouse Personal", "Capsicum, onion, corn.", "Pizza", 15900, True, False, "mild", "onion"),
            ("pc_pepperoni", "Pepperoni Personal", "Classic pork-free pepperoni.", "Pizza", 18900, False, False, "medium", ""),
            ("pc_garlic", "Cheesy Garlic Bread", "Shareable side.", "Sides", 8900, True, True, "mild", "garlic,share"),
            ("pc_coke", "Chilled Coke 750ml", "Shareable.", "Drinks", 6900, True, True, "mild", "share"),
            ("pc_pasta", "Arrabbiata Pasta", "Penner, chilli flake.", "Mains", 14900, True, False, "hot", "garlic"),
        ],
    },
    {
        "id": "r_green_leaf",
        "name": "Green Leaf Mess",
        "cuisine": "South Indian, thalis",
        "rating": 45,
        "eta_mins": 25,
        "distance_km_x10": 11,
        "veg_only": True,
        "image_url": "https://images.unsplash.com/photo-1668236543090-82eba5ee5976?w=1200&q=80",
        "delivery_paise": 2900,
        "items": [
            ("gl_mini_thali", "Mini Veg Thali", "Rice, sambar, two veg, curd.", "Thali", 11900, True, False, "mild", "combo,value"),
            ("gl_full_thali", "Full Mess Thali", "Plus sweet and papad.", "Thali", 14900, True, False, "mild", "combo"),
            ("gl_dosa", "Masala Dosa", "Crisp, potato palya.", "Tiffin", 8900, True, False, "mild", "value,onion"),
            ("gl_idli", "Idli Sambar (3)", "Steamed, extra chutney.", "Tiffin", 6900, True, False, "mild", "value"),
            ("gl_filter", "Filter Coffee", "Dakshin filter.", "Drinks", 3900, True, False, "mild", "value"),
            ("gl_curd_rice", "Curd Rice Bowl", "Tempered, pomegranate.", "Mains", 7900, True, False, "mild", "value"),
        ],
    },
    {
        "id": "r_dragon_wok",
        "name": "Dragon Wok",
        "cuisine": "Indo-Chinese",
        "rating": 42,
        "eta_mins": 32,
        "distance_km_x10": 18,
        "veg_only": False,
        "image_url": "https://images.unsplash.com/photo-1585032226651-759b368d7246?w=1200&q=80",
        "delivery_paise": 4400,
        "items": [
            ("dw_veg_fried", "Veg Fried Rice", "Wok hei, spring onion.", "Rice", 10900, True, False, "mild", "onion,value"),
            ("dw_chicken_fried", "Chicken Fried Rice", "Egg and chicken.", "Rice", 13900, False, False, "mild", "egg"),
            ("dw_manchurian", "Gobi Manchurian", "Dry, chilli garlic.", "Starters", 11900, True, True, "hot", "garlic,share"),
            ("dw_chilli_chicken", "Chilli Chicken Dry", "Campus favourite.", "Starters", 16900, False, True, "hot", "garlic"),
            ("dw_hakka", "Veg Hakka Noodles", "Tossed veg.", "Noodles", 11900, True, False, "mild", "onion,value"),
            ("dw_soup", "Sweet Corn Soup", "Light starter.", "Starters", 7900, True, False, "mild", "value"),
        ],
    },
    {
        "id": "r_burger_lab",
        "name": "Burger Lab",
        "cuisine": "Burgers, fries",
        "rating": 44,
        "eta_mins": 24,
        "distance_km_x10": 9,
        "veg_only": False,
        "image_url": "https://images.unsplash.com/photo-1550547660-d9450f859349?w=1200&q=80",
        "delivery_paise": 4100,
        "items": [
            ("bl_aloo", "Aloo Tikki Burger", "Desi patty, mint mayo.", "Burgers", 8900, True, False, "mild", "value"),
            ("bl_paneer", "Crispy Paneer Burger", "Tandoori mayo.", "Burgers", 12900, True, False, "medium", ""),
            ("bl_chicken", "Classic Chicken Burger", "Soft bun, pickle.", "Burgers", 14900, False, False, "medium", ""),
            ("bl_fries", "Loaded Fries", "Cheese and peri peri.", "Sides", 9900, True, True, "medium", "share"),
            ("bl_shake", "Cold Coffee Shake", "Campus caffeine.", "Drinks", 8900, True, False, "mild", ""),
            ("bl_combo", "Value Burger Combo", "Burger + fries + drink.", "Combos", 16900, True, False, "mild", "combo,value"),
        ],
    },
]


def seed_catalog(db: Session) -> None:
    if db.query(Restaurant).count() > 0:
        return
    for restaurant in CATALOG:
        db.add(
            Restaurant(
                id=restaurant["id"],
                name=restaurant["name"],
                cuisine=restaurant["cuisine"],
                rating=restaurant["rating"],
                eta_mins=restaurant["eta_mins"],
                distance_km_x10=restaurant["distance_km_x10"],
                veg_only=restaurant["veg_only"],
                image_url=restaurant["image_url"],
                source="simulated",
                availability="OPEN",
                delivery_paise=restaurant["delivery_paise"],
            )
        )
        for item in restaurant["items"]:
            db.add(
                MenuItem(
                    id=item[0],
                    restaurant_id=restaurant["id"],
                    name=item[1],
                    description=item[2],
                    category=item[3],
                    price_paise=item[4],
                    is_veg=item[5],
                    shareable=item[6],
                    spice=item[7],
                    tags=item[8],
                )
            )
    db.commit()
