"""Gives every service its own login at RabbitMQ, with only the rights it needs.

A service can use its own queues, send only its own events, and subscribe only to the events it handles. So a broken
or hacked service cannot read the events of others, and cannot pretend that an order was cancelled.
Can run as often as you like; a changed password is taken over. Also used by the tests.
"""

import base64
import json
import os
import urllib.request

URL = os.environ.get("RABBITMQ_URL", "http://localhost:15672")
ADMIN = f"{os.environ.get('RABBITMQ_DEFAULT_USER', 'guest')}:{os.environ.get('RABBITMQ_DEFAULT_PASS', 'guest')}"
EVENTS = "shopsphere.events"

# The events that each service sends and receives.
SERVICES = {
    "catalog-service": {"sends": ["product.changed"], "receives": ["availability.changed"]},
    "inventory-service": {
        "sends": ["availability.changed"],
        "receives": ["product.changed", "order.cancelled", "checkout.failed"],
    },
    "cart-service": {"sends": [], "receives": ["product.changed", "order.placed"]},
    "order-service": {"sends": ["order.placed", "order.cancelled", "checkout.failed"], "receives": []},
    "payment-service": {"sends": [], "receives": ["order.cancelled", "checkout.failed"]},
}


def one_of(names):
    """A pattern that matches exactly these names. Without names it matches nothing."""
    return "^(" + "|".join(name.replace(".", r"\.") for name in names) + ")$" if names else "^$"


def password(service):
    return os.environ.get(service.split("-")[0].upper() + "_RABBITMQ_PASSWORD", "change-me")


def resources(service):
    """Its queues, and the exchange with the same name that connects them."""
    queue = f"shopsphere.{service}"
    return [queue, f"{queue}.retry", f"{queue}.failed"]


definitions = {
    "exchanges": [
        {"vhost": "/", "name": EVENTS, "type": "topic", "durable": True, "auto_delete": False, "internal": False, "arguments": {}}
    ],
    "users": [{"name": service, "password": password(service), "tags": ""} for service in SERVICES],
    "permissions": [
        {
            "vhost": "/",
            "user": service,
            "configure": one_of(resources(service)),
            "write": one_of(resources(service) + [EVENTS]),
            "read": one_of(resources(service) + [EVENTS]),
        }
        for service in SERVICES
    ],
    # Which events, by their type.
    "topic_permissions": [
        {"vhost": "/", "user": service, "exchange": EVENTS, "write": one_of(events["sends"]), "read": one_of(events["receives"])}
        for service, events in SERVICES.items()
    ],
}

request = urllib.request.Request(
    f"{URL}/api/definitions",
    json.dumps(definitions).encode(),
    {"Content-Type": "application/json", "Authorization": "Basic " + base64.b64encode(ADMIN.encode()).decode()},
)
urllib.request.urlopen(request, timeout=10)
print("All services have their login.")
