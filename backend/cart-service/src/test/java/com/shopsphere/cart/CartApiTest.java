package com.shopsphere.cart;

import static org.assertj.core.api.Assertions.assertThat;

import java.math.BigDecimal;
import java.util.List;
import java.util.UUID;
import java.util.concurrent.Callable;
import java.util.stream.IntStream;

import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.test.web.servlet.assertj.MvcTestResult;

import com.shopsphere.cart.ProductCopies.ProductChanged;
import com.shopsphere.common.test.Caller;
import com.shopsphere.common.test.EventServiceTest;

class CartApiTest extends EventServiceTest {

    private static final String CART = "/api/v1/cart";

    @Autowired
    private ProductCopies products;

    private final Caller customer = Caller.customer();

    /** As if the event from catalog-service had been handled. */
    private UUID newProduct(String name, String price) {
        UUID id = UUID.randomUUID();
        products.update(new ProductChanged(id, unique("sku"), name, new BigDecimal(price), true, 0));
        return id;
    }

    private MvcTestResult add(UUID productId, int quantity) {
        return post(customer, CART + "/items", """
                {"productId": "%s", "quantity": %d}""".formatted(productId, quantity));
    }

    private List<Integer> quantities() {
        return read(get(customer, CART), "$.items[*].quantity");
    }

    @Test
    void addingTheSameProductTwiceSumsTheQuantity() {
        UUID book = newProduct("Book", "12.50");
        add(book, 1);
        add(book, 2);
        add(newProduct("Pen", "1.20"), 1);

        MvcTestResult cart = get(customer, CART);
        assertThat(cart).bodyJson().extractingPath("$.items[0].name").isEqualTo("Book");
        assertThat(cart).bodyJson().extractingPath("$.items[0].quantity").isEqualTo(3);
        assertThat(cart).bodyJson().extractingPath("$.items[0].lineTotal").isEqualTo(37.50);
        assertThat(cart).bodyJson().extractingPath("$.total").isEqualTo(38.70);
    }

    @Test
    void quantityIsReplacedAndItemsAreRemoved() {
        UUID id = newProduct("Book", "10");
        add(id, 5);
        assertThat(put(customer, CART + "/items/" + id, "{\"quantity\": 2}"))
                .hasStatusOk().bodyJson().extractingPath("$.total").isEqualTo(20.0);
        assertError(put(customer, CART + "/items/" + id, "{\"quantity\": 100}"), 400,
                "Validation failed: quantity must be less than or equal to 99");
        assertThat(delete(customer, CART + "/items/" + id)).hasStatusOk();
        assertThat(quantities()).isEmpty();
    }

    @Test
    void cartIsClearedAndBelongsToOneCustomer() {
        add(newProduct("Book", "10"), 1);
        assertThat(delete(Caller.customer(), CART)).hasStatus(204);
        assertThat(quantities()).containsExactly(1);
        assertThat(delete(customer, CART)).hasStatus(204);
        assertThat(quantities()).isEmpty();
    }

    @Test
    void newNamesAndPricesArriveFromTheCatalogue() {
        UUID id = UUID.randomUUID();
        productChanged(id, "5.00", true, 1);
        eventually(() -> assertThat(add(id, 1)).hasStatusOk());

        productChanged(id, "7.00", true, 2);
        eventually(() -> assertThat(get(customer, CART)).bodyJson().extractingPath("$.total").isEqualTo(7.0));

        productChanged(id, "7.00", false, 3);
        eventually(() -> assertThat(add(id, 1)).hasStatus(404));
    }

    private void productChanged(UUID id, String price, boolean active, int version) {
        receive("product.changed", """
                {"productId": "%s", "sku": "s-%s", "name": "Lamp", "price": %s, "active": %s, "version": %d}"""
                .formatted(id, id, price, active, version));
    }

    /** checkout calls directly and order.placed repeats it, maybe twice. What was added in between stays. */
    @Test
    void whatWasBoughtIsRemovedOnce() {
        UUID lamp = newProduct("Lamp", "10");
        UUID orderId = UUID.randomUUID();
        add(lamp, 2);
        String bought = "[{\"productId\": \"%s\", \"quantity\": 2}]".formatted(lamp);
        List<Integer> seenByCheckout = read(get(Caller.service(), "/internal/carts/" + customer.id()), "$[*].quantity");
        assertThat(seenByCheckout).containsExactly(2);
        add(lamp, 3);

        String purchase = "/internal/carts/" + customer.id() + "/purchases/" + orderId;
        assertThat(put(Caller.service(), purchase, bought).getResponse().getStatus()).isLessThan(300);
        assertThat(quantities()).containsExactly(3);
        put(Caller.service(), purchase, bought);

        UUID other = UUID.randomUUID();
        orderPlaced(orderId, "[{\"productId\": \"%s\", \"quantity\": 2}]".formatted(lamp));
        orderPlaced(other, "[{\"productId\": \"%s\", \"quantity\": 1}]".formatted(lamp));
        eventually(() -> assertThat(quantities()).containsExactly(2));
    }

    private void orderPlaced(UUID orderId, String items) {
        receive("order.placed", """
                {"orderId": "%s", "customerId": "%s", "total": 20, "items": %s}"""
                .formatted(orderId, customer.id(), items));
    }

    /** Found by the load test (P15-T03): requests of one customer in many tabs deadlocked. */
    @Test
    void oneCustomerCanFillTheCartInManyTabs() throws Exception {
        List<UUID> ids = IntStream.range(0, 4).mapToObj(i -> newProduct("P" + i, "1")).toList();
        List<Callable<Integer>> clicks = IntStream.range(0, 60).<Callable<Integer>>mapToObj(i -> () -> (i % 5 == 0
                ? put(Caller.service(), "/internal/carts/" + customer.id() + "/purchases/" + UUID.randomUUID(),
                        "[{\"productId\": \"%s\", \"quantity\": 1}, {\"productId\": \"%s\", \"quantity\": 1}]"
                                .formatted(ids.get(i % 4), ids.get((i + 1) % 4)))
                : add(ids.get(i % 4), 1)).getResponse().getStatus()).toList();
        assertThat(runTogether(clicks)).allMatch(status -> status < 300);
    }
}
