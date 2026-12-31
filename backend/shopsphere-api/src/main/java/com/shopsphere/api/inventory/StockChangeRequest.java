package com.shopsphere.api.inventory;

import jakarta.validation.constraints.Max;
import jakarta.validation.constraints.Min;
import jakarta.validation.constraints.NotNull;

/** Positive to receive stock, negative to write it off. */
public record StockChangeRequest(@NotNull @Min(-100_000) @Max(100_000) Integer change) {
}
