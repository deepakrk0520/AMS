package com.shopsphere.order;

import static org.assertj.core.api.Assertions.assertThat;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.BDDMockito.given;

import java.math.BigDecimal;
import java.util.Arrays;
import java.util.List;
import java.util.UUID;

import org.springframework.test.context.bean.override.mockito.MockitoBean;
import org.springframework.test.web.servlet.assertj.MvcTestResult;

import com.shopsphere.common.test.Caller;
import com.shopsphere.common.test.EventServiceTest;
import com.shopsphere.order.client.CartClient;
import com.shopsphere.order.client.CatalogClient;
import com.shopsphere.order.client.CatalogClient.Product;
import com.shopsphere.order.client.CustomerClient;
import com.shopsphere.order.client.InventoryClient;
import com.shopsphere.order.client.PaymentClient;
import com.shopsphere.order.order.OrderPlaced.Item;
import com.shopsphere.order.order.PostalAddress;

/** The other services are mocks here. OtherServicesTest covers the real calls over HTTP. */
public abstract class OrderServiceTest extends EventServiceTest {

    @MockitoBean
    protected CartClient carts;
    @MockitoBean
    protected CatalogClient catalog;
    @MockitoBean
    protected CustomerClient customers;
    @MockitoBean
    protected InventoryClient inventory;
    @MockitoBean
    protected PaymentClient payments;

    protected static Product product(String name, String price) {
        return new Product(UUID.randomUUID(), unique("sku"), name, new BigDecimal(price), true);
    }

    /** A customer with an address and one of each product in the cart. */
    protected Caller newCustomer(Product... products) {
        Caller customer = Caller.customer();
        List<Item> items = Arrays.stream(products).map(product -> new Item(product.id(), 1)).toList();
        given(carts.items(customer.id())).willReturn(items);
        given(catalog.products(items.stream().map(Item::productId).toList())).willReturn(List.of(products));
        given(customers.address(any(), any()))
                .willReturn(new PostalAddress("1 Main Road", null, "Pune", "Maharashtra", "411001", "India"));
        return customer;
    }

    protected MvcTestResult checkout(Caller customer, String key) {
        return mvc.post().uri("/api/v1/checkout").header("Authorization", "Bearer " + customer.token())
                .header("Idempotency-Key", key).contentType("application/json")
                .content("""
                        {"addressId": "%s", "paymentToken": "tok_visa"}""".formatted(UUID.randomUUID()))
                .exchange();
    }

    protected String newOrder(Caller customer) {
        MvcTestResult result = checkout(customer, unique("key"));
        assertThat(result).hasStatus(201);
        return read(result, "$.id");
    }

    protected List<String> statusesOf(Caller customer) {
        return read(get(customer, "/api/v1/orders"), "$.content[*].status");
    }
}
