import re

# What follows the leading 0 in Ghana: 9 digits, starting with 2, 3 or 5.
GHANA_NUMBER = "[235][0-9]{8}"


def normalise_whatsapp_number(text: str) -> str | None:
    """Turn a number as people type it into the digits wa.me needs.

    Ghanaian numbers can be local (024 123 4567). Others need their country code.
    Returns None if it can't be a phone number.
    """
    # "+233 (0)24..." writes the local 0 as well as the country code.
    number = re.sub(r"[\s().\-]", "", text.replace("(0)", ""))
    digits = re.sub(r"^(\+|00)", "", number)
    has_country_code = digits != number or digits.startswith("233")

    if not has_country_code and re.fullmatch(f"0?{GHANA_NUMBER}", digits):
        return "233" + digits.removeprefix("0")
    if digits.startswith("233"):
        match = re.fullmatch(f"2330?({GHANA_NUMBER})", digits)
        return f"233{match[1]}" if match else None
    return digits if re.fullmatch(r"[1-9][0-9]{7,14}", digits) else None
