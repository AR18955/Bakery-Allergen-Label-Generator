# Allergen keywords. Naye keywords yahan add kar sakte hain.
ALLERGENS = {
    "Gluten": ["wheat", "flour", "maida", "atta", "barley", "rye", "oats", "semolina", "suji", "bread", "biscuit"],
    "Milk": ["milk", "butter", "cream", "cheese", "yogurt", "dahi", "ghee", "whey", "khoya", "condensed"],
    "Eggs": ["egg", "eggs", "mayonnaise", "meringue"],
    "Peanuts": ["peanut", "peanuts", "groundnut"],
    "Tree Nuts": ["almond", "walnut", "cashew", "pistachio", "hazelnut", "pecan", "badam", "kaju", "pista", "akhrot"],
    "Soy": ["soy", "soya", "soybean", "lecithin"],
    "Sesame": ["sesame", "til", "tahini"],
}


def detect_allergens(ingredients_text):
    """Ingredients text se allergens ki list wapis karta hai."""
    text = ingredients_text.lower()
    found = []
    for allergen, keywords in ALLERGENS.items():
        if any(word in text for word in keywords):
            found.append(allergen)
    return found