package com.shopsphere.api.order;

import java.util.UUID;

import jakarta.validation.Valid;

import org.springframework.data.domain.Pageable;
import org.springframework.data.domain.Sort.Direction;
import org.springframework.data.web.PageableDefault;
import org.springframework.data.web.PagedModel;
import org.springframework.security.core.Authentication;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PatchMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;

import com.shopsphere.api.payment.PaymentResponse;

/** {@code /orders} shows the signed-in customer's own orders. The {@code /admin} routes need the ADMIN role. */
@RestController
@RequestMapping("/api/v1")
public class OrderController {

    private final OrderService orderService;

    public OrderController(OrderService orderService) {
        this.orderService = orderService;
    }

    @GetMapping("/orders")
    public PagedModel<OrderResponse> listOwn(Authentication authentication,
            @PageableDefault(size = 20, sort = "createdAt", direction = Direction.DESC) Pageable pageable) {
        return new PagedModel<>(orderService.listOwn(authentication.getName(), pageable));
    }

    @GetMapping("/orders/{id}")
    public OrderResponse getOwn(Authentication authentication, @PathVariable UUID id) {
        return orderService.getOwn(authentication.getName(), id);
    }

    @GetMapping("/orders/{id}/payment")
    public PaymentResponse payment(Authentication authentication, @PathVariable UUID id) {
        return orderService.paymentOfOwn(authentication.getName(), id);
    }

    @PostMapping("/orders/{id}/cancel")
    public OrderResponse cancelOwn(Authentication authentication, @PathVariable UUID id) {
        return orderService.cancelOwn(authentication.getName(), id);
    }

    @GetMapping("/admin/orders")
    public PagedModel<OrderResponse> search(@RequestParam(required = false) OrderStatus status,
            @PageableDefault(size = 20, sort = "createdAt", direction = Direction.DESC) Pageable pageable) {
        return new PagedModel<>(orderService.search(status, pageable));
    }

    @GetMapping("/admin/orders/{id}")
    public OrderResponse get(@PathVariable UUID id) {
        return orderService.get(id);
    }

    @PatchMapping("/admin/orders/{id}/status")
    public OrderResponse updateStatus(@PathVariable UUID id, @Valid @RequestBody OrderStatusRequest request) {
        return orderService.updateStatus(id, request.status());
    }
}
