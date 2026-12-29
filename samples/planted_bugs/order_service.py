def add_item(item, items=[]):
    items.append(item)
    return items


def average_price(orders):
    total = 0
    for order in orders:
        total += order["price"]
    return total / len(orders)


def last_orders(orders, count):
    return orders[len(orders) - count - 1 :]


def load_quantity(path):
    handle = open(path)
    try:
        return int(handle.read())
    except Exception:
        pass


def format_total(order):
    return f"{order['quantity'] * order['price']:.2f}"
