package com.shopsphere.api.customer;

import java.util.List;
import java.util.UUID;

import org.springframework.data.domain.Page;
import org.springframework.data.domain.Pageable;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import com.shopsphere.api.exception.ResourceNotFoundException;
import com.shopsphere.api.security.Role;
import com.shopsphere.api.user.User;
import com.shopsphere.api.user.UserRepository;

/** Customer profiles and address books. The signed-in customer is identified by the email in the JWT. */
@Service
@Transactional
public class CustomerService {

    private final UserRepository users;
    private final AddressRepository addresses;

    public CustomerService(UserRepository users, AddressRepository addresses) {
        this.users = users;
        this.addresses = addresses;
    }

    @Transactional(readOnly = true)
    public CustomerResponse profile(String email) {
        return CustomerResponse.from(findByEmail(email));
    }

    public CustomerResponse updateProfile(String email, UpdateProfileRequest request) {
        User user = findByEmail(email);
        user.updateProfile(request.firstName(), request.lastName(), request.phone());
        return CustomerResponse.from(user);
    }

    @Transactional(readOnly = true)
    public List<AddressResponse> addresses(String email) {
        return addresses.findByCustomerId(idOf(email)).stream().map(AddressResponse::from).toList();
    }

    public AddressResponse addAddress(String email, PostalAddress postalAddress) {
        return AddressResponse.from(addresses.save(new Address(idOf(email), postalAddress)));
    }

    public AddressResponse updateAddress(String email, UUID addressId, PostalAddress postalAddress) {
        Address address = findAddress(idOf(email), addressId);
        address.setPostalAddress(postalAddress);
        return AddressResponse.from(address);
    }

    public void deleteAddress(String email, UUID addressId) {
        addresses.delete(findAddress(idOf(email), addressId));
    }

    @Transactional(readOnly = true)
    public Page<CustomerResponse> search(String search, Pageable pageable) {
        return users.searchByRole(Role.CUSTOMER, search, pageable).map(CustomerResponse::from);
    }

    @Transactional(readOnly = true)
    public CustomerResponse get(UUID id) {
        return CustomerResponse.from(findCustomer(id));
    }

    public CustomerResponse setEnabled(UUID id, boolean enabled) {
        User customer = findCustomer(id);
        customer.setEnabled(enabled);
        return CustomerResponse.from(customer);
    }

    @Transactional(readOnly = true)
    public UUID idOf(String email) {
        return findByEmail(email).getId();
    }

    /** Until the transaction ends, no other transaction can lock this customer. Reading goes on. */
    public void lock(UUID customerId) {
        users.lockById(customerId);
    }

    /** Only finds the customer's own addresses. */
    @Transactional(readOnly = true)
    public Address findAddress(UUID customerId, UUID addressId) {
        return addresses.findByIdAndCustomerId(addressId, customerId)
                .orElseThrow(() -> new ResourceNotFoundException("Address", addressId));
    }

    private User findByEmail(String email) {
        return users.findByEmail(email).orElseThrow(() -> new ResourceNotFoundException("Customer", "profile"));
    }

    private User findCustomer(UUID id) {
        return users.findByIdAndRole(id, Role.CUSTOMER)
                .orElseThrow(() -> new ResourceNotFoundException("Customer", id));
    }
}
