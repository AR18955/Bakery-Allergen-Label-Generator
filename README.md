# Bakery Allergen Label Generator

A Python (Tkinter) desktop app that helps bakeries create product labels with allergen warnings.

## Features

- Barcode lookup using Open Food Facts (typed, USB scanner or camera)
- Manual product entry
- Allergen detection: Gluten, Milk, Eggs, Peanuts, Tree Nuts, Soy, Sesame
- Live label preview with best-before date
- Option to show the full ingredient list on the label
- Print / export labels
- Products saved locally, so saved barcodes also work offline

## How to Run

```bash
git clone https://github.com/AR18955/Bakery-Allergen-Label-Generator.git
cd Bakery-Allergen-Label-Generator/Project_genAi
python app.py
```

Requires Python 3. Camera scanning may need extra libraries (see `product_lookup.py`).

## Project Structure

| File | Purpose |
|------|---------|
| `app.py` | User interface and main app |
| `allergens.py` | Allergen detection |
| `product_lookup.py` | Barcode lookup and camera scanning |
| `products.json` | Saved products |
| `label.html` | Exported label |

## Disclaimer

Allergen detection is automatic and may miss allergens. Open Food Facts data is added by the community and may be incomplete or wrong. Always check the original packaging before printing a label.

## Data Source

Product data comes from [Open Food Facts](https://world.openfoodfacts.org), available under the Open Database License (ODbL).

## Author

Ali Aftab ([@AR18955](https://github.com/AR18955))
