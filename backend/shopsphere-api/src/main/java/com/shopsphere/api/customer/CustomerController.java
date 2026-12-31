package com.shopsphere.api.customer;

import java.util.List;
import java.util.UUID;

import jakarta.validation.Valid;

import org.springframework.data.domain.Pageable;
import org.springframework.data.web.PageableDefault;
import org.springframework.data.web.PagedModel;
import org.springframework.http.HttpStatus;
import org.springframework.security.core.Authentication;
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

/** {@code /customers/me} is the signed-in customer. The {@code /admin} routes need the ADMIN role. */
@RestController
@RequestMapping("/api/v1")
public class CustomerController {

    private final CustomerService customerService;

    public CustomerController(CustomerService customerService) {
        this.customerService = customerService;
    }

    @GetMapping("/customers/me")
    public CustomerResponse profile(Authentication authentication) {
        return customerService.profile(authentication.getName());
    }

    @PutMapping("/customers/me")
    public CustomerResponse updateProfile(Authentication authentication,
            @Valid @RequestBody UpdateProfileRequest request) {
        return customerService.updateProfile(authentication.getName(), request);
    }

    @GetMapping("/customers/me/addresses")
    public List<AddressResponse> addresses(Authentication authentication) {
        return customerService.addresses(authentication.getName());
    }

    @PostMapping("/customers/me/addresses")
    @ResponseStatus(HttpStatus.CREATED)
    public AddressResponse addAddress(Authentication authentication, @Valid @RequestBody PostalAddress address) {
        return customerService.addAddress(authentication.getName(), address);
    }

    @PutMapping("/customers/me/addresses/{id}")
    public AddressResponse updateAddress(Authentication authentication, @PathVariable UUID id,
            @Valid @RequestBody PostalAddress address) {
        return customerService.updateAddress(authentication.getName(), id, address);
    }

    @DeleteMapping("/customers/me/addresses/{id}")
    @ResponseStatus(HttpStatus.NO_CONTENT)
    public void deleteAddress(Authentication authentication, @PathVariable UUID id) {
        customerService.deleteAddress(authentication.getName(), id);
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
