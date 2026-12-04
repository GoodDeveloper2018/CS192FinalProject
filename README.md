# E-Shop System

A command line online shop written in object-oriented Python. It uses only the
standard library and runs on Python 3.8 or newer.

## Running it

    python main.py                 # interactive shop
    python demo.py                 # scripted walkthrough

On first launch `main.py` copies `sample_data/` into `data/` and works from that
copy. Delete `data/` to start over. The demo writes into `output/`.

Sample accounts:

| Username | Password | Role     |
|----------|----------|----------|
| admin    | admin123 | Admin    |
| alice    | alice123 | Customer |

## Project structure

    main.py              menus
    demo.py              feature walkthrough
    eshop/
        app.py           connects services and data files
        exceptions.py    shop errors
        storage.py       repository interface and JSON implementation
        models/          users, products, cart, orders, payments, factories
        services/        authentication, catalog, inventory, orders
    sample_data/         users, products, orders

## Class hierarchy

    Serializable
        User            -> Customer, Admin
        Product         -> Electronics, Clothing, Book
        Order

    Payment             -> CreditCardPayment, PayPalPayment
    Repository          -> JsonRepository

A `Customer` owns a `Cart` made of `CartItem`s. An `Order` holds `OrderItem`s,
which copy the name and price at purchase time.

## Design

- **Layers.** Models hold data and its rules, services hold business logic, and
  storage handles files. The interface only talks to services.
- **Strategy.** Checkout accepts any `Payment`, so a new method only needs
  `validate` and `is_declined`.
- **Factory.** `ProductFactory` and `create_user` choose the subclass from the
  `type` or `role` stored in a record.
- **Repository.** Services depend on the `Repository` interface, and the
  repository is passed in for imports and exports.
- **Dependency injection.** The catalog and order services receive the
  inventory service when they are created.
- **Polymorphism.** `get_details` differs per product type and
  `can_manage_store` differs per user role.
- **Search.** Category and type are indexed in dictionaries of sets. Prices are
  kept in a sorted list and searched with `bisect`. Name matching is a substring
  check on whatever is left.

## User guide

Choose menu options by number. `0` exits.

**Shoppers**

1. Choose *Register* and enter a username, email and password (6+ characters).
2. Choose *Log in*.
3. Use *List products* or *Search products* to find an item and note its ID.
   Any search filter can be left blank.
4. Choose *Add to cart* and enter the ID and quantity. The cart can be viewed,
   updated or cleared from the same menu.
5. Choose *Check out* and pay by card (16 digit number, MM/YY, 3 digit CVV) or
   PayPal (email and password).
6. *My orders* shows past purchases.

**Admins** can add, edit and remove products, change stock, update order status,
and import or export the catalog and users. Export files go in `data/exports/`
unless a full path is given.

## Assumptions and limitations

- Payments are simulated. Card numbers ending in `0000` and PayPal addresses
  starting with `declined` are refused. Payment details are never saved.
- Carts live in memory and are lost when the program closes.
- Only one user is logged in at a time.
- Admin accounts come from the data files; registration creates customers.
- Data is stored in plain JSON files with no support for concurrent access.
