package com.shopsphere.customer;

import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;

import com.shopsphere.common.client.ServiceClients;

@Configuration
class ClientConfig {

    @Bean
    AccountClient accountClient(ServiceClients clients) {
        return clients.create("keycloak", AccountClient.class);
    }
}
