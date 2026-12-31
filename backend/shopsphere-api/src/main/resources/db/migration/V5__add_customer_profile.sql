-- V5: Customer profile and address book (P2-T02). A customer is a row in users with role CUSTOMER.
ALTER TABLE users ADD COLUMN phone VARCHAR(20);

CREATE TABLE addresses (
    id          UUID         PRIMARY KEY,
    customer_id UUID         NOT NULL REFERENCES users (id),
    line1       VARCHAR(200) NOT NULL,
    line2       VARCHAR(200),
    city        VARCHAR(100) NOT NULL,
    state       VARCHAR(100) NOT NULL,
    postal_code VARCHAR(20)  NOT NULL,
    country     VARCHAR(100) NOT NULL
);

CREATE INDEX ix_addresses_customer ON addresses (customer_id);
