-- Customers and their address books. The accounts with the passwords are in Keycloak, which has its own schema.
CREATE TABLE customers (
    -- The id of the account in Keycloak.
    id         UUID         PRIMARY KEY,
    -- Copies from Keycloak, for the admins of the shop. Keycloak makes sure that an email address is used only once.
    email      VARCHAR(255) NOT NULL,
    enabled    BOOLEAN      NOT NULL DEFAULT TRUE,
    first_name VARCHAR(255) NOT NULL,
    last_name  VARCHAR(255) NOT NULL,
    phone      VARCHAR(20),
    created_at TIMESTAMPTZ  NOT NULL DEFAULT now()
);

CREATE TABLE addresses (
    id          UUID         PRIMARY KEY,
    customer_id UUID         NOT NULL REFERENCES customers (id),
    line1       VARCHAR(200) NOT NULL,
    line2       VARCHAR(200),
    city        VARCHAR(100) NOT NULL,
    state       VARCHAR(100) NOT NULL,
    postal_code VARCHAR(20)  NOT NULL,
    country     VARCHAR(100) NOT NULL
);
CREATE INDEX ix_addresses_customer ON addresses (customer_id);
