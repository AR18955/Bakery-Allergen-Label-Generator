import html
import json
import os
import sys
import tkinter as tk
import webbrowser
from datetime import date, timedelta
from tkinter import ttk, messagebox

from allergens import detect_allergens
from product_lookup import lookup_barcode, scan_with_camera

# Data and label files are stored next to the app (or next to the .exe)
BASE_DIR = os.path.dirname(
    sys.executable if getattr(sys, "frozen", False) else os.path.abspath(__file__)
)
DATA_FILE = os.path.join(BASE_DIR, "products.json")
LABEL_FILE = os.path.join(BASE_DIR, "label.html")

# Colors
BG = "#FFF8F0"
CARD = "#FFFFFF"
BROWN = "#5B3A29"
ACCENT = "#E07A3F"
ACCENT_DARK = "#C4642B"
TEXT = "#3A2A20"
MUTED = "#8A7A70"
BORDER = "#E6D8CA"
GREEN = "#2E8B57"
DANGER = "#C0392B"

CHIP_COLORS = {
    "Gluten": "#D98E04",
    "Milk": "#2F80C0",
    "Eggs": "#E0A100",
    "Peanuts": "#A0522D",
    "Tree Nuts": "#7B4B2A",
    "Soy": "#5E8C31",
    "Sesame": "#8E6BBF",
}


