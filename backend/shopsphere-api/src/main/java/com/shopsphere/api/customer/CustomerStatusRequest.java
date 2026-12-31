package com.shopsphere.api.customer;

import jakarta.validation.constraints.NotNull;

public record CustomerStatusRequest(@NotNull Boolean enabled) {
}
