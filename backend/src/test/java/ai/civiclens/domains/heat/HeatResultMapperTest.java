package ai.civiclens.domains.heat;

import ai.civiclens.processor.ProcessorResultController;
import com.fasterxml.jackson.databind.ObjectMapper;
import org.junit.jupiter.api.Test;
import java.util.List;
import java.util.Map;
import static org.junit.jupiter.api.Assertions.*;

class HeatResultMapperTest {
    @Test void mapsExploratoryResultWithCoverageAndArtifactEvidence() {
        var mapper = new ObjectMapper();
        Map<String,Object> summary = Map.of("status", "EXPLORATORY_ONLY", "algorithm_id", "civiclens.heat.lst-ndvi-overlap",
                "algorithm_version", "1.0.0", "landsat", Map.of("scene_id", "L8-scene",
                        "observation_datetime", "2025-03-09T05:00:00Z", "quality", Map.of("coverage_percent", 98.5),
                        "uncertainty_statistics_k", Map.of("median", 1.7)),
                "sentinel2", Map.of("scene_id", "S2-scene", "observation_datetime", "2025-03-12T05:00:00Z",
                        "date_difference_days", 3, "temporally_compatible", true));
        var artifact = new ProcessorResultController.Artifact("job/heat/analysis.json", "a".repeat(64), 120,
                "application/json", "analysis.json");
        var finding = HeatResultMapper.finding(summary, List.of(artifact), mapper);
        assertEquals("exploratory", finding.status());
        assertEquals(0.985, finding.validCoverage(), 1e-12);
        assertEquals(3, finding.evidence().size());
        assertEquals("heat_analysis_artifact:analysis.json", finding.evidence().get(2).kind());
    }

    @Test void rejectsMissingObservationTimestamp() {
        assertThrows(IllegalArgumentException.class, () -> HeatResultMapper.validateObservationDates(Map.of()));
    }
}
