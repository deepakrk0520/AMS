package com.shopsphere.cart;

import java.util.Optional;
import java.util.UUID;

import org.springframework.data.repository.Repository;

interface ProductRepository extends Repository<Product, UUID> {

    Optional<Product> findByIdAndActiveTrue(UUID id);
}
