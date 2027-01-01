package com.shopsphere.order.order;

import static org.assertj.core.api.Assertions.assertThat;

import java.util.List;
import java.util.concurrent.Callable;

import org.junit.jupiter.api.Test;
import org.springframework.test.web.servlet.assertj.MvcTestResult;

import com.shopsphere.common.test.Caller;
import com.shopsphere.order.OrderServiceTest;

class OrderApiTest extends OrderServiceTest {

    private static final String ORDERS = "/api/v1/orders";
    private static final Caller ADMIN = Caller.admin();

    private Caller customer;

    private String newOrder() {
        customer = newCustomer(product("Bag", "30"));
        return newOrder(customer);
    }

    private MvcTestResult cancel(String orderId) {
        return post(customer, ORDERS + "/" + orderId + "/cancel", "");
    }

    private MvcTestResult setStatus(Caller caller, String orderId, String status) {
        return patch(caller, "/api/v1/admin/orders/" + orderId + "/status", """
                {"status": "%s"}""".formatted(status));
    }

    /** 404 and not 403: strangers do not even learn that the order exists. */
    @Test
    void customersReachOnlyTheirOwnOrders() {
        String orderId = newOrder();
        List<String> own = read(get(customer, ORDERS), "$.content[*].id");
        assertThat(own).containsExactly(orderId);

        Caller stranger = Caller.customer();
        assertThat(get(stranger, ORDERS + "/" + orderId)).hasStatus(404);
        assertThat(post(stranger, ORDERS + "/" + orderId + "/cancel", "")).hasStatus(404);
    }

    @Test
    void aCancelledOrderIsReportedOnce() {
        String orderId = newOrder();
        assertThat(cancel(orderId)).hasStatusOk().bodyJson().extractingPath("$.status").isEqualTo("CANCELLED");
        assertError(cancel(orderId), 409, "Order is CANCELLED and cannot become CANCELLED");
        eventually(() -> assertThat(sentEvents("order.cancelled", orderId)).hasSize(1));
    }

    @Test
    void cancellingInSeveralTabsWorksOnce() throws Exception {
        String orderId = newOrder();
        Callable<Integer> click = () -> cancel(orderId).getResponse().getStatus();
        assertThat(runTogether(List.of(click, click, click))).containsExactlyInAnyOrder(200, 409, 409);
        eventually(() -> assertThat(sentEvents("order.cancelled", orderId)).hasSize(1));
    }

    @Test
    void adminShipsAndDeliversOrder() {
        String orderId = newOrder();
        assertThat(setStatus(ADMIN, orderId, "SHIPPED")).hasStatusOk();
        assertError(cancel(orderId), 409, "Order is SHIPPED and cannot become CANCELLED");

        List<String> shipped = read(get(ADMIN, "/api/v1/admin/orders?status=SHIPPED"), "$.content[*].status");
        assertThat(shipped).isNotEmpty().containsOnly("SHIPPED");

        assertThat(setStatus(ADMIN, orderId, "DELIVERED")).hasStatusOk();
        assertThat(get(ADMIN, "/api/v1/admin/orders/" + orderId))
                .bodyJson().extractingPath("$.status").isEqualTo("DELIVERED");
    }

    @Test
    void nobodyCanDeclareAnOrderPaid() {
        assertError(setStatus(ADMIN, newOrder(), "PAID"), 409, "Only the checkout can set the status PAID");
    }

    @Test
    void mistakesOfTheCallerAreExplained() {
        Caller caller = Caller.customer();
        assertError(get(caller, ORDERS + "/not-an-id"), 400, "Invalid value for 'id'");
        assertError(get(caller, ORDERS + "?sort=colour"), 400, "Unknown sort field");
        assertError(setStatus(ADMIN, "00000000-0000-0000-0000-000000000000", "LOST"), 400,
                "Request body is missing or malformed");
    }
}
