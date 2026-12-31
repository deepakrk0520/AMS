package com.shopsphere.api.product;

/** Published in the creating transaction, so listeners succeed or fail together with the new product. */
public record ProductCreated(Product product) {
}
