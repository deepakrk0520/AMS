package com.shopsphere.api.user;

import java.util.Optional;
import java.util.UUID;

import jakarta.persistence.LockModeType;

import org.springframework.data.domain.Page;
import org.springframework.data.domain.Pageable;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.Lock;
import org.springframework.data.jpa.repository.Query;

import com.shopsphere.api.security.Role;

public interface UserRepository extends JpaRepository<User, UUID> {

    Optional<User> findByEmail(String email);

    /** Waits until no other transaction holds this lock. */
    @Lock(LockModeType.PESSIMISTIC_WRITE)
    @Query("select u from User u where u.id = :id")
    User lockById(UUID id);

    boolean existsByEmail(String email);

    Optional<User> findByIdAndRole(UUID id, Role role);

    @Query("""
            select u from User u
            where u.role = :role
              and lower(concat(u.firstName, ' ', u.lastName, ' ', u.email)) like lower(concat('%', :search, '%'))
            """)
    Page<User> searchByRole(Role role, String search, Pageable pageable);
}
