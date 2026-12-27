import pytest
from backend.intent import detect


@pytest.mark.parametrize("text,waiting,expected", [
    ("RESCHEDULE", False, "reschedule"),
    ("Stop.", False, "stop"),
    ("do not deliver, cancel it", False, "cancel"),
    ("कल भेजिए", False, "reschedule"),
    ("రద్దు చేయండి", False, "cancel"),
    ("முகவரி தவறு", False, "address"),
    ("My address is 12 Park Road, Hyderabad 500074", True, "address_saved"),
    ("near the temple", True, "address_invalid"),
    ("cancel", True, "cancel"),
    ("hello", False, "unknown"),
])
def test_detect(text, waiting, expected):
    assert detect(text, waiting) == expected
