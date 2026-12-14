package ai.civiclens.domains.water;

import org.junit.jupiter.api.Test;
import java.time.LocalDate;
import java.util.UUID;
import jakarta.validation.Validation;
import static org.junit.jupiter.api.Assertions.*;

class WaterAnalysisControllerTest {
    @Test void defaultsExploratoryThresholdAndCloudLimit(){
        var request=new WaterAnalysisController.Request(UUID.randomUUID(),LocalDate.parse("2025-03-01"),LocalDate.parse("2025-03-31"),null,null);
        assertEquals(0.0,request.threshold());
        assertEquals(20.0,request.maxCloudCover());
    }
    @Test void rejectsOutOfRangeThresholdAndCloudCover(){
        var request=new WaterAnalysisController.Request(UUID.randomUUID(),LocalDate.parse("2025-03-01"),LocalDate.parse("2025-03-31"),1.1,101.0);
        try(var factory=Validation.buildDefaultValidatorFactory()){
            assertEquals(2,factory.getValidator().validate(request).size());
        }
    }
    @Test void restrictsDateWindowToAtMostTwoYears(){
        assertThrows(IllegalArgumentException.class,()->WaterAnalysisController.validateDateRange(LocalDate.parse("2025-01-01"),LocalDate.parse("2027-01-02")));
        assertDoesNotThrow(()->WaterAnalysisController.validateDateRange(LocalDate.parse("2025-01-01"),LocalDate.parse("2026-12-31")));
    }
}
