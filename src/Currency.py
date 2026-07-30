"""

"""

from currency_converter import CurrencyConverter, RateNotFoundError
from datetime import datetime, timedelta
from pandas import isna


c = CurrencyConverter()


text_colors = {
    'RED'       : '\033[31m',
    'GREEN'     : '\033[32m',
    'YELLOW'    : '\033[33m',
    'BLUE'      : '\033[34m',
    'MAGENTA'   : '\033[35m',
    'CYAN'      : '\033[36m',
    'WHITE'     : '\033[37m',
    'RESET'     : '\033[39m',
}

def red_print(text, color=text_colors['RED']):
    print(color, text, text_colors['RESET'])

def convert_currency(amount:float, date:str, native_currency: str, display_currency: str):
        """ Converts a currency between display_currency and native_currency, using currency_converter to get the  European Central Bank's conversion rate for the given date. If date does not have a conversion (such as the case where a transaction from the current period is called) the next date within a month will be called. Should this fail it will raise a RateNotFoundError from the currency_converter library.
        
        :param amount: The monetary amount to be converted
        :type amount: float
        :param date: The date of the conversion. Must be passed as a string of format "dd/mm/yyyy" and may be within 31 days of the closest logged exchange rate. 
        :type date: str
        """
        convert_date = datetime.strptime(date, "%d/%m/%Y").date()
        iteration = 0
        while iteration < 31: # Gets the closest day within a month
            try:
                # Gets the exchanged amount rounded to the nearest cent
                # if iteration == 0:
                    # red_print(" ".join([str(iteration), str(convert_date), native_currency[:3], display_currency[:3]]), text_colors["GREEN"])
                return float(f"{c.convert(amount, native_currency[:3], display_currency[:3], convert_date):.2f}")
            except(RateNotFoundError): #RateNotFoundError raised when date is not valid, catch and find working date
                iteration = iteration + 1
                convert_date = convert_date - timedelta(days=1)
                # red_print(" ".join([str(iteration), str(convert_date), native_currency[:3], display_currency[:3]]), text_colors["RED"])
        raise RateNotFoundError     # Throws caught exception should it be unfixable

def convert_dataframe(df, display_currency:str, native_currency:str=None):
    """
    ## Convert DataFrame
    Passes a DataFrame to convert_currency row by row. If no native currency is specified then it will search the DataFrame for a currency column instead.

    ## Convert Currency
    Converts a currency between display_currency and native_currency, using currency_converter to get the  European Central Bank's conversion rate for the given date. If date does not have a conversion (such as the case where a transaction from the current period is called) the next date within a month will be called. Should this fail it will raise a RateNotFoundError from the currency_converter library.
    """
    if native_currency:
        df["amount"] = df.apply(
            lambda r: convert_currency(r["amount"], r["period"], native_currency, display_currency), axis=1,
        )   
    else:
        df["amount"] = df.apply(
            lambda r: convert_currency(r["amount"], r["period"], r['currency'], display_currency), axis=1,
        )   
    return df

def as_currency(amount:float, currency:str):
    """Takes a float and a currency and returns the float in
    $x,xxx.xx or ($x,xxx.xx) format ($ being an example symbol)
    """
    if isna(amount):
        return "-"
    else:
        amount = float(amount)
    
    if amount > 0:
        amount = float(amount)
        return f"{currency}{amount:,.2f}"
    elif amount < 0:
        amount = float(amount)
        return f"({currency}{-1*amount:,.2f})"
    elif amount == 0:
        return "-"
    else:
        return amount