package com.shopsphere.customer;

import java.time.Instant;
import java.util.UUID;

import jakarta.persistence.Entity;
import jakarta.persistence.Id;
import jakarta.persistence.Table;

/**
 * What the shop knows about a person. The account itself, with the password, the role and the email address, belongs
 * to Keycloak. Both use the same id, which is the subject of the token.
 */
@Entity
@Table(name = "customers")
public class Customer {

    @Id
    private UUID id;
    private String firstName;
    private String lastName;
    private String email;
    private String phone;
    private boolean enabled;
    private Instant createdAt;

    protected Customer() {
    }

    public void updateProfile(String firstName, String lastName, String phone) {
        this.firstName = firstName;
        this.lastName = lastName;
        this.phone = phone;
    }

    public void setEnabled(boolean enabled) {
        this.enabled = enabled;
    }

    public UUID getId() {
        return id;
    }

    public String getFirstName() {
        return firstName;
    }

    public String getLastName() {
        return lastName;
    }

    public String getEmail() {
        return email;
    }

    public String getPhone() {
        return phone;
    }

    public boolean isEnabled() {
        return enabled;
    }

    public Instant getCreatedAt() {
        return createdAt;
    }
}
