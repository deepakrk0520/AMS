package com.shopsphere.payment;

import java.util.UUID;

import org.springframework.test.context.ActiveProfiles;
import org.springframework.test.context.TestPropertySource;
import org.springframework.test.context.bean.override.mockito.MockitoSpyBean;
import org.springframework.test.web.servlet.assertj.MvcTestResult;

import com.shopsphere.common.fault.FaultSimulator;
import com.shopsphere.common.test.Caller;
import com.shopsphere.common.test.EventServiceTest;

/** All tests share one context, because a second one would carry out refunds that a test wants to see waiting. */
@ActiveProfiles(FaultSimulator.PROFILE)
@TestPropertySource(properties = "app.payment.refund-interval=500ms")
abstract class PaymentTest extends EventServiceTest {

    @MockitoSpyBean
    PaymentGateway provider;

    final Caller customer = Caller.customer();
    final UUID orderId = UUID.randomUUID();

    MvcTestResult charge(String token) {
        return put(Caller.service(), "/internal/payments/" + orderId, """
                {"customerId": "%s", "amount": 42.00, "paymentToken": "%s"}""".formatted(customer.id(), token));
    }

    void orderCancelled() {
        receive("order.cancelled", "{\"orderId\": \"%s\"}".formatted(orderId));
    }

    void checkoutFailed() {
        receive("checkout.failed", "{\"orderId\": \"%s\"}".formatted(orderId));
    }

    String status() {
        return jdbc.sql("select coalesce((select status from payments where order_id = ?), 'NONE')").param(orderId)
                .query(String.class).single();
    }
}
