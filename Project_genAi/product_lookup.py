import json
import socket
import ssl
import urllib.error
import urllib.request

API = (
    "https://world.openfoodfacts.org/api/v2/product/{}.json"
    "?fields=product_name,brands,ingredients_text,ingredients_text_en"
)


def is_valid_barcode(code):
    """Checks length, digits only, and the EAN/UPC check digit."""
    if not code.isdigit() or len(code) not in (8, 12, 13, 14):
        return False
    digits = [int(c) for c in code]
    check = digits[-1]
    total = 0
    for i, d in enumerate(reversed(digits[:-1])):
        total += d * (3 if i % 2 == 0 else 1)
    return (10 - total % 10) % 10 == check


def lookup_barcode(code):
    """
    Returns {"name", "ingredients"} on success, or {"error", "kind"} where kind is:
    invalid (wrong barcode), network (internet problem), ssl, notfound, error.
    """
    code = code.strip()
    if not is_valid_barcode(code):
        return {
            "kind": "invalid",
            "error": "This barcode number is wrong (invalid length or check digit).\n"
                     "Please re-check the number or scan again.",
        }

    req = urllib.request.Request(
        API.format(code),
        headers={"User-Agent": "BakeryAllergenApp/1.0 (student project)"},
    )
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            data = json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        if e.code == 404:
            return {"kind": "notfound", "error": "The barcode is valid, but this product is not in the online database."}
        return {"kind": "error", "error": f"Server error (code {e.code}). Try again later."}
    except urllib.error.URLError as e:
        if isinstance(e.reason, ssl.SSLError):
            return {"kind": "ssl", "error": f"Secure connection problem: {e.reason}"}
        return {"kind": "network", "error": "Internet problem. Please check your connection and try again."}
    except (TimeoutError, socket.timeout):
        return {"kind": "network", "error": "Internet is too slow or the server did not respond. Try again."}
    except Exception as e:
        return {"kind": "error", "error": f"Lookup failed: {e}"}

    if data.get("status") != 1:
        return {"kind": "notfound", "error": "The barcode is valid, but this product is not in the online database."}

    product = data.get("product", {})
    ingredients = product.get("ingredients_text_en") or product.get("ingredients_text") or ""
    ingredients = ingredients.replace("_", "").strip()
    name = product.get("product_name") or product.get("brands") or ""
    return {"name": name.strip(), "ingredients": ingredients}


def _decode_texts(detector, frame):
    """Runs OpenCV's barcode detector. Works with both old and new result formats."""
    try:
        res = detector.detectAndDecodeWithType(frame)
    except Exception:
        return []
    # Older builds: (ok, infos, types, points). Newer builds: (infos, types, points).
    infos = res[1] if len(res) == 4 else res[0]
    if isinstance(infos, str):
        infos = [infos]
    return [t for t in (infos or []) if t]


def scan_with_camera():
    """Opens the webcam and returns (barcode_text, error_message). Uses OpenCV's built-in reader."""
    try:
        import cv2
        detector = cv2.barcode.BarcodeDetector()
    except Exception as e:
        return None, f"OpenCV barcode reader is not available: {e}"

    cap = None
    for index in (0, 1, 2):
        test = cv2.VideoCapture(index, cv2.CAP_DSHOW)
        if test.isOpened():
            cap = test
            break
        test.release()
    if cap is None:
        return None, "Camera not found. Make sure the camera cover is open and no other app is using it."

    window = "Barcode Scanner"
    cv2.namedWindow(window, cv2.WINDOW_NORMAL)
    try:
        cv2.setWindowProperty(window, cv2.WND_PROP_TOPMOST, 1)
    except Exception:
        pass

    found = None
    try:
        while True:
            ok, frame = cap.read()
            if not ok:
                break

            for text in _decode_texts(detector, frame):
                text = text.strip()
                if text.isdigit() and len(text) in (8, 12, 13, 14):
                    found = text
                    break
            if found:
                break

            cv2.putText(
                frame, "Show barcode to camera - press Q to cancel", (10, 30),
                cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2,
            )
            cv2.imshow(window, frame)
            key = cv2.waitKey(1) & 0xFF
            if key == ord("q") or cv2.getWindowProperty(window, cv2.WND_PROP_VISIBLE) < 1:
                break
    except Exception as e:
        return None, f"Scan error: {e}"
    finally:
        cap.release()
        cv2.destroyAllWindows()
    return found, None