# One order, two warehouse views

A packer needs a SKU and a quantity. A dispatcher needs a destination. Both work on order 1042, but each screen can operate with just a few fields.

This small FastAPI example implements those two views using synthetic orders and an in-process test client.

| Task | Route | Response for order 1042 |
| --- | --- | --- |
| Pack the order | `GET /orders/1042/pick-list` | `{"number":1042,"sku":"BOX-8","units":3}` |
| Print the label | `GET /orders/1042/label` | `{"number":1042,"destination":"Demo depot C"}` |

## Run the example

Use Python 3.11 or newer in a virtual environment. Run these commands from the repository root.

```sh
python -m pip install -r requirements.txt
python -m unittest -v
```

The six tests exercise the application in memory. They require no running server, database or real accounts. The two response examples above are checked exactly in [test_app.py](test_app.py).

## How the decision works

1. **Identity.** The default `current_staff` dependency returns HTTP 401. Tests supply a staff member through a dependency override confined to the test process.
2. **Warehouse.** The order must belong to the staff member's assigned warehouse. An unavailable order and an unknown order have the same 404 response.
3. **Role.** The packer gets a pick list and the dispatcher gets a label. A different role within the assigned warehouse receives 403.
4. **Fields.** Each endpoint explicitly constructs its response. The models reject extra fields, and the internal note stays in the source record. Responses request `Cache-Control: no-store`.

## Design trade-off

Separate models cost a few extra lines. In return, adding a field to the internal order record leaves both response contracts unchanged. A reviewer can read [the two models](app.py) and see exactly what each screen receives.

This is a teaching example. A deployed service would need a verified identity provider, warehouse-scoped persistence, operational logging and deployment controls. The default identity dependency deliberately grants no access.
