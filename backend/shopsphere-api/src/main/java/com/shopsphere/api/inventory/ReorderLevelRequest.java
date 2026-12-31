package com.shopsphere.api.inventory;

import jakarta.validation.constraints.NotNull;
import jakarta.validation.constraints.PositiveOrZero;

public record ReorderLevelRequest(@NotNull @PositiveOrZero Integer reorderLevel) {
}
