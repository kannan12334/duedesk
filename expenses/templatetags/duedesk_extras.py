from decimal import Decimal

from django import template

register = template.Library()


def format_rupees(value, decimals):
    """Turn 1234567.5 into ₹12,34,567.50 (Indian number style)."""
    if value is None or value == "":
        value = 0
    number = Decimal(value)

    sign = ""
    if number < 0:
        sign = "-"
        number = -number

    text = "{:.{}f}".format(number, decimals)
    if decimals > 0:
        whole_part, decimal_part = text.split(".")
    else:
        whole_part = text
        decimal_part = ""

    if len(whole_part) > 3:
        last_three = whole_part[-3:]
        rest = whole_part[:-3]
        groups = []
        while len(rest) > 2:
            groups.insert(0, rest[-2:])
            rest = rest[:-2]
        if rest != "":
            groups.insert(0, rest)
        groups.append(last_three)
        whole_part = ",".join(groups)

    result = sign + "₹" + whole_part
    if decimals > 0:
        result = result + "." + decimal_part
    return result


@register.filter
def money(value):
    return format_rupees(value, 2)


@register.filter
def money0(value):
    return format_rupees(value, 0)
