def apply_discount(price, percent):
    if percent < 0 or percent > 100:
        raise ValueError("percent must be between 0 and 100")
    return price * (100 - percent) / 100


def is_free_shipping(total):
    return total >= 50


def split_bill(total, people):
    if people <= 0:
        raise ValueError("people must be positive")
    return round(total / people, 2)


def loyalty_points(total, is_member):
    if not is_member:
        return 0
    return int(total // 10)
