package com.shopsphere.api.cart;

import java.math.BigDecimal;
import java.util.List;
import java.util.UUID;

import com.shopsphere.api.product.Product;

/** Prices are always the current product prices; they are fixed only when an order is placed. */
public record CartResponse(List<Line> items, BigDecimal total) {

    public record Line(UUID productId, String sku, String name, BigDecimal unitPrice, int quantity,
            BigDecimal lineTotal, boolean available) {

        static Line from(CartItem item) {
            Product product = item.getProduct();
            return new Line(product.getId(), product.getSku(), product.getName(), product.getPrice(),
                    item.getQuantity(), product.getPrice().multiply(BigDecimal.valueOf(item.getQuantity())),
                    product.isActive());
        }
    }

    public static CartResponse from(List<CartItem> items) {
        List<Line> lines = items.stream().map(Line::from).toList();
        return new CartResponse(lines, lines.stream().map(Line::lineTotal).reduce(BigDecimal.ZERO, BigDecimal::add));
    }
}