def load_products():
    if os.path.exists(DATA_FILE):
        try:
            with open(DATA_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except (json.JSONDecodeError, OSError):
            return {}
    return {}


def save_products(products):
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(products, f, indent=2, ensure_ascii=False)


class ScrollFrame(tk.Frame):
    """A frame with a vertical scrollbar. Put widgets inside self.inner."""

    def __init__(self, parent, bg="white"):
        super().__init__(parent, bg=bg)
        self.canvas = tk.Canvas(self, bg=bg, highlightthickness=0)
        self.scrollbar = ttk.Scrollbar(self, orient="vertical", command=self.canvas.yview)
        self.inner = tk.Frame(self.canvas, bg=bg)
        self.window = self.canvas.create_window((0, 0), window=self.inner, anchor="nw")
        self.canvas.configure(yscrollcommand=self.scrollbar.set)
        self.canvas.pack(side="left", fill="both", expand=True)
        self.scrollbar.pack(side="right", fill="y")

        self.inner.bind(
            "<Configure>",
            lambda e: self.canvas.configure(scrollregion=self.canvas.bbox("all")),
        )
        self.canvas.bind(
            "<Configure>", lambda e: self.canvas.itemconfig(self.window, width=e.width)
        )
        self.canvas.bind_all("<MouseWheel>", self._on_wheel, add="+")

    def _on_wheel(self, event):
        widget = self.winfo_containing(event.x_root, event.y_root)
        if widget is not None and str(widget).startswith(str(self)):
            self.canvas.yview_scroll(int(-event.delta / 120), "units")


class AllergenApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Bakery Allergen Label Generator")
        self.root.geometry("1000x740")
        self.root.minsize(900, 680)
        self.root.configure(bg=BG)
        self.products = load_products()
        self.show_ing = tk.BooleanVar(value=False)

        self.setup_styles()
        self.build_header()
        self.build_statusbar()
        self.build_body()
        self.refresh_list()
        self.render_preview()

    # ---------- styles ----------
    def setup_styles(self):
        style = ttk.Style()
        style.theme_use("clam")
        style.configure(
            "Accent.TButton", background=ACCENT, foreground="white",
            font=("Segoe UI", 10, "bold"), padding=(14, 8), borderwidth=0,
        )
        style.map("Accent.TButton", background=[("active", ACCENT_DARK)])
        style.configure(
            "Soft.TButton", background="#F1E4D6", foreground=BROWN,
            font=("Segoe UI", 10, "bold"), padding=(14, 8), borderwidth=0,
        )
        style.map("Soft.TButton", background=[("active", "#E8D5C0")])
        style.configure(
            "Danger.TButton", background="#F8E1DE", foreground=DANGER,
            font=("Segoe UI", 9, "bold"), padding=(10, 6), borderwidth=0,
        )
        style.map("Danger.TButton", background=[("active", "#F2CBC6")])

    # ---------- layout ----------
    def build_header(self):
        header = tk.Frame(self.root, bg=BROWN, height=70)
        header.pack(fill="x")
        header.pack_propagate(False)
        tk.Label(
            header, text="🥐  Bakery Allergen Label Generator",
            bg=BROWN, fg="white", font=("Segoe UI", 18, "bold"),
        ).pack(side="left", padx=24)
        tk.Label(
            header, text="Safe labels for your customers",
            bg=BROWN, fg="#E9CDB5", font=("Segoe UI", 10),
        ).pack(side="right", padx=24)

    def card(self, parent, **pack_opts):
        frame = tk.Frame(
            parent, bg=CARD, highlightthickness=1, highlightbackground=BORDER
        )
        frame.pack(**pack_opts)
        return frame

    def build_body(self):
        body = tk.Frame(self.root, bg=BG)
        body.pack(fill="both", expand=True, padx=20, pady=16)

        # ---- left: saved products ----
        left = self.card(body, side="left", fill="y", padx=(0, 16))
        tk.Label(
            left, text="Saved Products", bg=CARD, fg=BROWN,
            font=("Segoe UI", 12, "bold"),
        ).pack(anchor="w", padx=14, pady=(14, 6))

        self.listbox = tk.Listbox(
            left, width=28, bd=0, relief="flat", highlightthickness=0,
            bg="#FFFDFB", fg=TEXT, font=("Segoe UI", 11),
            selectbackground=ACCENT, selectforeground="white",
            activestyle="none",
        )
        self.listbox.pack(fill="both", expand=True, padx=14, pady=4)
        self.listbox.bind("<<ListboxSelect>>", self.load_selected)

        ttk.Button(
            left, text="🗑  Delete Selected", style="Danger.TButton",
            command=self.delete_product,
        ).pack(fill="x", padx=14, pady=14)

        # ---- right ----
        right = tk.Frame(body, bg=BG)
        right.pack(side="left", fill="both", expand=True)

        # form card
        form = self.card(right, fill="x")
        inner = tk.Frame(form, bg=CARD)
        inner.pack(fill="x", padx=18, pady=14)

        # barcode row
        self.field_label(inner, "Barcode (type, USB scanner, or camera)")
        bar_row = tk.Frame(inner, bg=CARD)
        bar_row.pack(fill="x", pady=(2, 12))
        self.barcode_entry = self.make_entry(bar_row)
        self.barcode_entry.pack(side="left", fill="x", expand=True)
        self.barcode_entry.bind("<Return>", lambda e: self.lookup_barcode_ui())
        ttk.Button(
            bar_row, text="🔍  Lookup", style="Accent.TButton",
            command=self.lookup_barcode_ui,
        ).pack(side="left", padx=(8, 0))
        ttk.Button(
            bar_row, text="📷  Scan with Camera", style="Soft.TButton",
            command=self.scan_ui,
        ).pack(side="left", padx=(8, 0))

        self.field_label(inner, "Product Name")
        self.name_entry = self.make_entry(inner)
        self.name_entry.pack(fill="x", pady=(2, 10))

        self.field_label(inner, "Ingredients (used to detect allergens)")
        ing_row = tk.Frame(inner, bg=CARD)
        ing_row.pack(fill="x", pady=(2, 10))
        self.ing_text = tk.Text(
            ing_row, height=3, font=("Segoe UI", 11), wrap="word", relief="flat",
            bg="#FFFDFB", fg=TEXT, highlightthickness=1,
            highlightbackground=BORDER, highlightcolor=ACCENT, padx=8, pady=6,
        )
        ing_scroll = ttk.Scrollbar(ing_row, orient="vertical", command=self.ing_text.yview)
        self.ing_text.configure(yscrollcommand=ing_scroll.set)
        self.ing_text.pack(side="left", fill="x", expand=True)
        ing_scroll.pack(side="right", fill="y")

        row = tk.Frame(inner, bg=CARD)
        row.pack(fill="x")
        tk.Label(
            row, text="Best Before (days):", bg=CARD, fg=MUTED,
            font=("Segoe UI", 10),
        ).pack(side="left")
        self.days_entry = self.make_entry(row, width=6)
        self.days_entry.insert(0, "3")
        self.days_entry.pack(side="left", padx=8)
        tk.Checkbutton(
            row, text="Show full ingredients on label", variable=self.show_ing,
            command=self.render_preview, bg=CARD, fg=TEXT, activebackground=CARD,
            selectcolor="white", font=("Segoe UI", 10),
        ).pack(side="left", padx=20)

        # live preview
        self.name_entry.bind("<KeyRelease>", lambda e: self.render_preview())
        self.ing_text.bind("<KeyRelease>", lambda e: self.render_preview())
        self.days_entry.bind("<KeyRelease>", lambda e: self.render_preview())

        # buttons
        btns = tk.Frame(right, bg=BG)
        btns.pack(fill="x", pady=12)
        ttk.Button(btns, text="💾  Save Product", style="Accent.TButton",
                   command=self.save_product).pack(side="left", padx=(0, 8))
        ttk.Button(btns, text="🖨  Print / Export", style="Accent.TButton",
                   command=self.export_label).pack(side="left", padx=(0, 8))
        ttk.Button(btns, text="✨  New / Clear", style="Soft.TButton",
                   command=self.clear).pack(side="left")

        # preview card (scrollable)
        tk.Label(
            right, text="Label Preview", bg=BG, fg=BROWN,
            font=("Segoe UI", 12, "bold"),
        ).pack(anchor="w")
        border = tk.Frame(
            right, bg="white", highlightthickness=2, highlightbackground=BROWN
        )
        border.pack(fill="both", expand=True, pady=(6, 0))
        self.preview_scroll = ScrollFrame(border)
        self.preview_scroll.pack(fill="both", expand=True)
        self.preview = self.preview_scroll.inner

    def build_statusbar(self):
        self.status = tk.Label(
            self.root, text="Ready", bg="#F1E4D6", fg=BROWN, anchor="w",
            font=("Segoe UI", 9), padx=14, pady=5,
        )
        self.status.pack(fill="x", side="bottom")

    # ---------- small helpers ----------
    def field_label(self, parent, text):
        tk.Label(
            parent, text=text, bg=CARD, fg=MUTED, font=("Segoe UI", 10, "bold")
        ).pack(anchor="w")

    def make_entry(self, parent, **kw):
        return tk.Entry(
            parent, font=("Segoe UI", 11), relief="flat", bg="#FFFDFB", fg=TEXT,
            highlightthickness=1, highlightbackground=BORDER,
            highlightcolor=ACCENT, **kw,
        )

    def set_status(self, msg):
        self.status.config(text=msg)

    def refresh_list(self):
        self.listbox.delete(0, tk.END)
        for name in sorted(self.products):
            self.listbox.insert(tk.END, "  " + name)

    def get_form(self):
        name = self.name_entry.get().strip()
        ingredients = self.ing_text.get("1.0", tk.END).strip()
        days = self.days_entry.get().strip() or "3"
        return name, ingredients, days

    def best_before(self, days):
        try:
            return date.today() + timedelta(days=int(days))
        except ValueError:
            return date.today() + timedelta(days=3)

    def find_local(self, code):
        """Finds a saved product by barcode. Returns (name, data) or None."""
        for name, data in self.products.items():
            if data.get("barcode") == code:
                return name, data
        return None

    def auto_save(self, code, name, ingredients):
        """Adds an online result to the local database. Returns the saved name."""
        name = name or f"Product {code}"
        existing = self.products.get(name)
        if existing and existing.get("barcode") not in ("", None, code):
            name = f"{name} ({code[-4:]})"  # same name, different product
        days = self.days_entry.get().strip() or "3"
        self.products[name] = {"ingredients": ingredients, "days": days, "barcode": code}
        save_products(self.products)
        self.refresh_list()
        return name

    # ---------- barcode ----------
    def lookup_barcode_ui(self):
        code = self.barcode_entry.get().strip()
        if not code:
            messagebox.showwarning("Missing", "Please enter or scan a barcode first.")
            return

        # 1) Check your own saved products first (fast, works offline)
        local = self.find_local(code)
        if local:
            name, data = local
            self.name_entry.delete(0, tk.END)
            self.name_entry.insert(0, name)
            self.ing_text.delete("1.0", tk.END)
            self.ing_text.insert("1.0", data.get("ingredients", ""))
            self.days_entry.delete(0, tk.END)
            self.days_entry.insert(0, data.get("days", "3"))
            self.render_preview()
            self.set_status(f"✔ '{name}' loaded from your saved products.")
            return

        # 2) Then check the online database
        self.set_status("Looking up barcode online, please wait...")
        self.root.update_idletasks()

        result = lookup_barcode(code)
        if "error" in result:
            kind = result.get("kind")
            if kind == "invalid":
                self.set_status("❌ Wrong barcode number.")
                messagebox.showerror("Wrong Barcode", result["error"])
            elif kind in ("network", "ssl"):
                self.set_status("📡 Internet problem. Could not reach the database.")
                messagebox.showwarning(
                    "Internet Problem",
                    result["error"] + "\n\nYou can still type the details manually.",
                )
            elif kind == "notfound":
                self.set_status("ℹ Not in the online database. Type the details and press Save Product.")
                messagebox.showinfo(
                    "Product Not Found",
                    result["error"]
                    + "\n\nType the product name and ingredients, then press 'Save Product'."
                    "\nNext time this barcode will load automatically.",
                )
            else:
                self.set_status("Barcode lookup failed.")
                messagebox.showerror("Error", result["error"])
            return

        online_name = result["name"]
        ingredients = result["ingredients"]

        if ingredients:
            # Automatically add the online result to your own database
            final_name = self.auto_save(code, online_name, ingredients)
            self.name_entry.delete(0, tk.END)
            self.name_entry.insert(0, final_name)
            self.ing_text.delete("1.0", tk.END)
            self.ing_text.insert("1.0", ingredients)
            self.render_preview()
            self.set_status(
                f"✔ '{final_name}' loaded and added to your saved products. Please verify the allergens."
            )
        else:
            self.name_entry.delete(0, tk.END)
            self.name_entry.insert(0, online_name)
            self.ing_text.delete("1.0", tk.END)
            self.render_preview()
            self.set_status("Product found, but no ingredients listed. Please type them manually.")
            messagebox.showinfo(
                "No ingredients",
                "This product was found, but its ingredients are not in the database.\n"
                "Please type the ingredients, then press 'Save Product'.",
            )

    def scan_ui(self):
        self.set_status("Opening camera...")
        self.root.update_idletasks()
        code, error = scan_with_camera()
        if error:
            self.set_status("Camera scan failed.")
            messagebox.showerror("Scanner", error)
            return
        if not code:
            self.set_status("Scan cancelled.")
            return
        self.barcode_entry.delete(0, tk.END)
        self.barcode_entry.insert(0, code)
        self.lookup_barcode_ui()

    # ---------- preview ----------
    def render_preview(self):
        for w in self.preview.winfo_children():
            w.destroy()

        name, ingredients, days = self.get_form()
        if not name and not ingredients:
            tk.Label(
                self.preview,
                text="Enter a product name and ingredients,\n"
                     "or scan a barcode. Your label will appear here 🍰",
                bg="white", fg=MUTED, font=("Segoe UI", 12),
            ).pack(pady=40)
            return

        wrap = 540
        tk.Label(
            self.preview, text=name.upper() or "PRODUCT NAME", bg="white",
            fg=BROWN, font=("Georgia", 18, "bold"), wraplength=wrap,
            justify="left",
        ).pack(anchor="w", padx=20, pady=(16, 4))
        tk.Frame(self.preview, bg=ACCENT, height=3).pack(fill="x", padx=20)

        if self.show_ing.get() and ingredients:
            tk.Label(
                self.preview, text="Ingredients: " + ingredients, bg="white",
                fg=TEXT, font=("Segoe UI", 10), wraplength=wrap, justify="left",
            ).pack(anchor="w", padx=20, pady=(10, 4))

        allergens = detect_allergens(ingredients)
        box = tk.Frame(self.preview, bg="#FFF1F0" if allergens else "#EAF7EF")
        box.pack(fill="x", padx=20, pady=(12, 6))
        if allergens:
            tk.Label(
                box, text="⚠  CONTAINS:", bg="#FFF1F0", fg=DANGER,
                font=("Segoe UI", 11, "bold"),
            ).pack(side="left", padx=(10, 6), pady=10)
            for a in allergens:
                tk.Label(
                    box, text=a, bg=CHIP_COLORS.get(a, "#555"), fg="white",
                    font=("Segoe UI", 10, "bold"), padx=10, pady=3,
                ).pack(side="left", padx=3)
        else:
            tk.Label(
                box, text="✔  No common allergens detected", bg="#EAF7EF",
                fg=GREEN, font=("Segoe UI", 11, "bold"),
            ).pack(side="left", padx=10, pady=10)

        tk.Label(
            self.preview,
            text=f"Best before: {self.best_before(days).strftime('%d %b %Y')}",
            bg="white", fg=MUTED, font=("Segoe UI", 10, "italic"),
        ).pack(anchor="w", padx=20, pady=(8, 14))

        self.preview_scroll.canvas.yview_moveto(0)

    # ---------- actions ----------
    def save_product(self):
        name, ingredients, days = self.get_form()
        if not name or not ingredients:
            messagebox.showwarning("Missing", "Please enter a product name and ingredients.")
            return
        barcode = self.barcode_entry.get().strip()
        self.products[name] = {"ingredients": ingredients, "days": days, "barcode": barcode}
        save_products(self.products)
        self.refresh_list()
        if barcode:
            self.set_status(f"✔ '{name}' saved with its barcode. It will load automatically next time.")
        else:
            self.set_status(f"✔ '{name}' saved.")

    def load_selected(self, event=None):
        sel = self.listbox.curselection()
        if not sel:
            return
        name = self.listbox.get(sel[0]).strip()
        data = self.products[name]
        self.barcode_entry.delete(0, tk.END)
        self.barcode_entry.insert(0, data.get("barcode", ""))
        self.name_entry.delete(0, tk.END)
        self.name_entry.insert(0, name)
        self.ing_text.delete("1.0", tk.END)
        self.ing_text.insert("1.0", data.get("ingredients", ""))
        self.days_entry.delete(0, tk.END)
        self.days_entry.insert(0, data.get("days", "3"))
        self.render_preview()
        self.set_status(f"'{name}' loaded.")

    def delete_product(self):
        sel = self.listbox.curselection()
        if not sel:
            messagebox.showinfo("Select", "Please select a product from the list first.")
            return
        name = self.listbox.get(sel[0]).strip()
        if messagebox.askyesno("Delete", f"Delete '{name}'?"):
            del self.products[name]
            save_products(self.products)
            self.refresh_list()
            self.clear()
            self.set_status(f"'{name}' deleted.")

    def clear(self):
        self.barcode_entry.delete(0, tk.END)
        self.name_entry.delete(0, tk.END)
        self.ing_text.delete("1.0", tk.END)
        self.days_entry.delete(0, tk.END)
        self.days_entry.insert(0, "3")
        self.listbox.selection_clear(0, tk.END)
        self.render_preview()
        self.set_status("Form cleared.")

    def export_label(self):
        name, ingredients, days = self.get_form()
        if not name or not ingredients:
            messagebox.showwarning("Missing", "Please enter a product name and ingredients.")
            return
        allergens = detect_allergens(ingredients)
        if allergens:
            chips = "".join(
                f'<span class="chip" style="background:{CHIP_COLORS.get(a, "#555")}">{html.escape(a)}</span>'
                for a in allergens
            )
            allergen_html = f'<div class="allergen">⚠ CONTAINS: {chips}</div>'
        else:
            allergen_html = '<div class="safe">✔ No common allergens detected</div>'

        ing_html = ""
        if self.show_ing.get():
            ing_html = f"<p><b>Ingredients:</b> {html.escape(ingredients)}</p>"

        page = f"""<html><head><meta charset="utf-8"><title>Label</title>
<style>
body {{ font-family: Arial, sans-serif; }}
.label {{ border: 3px solid #5B3A29; width: 400px; padding: 18px; border-radius: 8px; }}
h2 {{ margin: 0 0 8px 0; color: #5B3A29; border-bottom: 3px solid #E07A3F; padding-bottom: 6px; }}
.allergen {{ background: #FFF1F0; border: 2px solid #C0392B; padding: 8px; font-weight: bold; margin: 12px 0; }}
.safe {{ background: #EAF7EF; border: 2px solid #2E8B57; padding: 8px; font-weight: bold; margin: 12px 0; color: #2E8B57; }}
.chip {{ color: white; padding: 3px 9px; border-radius: 4px; margin: 0 3px; display: inline-block; font-size: 13px; }}
.small {{ color: #8A7A70; font-size: 13px; }}
</style></head><body>
<div class="label">
<h2>{html.escape(name)}</h2>
{ing_html}
{allergen_html}
<p class="small">Best before: {self.best_before(days).strftime('%d %b %Y')}</p>
</div>
<script>window.print()</script>
</body></html>"""
        with open(LABEL_FILE, "w", encoding="utf-8") as f:
            f.write(page)
        webbrowser.open("file://" + LABEL_FILE)
        self.set_status("Label opened in your browser. The print dialog will appear.")


if __name__ == "__main__":
    root = tk.Tk()
    AllergenApp(root)
    root.mainloop()