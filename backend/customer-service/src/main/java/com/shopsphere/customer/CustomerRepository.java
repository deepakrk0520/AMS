package com.shopsphere.customer;

import java.util.UUID;

import org.springframework.data.domain.Page;
import org.springframework.data.domain.Pageable;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.Modifying;
import org.springframework.data.jpa.repository.Query;

public interface CustomerRepository extends JpaRepository<Customer, UUID> {

    /**
     * Creates the customer on the first visit. Afterwards it only takes over a new email address. One statement, so
     * that two requests at the same moment cannot disturb each other.
     */
    @Modifying
    @Query(nativeQuery = true, value = """
            insert into customers (id, email, first_name, last_name) values (:id, :email, :firstName, :lastName)
            on conflict (id) do update set email = excluded.email where customers.email <> excluded.email
            """)
    void remember(UUID id, String email, String firstName, String lastName);

    @Query("""
            select c from Customer c
            where lower(concat(c.firstName, ' ', c.lastName, ' ', c.email)) like lower(concat('%', :search, '%'))
            """)
    Page<Customer> search(String search, Pageable pageable);
}
