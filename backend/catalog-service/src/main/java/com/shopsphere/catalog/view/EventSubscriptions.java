package com.shopsphere.catalog.view;

import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;

import com.shopsphere.common.events.EventHandler;

@Configuration
class EventSubscriptions {

    @Bean
    EventHandler<AvailabilityChanged> availabilityChanged(ProductViews views) {
        return new EventHandler<>("availability.changed", AvailabilityChanged.class, views::updateAvailability);
    }
}
