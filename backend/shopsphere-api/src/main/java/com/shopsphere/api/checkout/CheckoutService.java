package com.shopsphere.api.checkout;

import java.util.UUID;

import io.micrometer.observation.annotation.Observed;

import org.springframework.stereotype.Service;

import com.shopsphere.api.customer.CustomerService;
import com.shopsphere.api.exception.PaymentDeclinedException;
import com.shopsphere.api.exception.PaymentUnavailableException;
import com.shopsphere.api.order.Order;
import com.shopsphere.api.order.OrderResponse;
import com.shopsphere.api.order.OrderService;
import com.shopsphere.api.payment.PaymentService;

/**
 * Turns a cart into a paid order (Saga, led by this class):
 *
 * <ol>
 * <li>Database: create the order, take the stock, empty the cart.
 * <li>Payment provider: take the money.
 * <li>Database: mark the order as paid. Or, if the payment failed, undo step 1.
 * </ol>
 *
 * The payment lies outside of any database transaction: it cannot be rolled back, and a slow provider
 * must not block database connections. If the API stops in between, {@link CheckoutRecovery} finishes
 * the work.
 */
@Service
public class CheckoutService {

    private final CustomerService customerService;
    private final OrderService orderService;
    private final PaymentService paymentService;
    private final CheckoutSteps steps;

    public CheckoutService(CustomerService customerService, OrderService orderService, PaymentService paymentService,
            CheckoutSteps steps) {
        this.customerService = customerService;
        this.orderService = orderService;
        this.paymentService = paymentService;
        this.steps = steps;
    }

    @Observed(name = "shopsphere.checkout")
    public OrderResponse checkout(String email, String idempotencyKey, CheckoutRequest request) {
        UUID customerId = customerService.idOf(email);
        return orderService.findPlaced(customerId, idempotencyKey)
                .orElseGet(() -> placeOrder(customerId, idempotencyKey, request));
    }

    private OrderResponse placeOrder(UUID customerId, String idempotencyKey, CheckoutRequest request) {
        Order order = steps.begin(customerId, idempotencyKey, request.addressId());
        try {
            String reference = paymentService.charge(order.getId(), order.getTotal(), request.paymentToken());
            return steps.complete(order.getId(), reference);
        } catch (PaymentDeclinedException | PaymentUnavailableException ex) {
            steps.undo(order.getId());
            throw ex;
        }
    }
}
