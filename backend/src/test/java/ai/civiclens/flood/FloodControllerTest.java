package ai.civiclens.flood;

import org.junit.jupiter.api.Test;
import java.util.UUID;
import static org.junit.jupiter.api.Assertions.*;

class FloodControllerTest {
    private final FloodController controller = new FloodController(null, null, null);

    @Test void acceptsOnlyExploratorySensitivityControls() {
        assertDoesNotThrow(() -> controller.validate(new FloodController.Request(UUID.randomUUID(), FloodController.BASELINE, FloodController.EVENT, 2, "median3-db", 0, 95, false)));
        assertDoesNotThrow(() -> controller.validate(new FloodController.Request(UUID.randomUUID(), FloodController.BASELINE, FloodController.EVENT, 1, "none", -1, 90, false)));
    }

    @Test void rejectsInvalidThresholdsAndFilters() {
        assertThrows(IllegalArgumentException.class, () -> controller.validate(new FloodController.Request(UUID.randomUUID(), FloodController.BASELINE, FloodController.EVENT, 4, "median3-db", 0, 95, false)));
        assertThrows(IllegalArgumentException.class, () -> controller.validate(new FloodController.Request(UUID.randomUUID(), FloodController.BASELINE, FloodController.EVENT, 2, "bilateral", 0, 95, false)));
        assertThrows(IllegalArgumentException.class, () -> controller.validate(new FloodController.Request(UUID.randomUUID(), FloodController.BASELINE, FloodController.EVENT, 2, "none", 2, 95, false)));
        assertThrows(IllegalArgumentException.class, () -> controller.validate(new FloodController.Request(UUID.randomUUID(), FloodController.BASELINE, FloodController.EVENT, 2, "none", 0, 50, false)));
        assertThrows(IllegalArgumentException.class, () -> controller.validate(new FloodController.Request(UUID.randomUUID(), "other", FloodController.EVENT, 2, "none", 0, 95, false)));
    }
}
