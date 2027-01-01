package com.shopsphere.customer;

import java.util.List;
import java.util.UUID;

import jakarta.validation.Valid;

import org.springframework.data.domain.Pageable;
import org.springframework.data.web.PageableDefault;
import org.springframework.data.web.PagedModel;
import org.springframework.http.HttpStatus;
import org.springframework.security.core.annotation.AuthenticationPrincipal;
import org.springframework.security.oauth2.jwt.Jwt;
import org.springframework.web.bind.annotation.DeleteMapping;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PatchMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.PutMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.ResponseStatus;
import org.springframework.web.bind.annotation.RestController;

import com.shopsphere.common.security.CustomerId;

/** {@code /customers/me} is the signed-in customer. The {@code /admin} routes need the ADMIN role. */
@RestController
@RequestMapping("/api/v1")
public class CustomerController {

    private final CustomerService customerService;

    public CustomerController(CustomerService customerService) {
        this.customerService = customerService;
    }

    @GetMapping("/customers/me")
    public CustomerResponse profile(@AuthenticationPrincipal Jwt person) {
        return customerService.profile(person);
    }

    @PutMapping("/customers/me")
    public CustomerResponse updateProfile(@AuthenticationPrincipal Jwt person,
            @Valid @RequestBody UpdateProfileRequest request) {
        return customerService.updateProfile(person, request);
    }

    @GetMapping("/customers/me/addresses")
    public List<AddressResponse> addresses(@CustomerId UUID customerId) {
        return customerService.addresses(customerId);
    }

    @PostMapping("/customers/me/addresses")
    @ResponseStatus(HttpStatus.CREATED)
    public AddressResponse addAddress(@AuthenticationPrincipal Jwt person, @Valid @RequestBody PostalAddress address) {
        return customerService.addAddress(person, address);
    }

    @PutMapping("/customers/me/addresses/{id}")
    public AddressResponse updateAddress(@CustomerId UUID customerId, @PathVariable UUID id,
            @Valid @RequestBody PostalAddress address) {
        return customerService.updateAddress(customerId, id, address);
    }

    @DeleteMapping("/customers/me/addresses/{id}")
    @ResponseStatus(HttpStatus.NO_CONTENT)
    public void deleteAddress(@CustomerId UUID customerId, @PathVariable UUID id) {
        customerService.deleteAddress(customerId, id);
    }

    @GetMapping("/admin/customers")
    public PagedModel<CustomerResponse> search(@RequestParam(defaultValue = "") String search,
            @PageableDefault(size = 20, sort = "email") Pageable pageable) {
        return new PagedModel<>(customerService.search(search, pageable));
    }

    @GetMapping("/admin/customers/{id}")
    public CustomerResponse get(@PathVariable UUID id) {
        return customerService.get(id);
    }

    @PatchMapping("/admin/customers/{id}/status")
    public CustomerResponse setEnabled(@PathVariable UUID id, @Valid @RequestBody CustomerStatusRequest request) {
        return customerService.setEnabled(id, request.enabled());
    }
}
