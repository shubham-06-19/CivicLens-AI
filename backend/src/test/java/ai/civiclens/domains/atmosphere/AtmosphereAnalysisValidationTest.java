package ai.civiclens.domains.atmosphere;

import org.junit.jupiter.api.Test;
import java.time.LocalDate;
import java.util.UUID;
import static org.junit.jupiter.api.Assertions.*;

class AtmosphereAnalysisValidationTest {
    private final LocalDate today = LocalDate.of(2026, 12, 15);

    @Test void acceptsVerifiedAotProductAndComparableDates() {
        assertDoesNotThrow(() -> AtmosphereAnalysisController.validate(
                new AtmosphereAnalysisController.AnalysisRequest(UUID.randomUUID(),
                        LocalDate.of(2025, 1, 17), LocalDate.of(2025, 1, 1),
                        "AEROSOL_OPTICAL_THICKNESS"), today));
    }

    @Test void rejectsUnsupportedPollutantsInsteadOfReturningZero() {
        var request = new AtmosphereAnalysisController.AnalysisRequest(UUID.randomUUID(),
                LocalDate.of(2025, 1, 17), null, "NO2");
        assertThrows(IllegalArgumentException.class, () -> AtmosphereAnalysisController.validate(request, today));
        var aqi = new AtmosphereAnalysisController.AnalysisRequest(UUID.randomUUID(),
                LocalDate.of(2025, 1, 17), null, "AQI");
        assertThrows(IllegalArgumentException.class, () -> AtmosphereAnalysisController.validate(aqi, today));
    }

    @Test void rejectsFutureAndUnboundedComparisonDates() {
        var future = new AtmosphereAnalysisController.AnalysisRequest(UUID.randomUUID(),
                today.plusDays(1), null, "AEROSOL_OPTICAL_THICKNESS");
        assertThrows(IllegalArgumentException.class, () -> AtmosphereAnalysisController.validate(future, today));
        var distant = new AtmosphereAnalysisController.AnalysisRequest(UUID.randomUUID(),
                LocalDate.of(2024, 1, 1), LocalDate.of(2025, 2, 1), "AEROSOL_OPTICAL_THICKNESS");
        assertThrows(IllegalArgumentException.class, () -> AtmosphereAnalysisController.validate(distant, today));
    }
}
