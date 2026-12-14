package ai.civiclens.domains.heat;

import org.junit.jupiter.api.Test;
import java.util.Map;
import static org.junit.jupiter.api.Assertions.*;

class HeatParametersTest {
    @Test void acceptsBoundedDateRangeAndDefaults() {
        var value = HeatParameters.from(Map.of("startDate", "2025-03-01", "endDate", "2025-03-31"));
        assertEquals(90, value.temperaturePercentile());
        assertEquals(5, value.maximumTemporalOffsetDays());
    }
    @Test void rejectsReversedDates() {
        assertThrows(IllegalArgumentException.class, () -> HeatParameters.from(
                Map.of("startDate", "2025-04-01", "endDate", "2025-03-01")));
    }
    @Test void rejectsPercentileOutsideOpenInterval() {
        assertThrows(IllegalArgumentException.class, () -> HeatParameters.from(Map.of(
                "startDate", "2025-03-01", "endDate", "2025-03-02", "temperaturePercentile", 100)));
    }
}
