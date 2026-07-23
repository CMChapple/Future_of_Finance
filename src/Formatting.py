"""
:author: Christopher Chapple
:credits: Christopher Chapple, Serhii Tymoshenko
:version: 0.26.7.22
:maintainer: Christopher Chapple
:email: christopher@cloudoingood.com
:status: Development

The Future of Finance — Formatting.

Houses a wide range of general use formatting tools in order to have a reliable place for files to point
"""


from pandas     import isna
from Currency   import convert_currency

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

text_colors = {
    'RED'     : '\033[31m',
    'GREEN'   : '\033[32m',
    'YELLOW'  : '\033[33m',
    'BLUE'    : '\033[34m',
    'MAGENTA' : '\033[35m',
    'CYAN'    : '\033[36m',
    'WHITE'   : '\033[37m',
    'RESET' : '\033[39m',
}

months = ["err", "January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"]

BASE_FONT = "Proxima Nova"   # Default font family used throughout the UI

def as_currency(amount, currency:str, accuracy=2):
    """Takes a float and a currency and returns the float in
    $x,xxx.xx or ($x,xxx.xx) format ($ being an example symbol)
    """
    if isna(amount):
        return "-"
    elif amount > 0:
        amount = float(amount)
        return f"{currency}{amount:,.2f}"
    elif amount < 0:
        amount = float(amount)
        return f"({currency}{-1*amount:,.2f})"
    else:
        return "-"
    
def percentage(probability:float):
    if isna(probability):
        return "-"
    return f"{probability*100:.2f}%"

def red_print(text, color=text_colors['RED']):
    print(color, text, text_colors['RESET'])

def split_dict(data:list, index:str, subsidiary:str, disp_currency:str, convert=False, template:list = None, columns:list = None):
        """Takes a list of dictionaries and converts it into a singular dictionary consisting of nested dictionaries to allow for better navigation of the data without relying on DataFrames. Data is filtered by subsidiary then sorted by the defined column.

        :param data: A list of dictionaries that contains the data to be filtered and sorted. Can be taken directly from a QueryHandler method without cleaning. Must contain a currency, index, period, and amount column
        :param index: The category that will be used as the index of the nested dictionaries
        :param subsidiary: The display name of the subsidiary that is to be used as a filter
        :param template: An optional predefined index that will autofill with zeros
        :param columns: An optional list of columns which will perserve the values of rows. If left as None only the amount will be returned
        """
        
        data_store = {item:0 for item in template} if template else {}
        for item in data:
            if item[subsidiary.replace(" ", "").lower()] == 'True':
                currency    = item["currency"]
                category    = item[index]
                period      = item["period"]
                amount      = float(item["amount"])

                amount      = convert_currency(amount, period, currency, disp_currency) if convert else amount
                
                if not columns:
                    if category in data_store.keys():
                        data_store[category] += amount
                    else:
                        data_store[category] = amount
                else:
                    if category in data_store.keys():
                        data_store[category]["amount"] += amount
                    else:
                        data_store[category] = {"amount": amount, **{column: item[column] if column in item.keys() else 'NA' for column in columns}}
        return data_store

def print_dict(dict):
    for key in dict:
        print(key, *[dict[key][item] for item in dict[key]], sep="  ")