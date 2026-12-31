package com.shopsphere.api.cart;

import static org.assertj.core.api.Assertions.assertThat;

import java.util.List;

import org.junit.jupiter.api.Test;
import org.springframework.test.web.servlet.assertj.MvcTestResult;

import com.shopsphere.api.support.ApiIntegrationTest;

class CartApiTest extends ApiIntegrationTest {

    @Test
    void addingTheSameProductTwiceSumsTheQuantity() {
        Caller admin = newAdmin();
        Caller customer = newCustomer();
        String book = newProduct(admin, "Book", "12.50", 10);
        String pen = newProduct(admin, "Pen", "1.20", 10);

        addToCart(customer, book, 1);
        addToCart(customer, book, 2);
        addToCart(customer, pen, 1);

        MvcTestResult cart = get(customer, "/cart");
        assertThat(cart).bodyJson().extractingPath("$.items[0].name").isEqualTo("Book");
        assertThat(cart).bodyJson().extractingPath("$.items[0].quantity").isEqualTo(3);
        assertThat(cart).bodyJson().extractingPath("$.items[0].lineTotal").isEqualTo(37.50);
        assertThat(cart).bodyJson().extractingPath("$.total").isEqualTo(38.70);
    }

    @Test
    void quantityIsReplacedAndItemsAreRemoved() {
        Caller customer = newCustomer();
        String id = newProduct(newAdmin(), "Book", "10", 10);
        addToCart(customer, id, 5);

        assertThat(put(customer, "/cart/items/" + id, "{\"quantity\": 2}"))
                .hasStatusOk().bodyJson().extractingPath("$.total").isEqualTo(20.0);

        assertThat(delete(customer, "/cart/items/" + id)).hasStatusOk();
        assertThat(itemsOf(customer)).isEmpty();
    }

    @Test
    void cartIsCleared() {
        Caller customer = newCustomer();
        addToCart(customer, newProduct(newAdmin(), "Book", "10", 10), 1);

        assertThat(delete(customer, "/cart")).hasStatus(204);
        assertThat(itemsOf(customer)).isEmpty();
    }

    @Test
    void customersHaveSeparateCarts() {
        addToCart(newCustomer(), newProduct(newAdmin(), "Book", "10", 10), 1);
        assertThat(itemsOf(newCustomer())).isEmpty();
    }

    @Test
    void inactiveProductCannotBeAdded() {
        Caller admin = newAdmin();
        String id = newProduct(admin, "Gone", "10", 10);
        patch(admin, "/admin/products/" + id + "/status", "{\"active\": false}");

        assertThat(post(newCustomer(), "/cart/items", """
                {"productId": "%s", "quantity": 1}""".formatted(id))).hasStatus(404);
    }

    @Test
    void cartNeedsSignIn() {
        assertThat(mvc.get().uri("/api/v1/cart").exchange()).hasStatus(401);
    }

    private List<Object> itemsOf(Caller customer) {
        return read(get(customer, "/cart"), "$.items");
    }
}
