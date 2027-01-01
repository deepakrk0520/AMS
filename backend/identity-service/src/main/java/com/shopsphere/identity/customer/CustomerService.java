package com.shopsphere.identity.customer;

import java.util.List;
import java.util.UUID;

import org.springframework.data.domain.Page;
import org.springframework.data.domain.Pageable;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import com.shopsphere.common.error.ResourceNotFoundException;
import com.shopsphere.identity.session.Sessions;
import com.shopsphere.identity.user.Role;
import com.shopsphere.identity.user.User;
import com.shopsphere.identity.user.UserRepository;

/** Customer profiles and address books. */
@Service
@Transactional
public class CustomerService {

    private final UserRepository users;
    private final AddressRepository addresses;
    private final Sessions sessions;

    public CustomerService(UserRepository users, AddressRepository addresses, Sessions sessions) {
        this.users = users;
        this.addresses = addresses;
        this.sessions = sessions;
    }

    @Transactional(readOnly = true)
    public CustomerResponse profile(UUID customerId) {
        return CustomerResponse.from(findUser(customerId));
    }

    public CustomerResponse updateProfile(UUID customerId, UpdateProfileRequest request) {
        User user = findUser(customerId);
        user.updateProfile(request.firstName(), request.lastName(), request.phone());
        return CustomerResponse.from(user);
    }

    @Transactional(readOnly = true)
    public List<AddressResponse> addresses(UUID customerId) {
        return addresses.findByCustomerId(customerId).stream().map(AddressResponse::from).toList();
    }

    public AddressResponse addAddress(UUID customerId, PostalAddress postalAddress) {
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
        return users.searchByRole(Role.CUSTOMER, search, pageable).map(CustomerResponse::from);
    }

    @Transactional(readOnly = true)
    public CustomerResponse get(UUID id) {
        return CustomerResponse.from(findCustomer(id));
    }

    public CustomerResponse setEnabled(UUID id, boolean enabled) {
        User customer = findCustomer(id);
        customer.setEnabled(enabled);
        if (!enabled) {
            sessions.end(customer);
        }
        return CustomerResponse.from(customer);
    }

    /** Only finds the customer's own addresses. */
    @Transactional(readOnly = true)
    public Address findAddress(UUID customerId, UUID addressId) {
        return addresses.findByIdAndCustomerId(addressId, customerId)
                .orElseThrow(() -> new ResourceNotFoundException("Address", addressId));
    }

    private User findUser(UUID id) {
        return users.findById(id).orElseThrow(() -> new ResourceNotFoundException("Customer", id));
    }

    private User findCustomer(UUID id) {
        return users.findByIdAndRole(id, Role.CUSTOMER)
                .orElseThrow(() -> new ResourceNotFoundException("Customer", id));
    }
}
