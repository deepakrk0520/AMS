package com.shopsphere.api.order;

import java.math.BigDecimal;
import java.util.UUID;

/** Published when a checkout has succeeded. */
public record OrderPlaced(UUID orderId, BigDecimal total) {
}
