package com.shopsphere.api.order;

import static org.assertj.core.api.Assertions.assertThat;
import static org.awaitility.Awaitility.await;

import java.time.Duration;
import java.util.List;

import org.junit.jupiter.api.Test;
import org.springframework.test.web.servlet.assertj.MvcTestResult;

import com.shopsphere.api.support.ApiIntegrationTest;

class OrderApiTest extends ApiIntegrationTest {

    @Test
    void customerSeesOnlyOwnOrders() {
        Caller customer = newCustomer();
        String orderId = newOrder(customer, newProduct(newAdmin(), "Bag", "30", 5), 1);

        List<String> own = read(get(customer, "/orders"), "$.content[*].id");
        assertThat(own).containsExactly(orderId);
        assertThat(get(customer, "/orders/" + orderId)).hasStatusOk();
        assertThat(get(newCustomer(), "/orders/" + orderId)).hasStatus(404);
    }

    @Test
    void orderKeepsThePriceAndNameItWasPlacedWith() {
        Caller admin = newAdmin();
        Caller customer = newCustomer();
        String productId = newProduct(admin, "Bag", "30", 5);
        String orderId = newOrder(customer, productId, 2);

        assertThat(put(admin, "/admin/products/" + productId,
                productJson(unique("sku"), "Luxury bag", "300", newCategory(admin)))).hasStatusOk();

        MvcTestResult order = get(customer, "/orders/" + orderId);
        assertThat(order).bodyJson().extractingPath("$.items[0].productName").isEqualTo("Bag");
        assertThat(order).bodyJson().extractingPath("$.total").isEqualTo(60.0);
    }

    @Test
    void cancellingReturnsStockAndRefundsThePayment() {
        Caller customer = newCustomer();
        String productId = newProduct(newAdmin(), "Bag", "30", 5);
        String orderId = newOrder(customer, productId, 2);
        assertThat(stockOf(productId)).isEqualTo(3);

        assertThat(post(customer, "/orders/" + orderId + "/cancel", ""))
                .hasStatusOk().bodyJson().extractingPath("$.status").isEqualTo("CANCELLED");

        assertThat(stockOf(productId)).isEqualTo(5);
        // The refund travels through the outbox and RabbitMQ.
        await().atMost(Duration.ofSeconds(20)).untilAsserted(() -> assertThat(
                get(customer, "/orders/" + orderId + "/payment"))
                .bodyJson().extractingPath("$.status").isEqualTo("REFUNDED"));
        assertError(post(customer, "/orders/" + orderId + "/cancel", ""), 409,
                "Order is CANCELLED and cannot become CANCELLED");
        assertThat(stockOf(productId)).isEqualTo(5);
    }

    @Test
    void adminShipsAndDeliversOrder() {
        Caller admin = newAdmin();
        Caller customer = newCustomer();
        String orderId = newOrder(customer, newProduct(admin, "Bag", "30", 5), 1);

        assertThat(setStatus(admin, orderId, "SHIPPED")).hasStatusOk();
        assertError(post(customer, "/orders/" + orderId + "/cancel", ""), 409,
                "Order is SHIPPED and cannot become CANCELLED");
        assertThat(setStatus(admin, orderId, "DELIVERED")).hasStatusOk();

        assertThat(get(customer, "/orders/" + orderId)).bodyJson().extractingPath("$.status").isEqualTo("DELIVERED");
    }

    @Test
    void adminFiltersOrdersByStatus() {
        Caller admin = newAdmin();
        String orderId = newOrder(newCustomer(), newProduct(admin, "Bag", "30", 5), 1);
        setStatus(admin, orderId, "SHIPPED");

        List<String> statuses = read(get(admin, "/admin/orders?status=SHIPPED"), "$.content[*].status");
        assertThat(statuses).isNotEmpty().containsOnly("SHIPPED");
        assertThat(get(admin, "/admin/orders")).hasStatusOk();
        assertThat(get(admin, "/admin/orders/" + orderId)).hasStatusOk();
    }

    @Test
    void nobodyCanDeclareAnOrderPaid() {
        Caller admin = newAdmin();
        String orderId = newOrder(newCustomer(), newProduct(admin, "Bag", "30", 5), 1);

        assertError(setStatus(admin, orderId, "PAID"), 409, "Only the checkout can set the status PAID");
    }

    @Test
    void customersCannotChangeOrderStatus() {
        assertThat(setStatus(newCustomer(), "00000000-0000-0000-0000-000000000000", "SHIPPED")).hasStatus(403);
    }

    private MvcTestResult setStatus(Caller caller, String orderId, String status) {
        return patch(caller, "/admin/orders/" + orderId + "/status", """
                {"status": "%s"}""".formatted(status));
    }
}
