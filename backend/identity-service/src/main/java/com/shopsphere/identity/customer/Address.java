package com.shopsphere.identity.customer;

import java.util.UUID;

import jakarta.persistence.Embedded;
import jakarta.persistence.Entity;
import jakarta.persistence.GeneratedValue;
import jakarta.persistence.GenerationType;
import jakarta.persistence.Id;
import jakarta.persistence.Table;

/** An entry in a customer's address book. */
@Entity
@Table(name = "addresses")
public class Address {

    @Id
    @GeneratedValue(strategy = GenerationType.UUID)
    private UUID id;

    private UUID customerId;

    @Embedded
    private PostalAddress postalAddress;

    protected Address() {
    }

    public Address(UUID customerId, PostalAddress postalAddress) {
        this.customerId = customerId;
        this.postalAddress = postalAddress;
    }

    public void setPostalAddress(PostalAddress postalAddress) {
        this.postalAddress = postalAddress;
    }

    public UUID getId() {
        return id;
    }

    public PostalAddress getPostalAddress() {
        return postalAddress;
    }
}
