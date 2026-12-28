"""Generate an example Dolibarr REST request plan; never send network requests."""
def stock_request_plan(product_id: int, warehouse_id: int, quantity: int, reference: str):
    if any(type(x) is not int or x <= 0 for x in (product_id,warehouse_id,quantity)) or not reference:
        raise ValueError("Positive IDs, quantity and a reference are required")
    # Verify the exact payload schema against the local Dolibarr API explorer
    # before enabling a real connector. This demo deliberately does not transmit it.
    return {"method":"POST", "path":"/api/index.php/stockmovements",
            "headers":{"DOLAPIKEY":"<configured externally>"},
            "illustrative_payload":{"product_id":product_id,"warehouse_id":warehouse_id,
                                    "qty":-quantity,"movementcode":reference},
            "mode":"dry-run; example only"}
