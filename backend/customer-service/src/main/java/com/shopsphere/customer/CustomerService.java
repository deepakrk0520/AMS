package com.shopsphere.customer;

import java.util.List;
import java.util.UUID;

import org.springframework.data.domain.Page;
import org.springframework.data.domain.Pageable;
import org.springframework.security.oauth2.jwt.Jwt;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import com.shopsphere.common.error.ResourceNotFoundException;

/**
 * Customer profiles and address books. A customer is created here on the first visit, from the token (Just-in-Time
 * Provisioning), so Keycloak does not have to know this service.
 */
@Service
@Transactional
public class CustomerService {

    private final CustomerRepository customers;
    private final AddressRepository addresses;
    private final AccountClient accounts;

    CustomerService(CustomerRepository customers, AddressRepository addresses, AccountClient accounts) {
        this.customers = customers;
        this.addresses = addresses;
        this.accounts = accounts;
    }

    public CustomerResponse profile(Jwt person) {
        return CustomerResponse.from(findOrCreate(person));
    }

    public CustomerResponse updateProfile(Jwt person, UpdateProfileRequest request) {
        Customer customer = findOrCreate(person);
        customer.updateProfile(request.firstName(), request.lastName(), request.phone());
        return CustomerResponse.from(customer);
    }

    @Transactional(readOnly = true)
    public List<AddressResponse> addresses(UUID customerId) {
        return addresses.findByCustomerId(customerId).stream().map(AddressResponse::from).toList();
    }

    public AddressResponse addAddress(Jwt person, PostalAddress postalAddress) {
        UUID customerId = findOrCreate(person).getId();
        return AddressResponse.from(addresses.save(new Address(customerId, postalAddress)));
    }

    public AddressResponse updateAddress(UUID customerId, UUID addressId, PostalAddress postalAddress) {
        Address address = findAddress(customerId, addressId);
        address.setPostalAddress(postalAddress);
        return AddressResponse.from(address);
    }

    public void deleteAddress(UUID customerId, UUID addressId) {
        addresses.delete(findAddress(customerId, addressId));
    }

    @Transactional(readOnly = true)
    public Page<CustomerResponse> search(String search, Pageable pageable) {
        return customers.search(search, pageable).map(CustomerResponse::from);
    }

    @Transactional(readOnly = true)
    public CustomerResponse get(UUID id) {
        return CustomerResponse.from(find(id));
    }

    /** Keycloak decides who can sign in, so it comes first. If it does not answer, nothing changes here either. */
    public CustomerResponse setEnabled(UUID id, boolean enabled) {
        Customer customer = find(id);
        accounts.update(id, new AccountClient.Status(enabled));
        customer.setEnabled(enabled);
        return CustomerResponse.from(customer);
    }

    /** Only finds the customer's own addresses. */
    @Transactional(readOnly = true)
    public Address findAddress(UUID customerId, UUID addressId) {
        return addresses.findByIdAndCustomerId(addressId, customerId)
                .orElseThrow(() -> new ResourceNotFoundException("Address", addressId));
    }

    private Customer findOrCreate(Jwt person) {
        UUID id = UUID.fromString(person.getSubject());
        customers.remember(id, person.getClaimAsString("email"), person.getClaimAsString("given_name"),
                person.getClaimAsString("family_name"));
        return find(id);
    }

    private Customer find(UUID id) {
        return customers.findById(id).orElseThrow(() -> new ResourceNotFoundException("Customer", id));
    }
}
