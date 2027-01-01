package com.shopsphere.order.client;

import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;

import com.shopsphere.common.client.ServiceClients;

/** The services that a checkout needs. */
@Configuration
class ClientConfig {

    @Bean
    CartClient cartClient(ServiceClients clients) {
        return clients.create("cart-service", CartClient.class);
    }

    @Bean
    CatalogClient catalogClient(ServiceClients clients) {
        return clients.create("catalog-service", CatalogClient.class);
    }

    @Bean
    CustomerClient customerClient(ServiceClients clients) {
        return clients.create("customer-service", CustomerClient.class);
    }

    @Bean
    InventoryClient inventoryClient(ServiceClients clients) {
        return clients.create("inventory-service", InventoryClient.class);
    }

    @Bean
    PaymentClient paymentClient(ServiceClients clients) {
        return clients.create("payment-service", PaymentClient.class);
    }
}
