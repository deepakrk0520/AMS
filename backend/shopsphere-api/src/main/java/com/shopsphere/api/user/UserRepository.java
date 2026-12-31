package com.shopsphere.api.user;

import java.util.Optional;
import java.util.UUID;

import org.springframework.data.domain.Page;
import org.springframework.data.domain.Pageable;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.Query;

import com.shopsphere.api.security.Role;

public interface UserRepository extends JpaRepository<User, UUID> {

    Optional<User> findByEmail(String email);

    boolean existsByEmail(String email);

    Optional<User> findByIdAndRole(UUID id, Role role);

    @Query("""
            select u from User u
            where u.role = :role
              and lower(concat(u.firstName, ' ', u.lastName, ' ', u.email)) like lower(concat('%', :search, '%'))
            """)
    Page<User> searchByRole(Role role, String search, Pageable pageable);
}
