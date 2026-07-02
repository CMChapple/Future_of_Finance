
# Central color palette so the whole UI can be re-themed from one place.
COLOR_OFFSET = 20

COLORS = {
    "bgc":  "#%02x%02x%02x" % (24, 51, 51),     # Default background
    "bgd":  "#%02x%02x%02x" % (14, 31, 31),     # Darker bg, used as the border frame
    "fgc":  "#%02x%02x%02x" % (149, 203, 180),  # Default foreground / accent
    "fgcb": "#%02x%02x%02x" % (149 + COLOR_OFFSET, 203 + COLOR_OFFSET, 180 + COLOR_OFFSET),  # Brighter (hover)
    "fgcd": "#%02x%02x%02x" % (149 - COLOR_OFFSET, 203 - COLOR_OFFSET, 180 - COLOR_OFFSET),  # Darker
    "white": "#ffffff",
    "grey": "#e2e2e2",
}

BASE_FONT = "Proxima Nova"   # Default font family used throughout the UI

#TODO add more characters
currencies = {"GBP" : "\u00A3", "USD" : "$", "CAN" : "$"}

def currency(amount:float, currency:str):
    """Takes a float and a currency and returns the float in
    $x,xxx.xx or ($x,xxx.xx) format ($ being an example symbol)
    """
    amount = float(amount)
    if amount >= 0:
        return f"{currencies[currency]}{amount:,.2f}"
    else:
        return f"({currencies[currency]}{-1*amount:,.2f})"
    
def percentage(probability:float):
    return f"{probability*100:.2f}%"