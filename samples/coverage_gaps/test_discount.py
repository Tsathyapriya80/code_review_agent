from discount import apply_discount, is_free_shipping


def test_apply_discount():
    assert apply_discount(200, 10) == 180


def test_free_shipping_boundary():
    assert is_free_shipping(50)
    assert not is_free_shipping(49.99)
