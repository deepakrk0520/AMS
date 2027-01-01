package com.shopsphere.inventory;

import static org.assertj.core.api.Assertions.assertThat;

import java.util.List;
import java.util.UUID;

import com.jayway.jsonpath.JsonPath;
import org.junit.jupiter.api.Test;

class InventoryApiTest extends InventoryTest {

    @Test
    void aNewProductStartsWithoutStock() {
        UUID id = UUID.randomUUID();
        productChanged(id, "Lamp", 0);
        eventually(() -> assertThat(stockOf(id.toString())).isZero());
    }

    @Test
    void theNameFollowsTheCatalogueEvenIfEventsOvertakeEachOther() {
        UUID id = UUID.randomUUID();
        productChanged(id, "New name", 2);
        productChanged(id, "Old name", 1);
        UUID marker = UUID.randomUUID();
        productChanged(marker, "Marker", 0);
        eventually(() -> assertThat(stockOf(marker.toString())).isZero());
        assertThat(get(ADMIN, "/api/v1/admin/inventory/" + id))
                .bodyJson().extractingPath("$.productName").isEqualTo("New name");
    }

    private void productChanged(UUID id, String name, int version) {
        receive("product.changed", """
                {"productId": "%s", "sku": "%s", "name": "%s", "price": 5, "active": true, "version": %d}"""
                .formatted(id, unique("sku"), name, version));
    }

    @Test
    void stockIsReceivedAndWrittenOff() {
        assertThat(adjust(newProduct("Cable", 10), -4))
                .hasStatusOk().bodyJson().extractingPath("$.quantity").isEqualTo(6);
    }

    @Test
    void stockCannotGoBelowZero() {
        String id = newProduct("Cable", 2);
        assertError(adjust(id, -3), 409, "Only 2 of Cable in stock");
        assertThat(stockOf(id)).isEqualTo(2);
    }

    @Test
    void unknownProductIsNotFound() {
        String missing = "00000000-0000-0000-0000-000000000000";
        assertError(adjust(missing, 1), 404, "Product " + missing + " was not found");
    }

    @Test
    void reorderLevelFlagsLowStock() {
        String id = newProduct("Battery", 5);
        String path = "/api/v1/admin/inventory/" + id;
        assertThat(get(ADMIN, path)).bodyJson().extractingPath("$.lowStock").isEqualTo(false);

        assertThat(put(ADMIN, path + "/reorder-level", "{\"reorderLevel\": 5}")).hasStatusOk();

        assertThat(get(ADMIN, path)).bodyJson().extractingPath("$.lowStock").isEqualTo(true);
        assertThat(get(ADMIN, path)).bodyJson().extractingPath("$.quantity").isEqualTo(5);
        assertThat(get(ADMIN, "/api/v1/admin/inventory?lowStock=true")).hasStatusOk()
                .bodyJson().extractingPath("$.content[0].lowStock").isEqualTo(true);
    }

    @Test
    void othersLearnOnlyWhenAProductIsSoldOutOrBack() {
        String id = newProduct("Lamp", 2);
        adjust(id, -1);
        adjust(id, -1);
        adjust(id, 5);
        eventually(() -> {
            List<Boolean> inStock = sentEvents("availability.changed", id).stream()
                    .map(event -> JsonPath.<Boolean>read(event, "$.inStock")).toList();
            assertThat(inStock).containsExactly(true, false, true);
        });
    }
}
