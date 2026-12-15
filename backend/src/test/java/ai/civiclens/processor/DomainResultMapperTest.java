package ai.civiclens.processor;

import ai.civiclens.domains.atmosphere.AtmosphereProcessorResultMapper;
import ai.civiclens.domains.heat.HeatProcessorResultMapper;
import ai.civiclens.domains.water.WaterProcessorResultMapper;
import ai.civiclens.flood.FloodProcessorResultMapper;
import com.fasterxml.jackson.databind.ObjectMapper;
import org.junit.jupiter.api.Test;
import java.util.*;
import static org.junit.jupiter.api.Assertions.*;

class DomainResultMapperTest {
    private final ObjectMapper json=new ObjectMapper();
    private final UUID execution=UUID.randomUUID();
    private final ProcessorResultController.Artifact artifact=new ProcessorResultController.Artifact("job/domain/result.json","a".repeat(64),12,"application/json","result.json");

    @Test void mapsWaterSourcesAndArtifactsWithoutDiagnosticFinding() {
        Map<String,Object> payload=Map.of("summary",Map.of("valid_coverage_percent",90.0,"limitations",List.of("exploratory")),
                "observations",List.of(Map.of("provider","Earth Search","scene_id","s2-id","datetime","2025-03-12T05:00:00Z","license","sentinel-terms")));
        var result=new WaterProcessorResultMapper().map(execution,"worker",payload,List.of(artifact),json);
        assertEquals("surface_water_extent",result.findings().getFirst().findingType());
        assertEquals(0.9,result.findings().getFirst().validCoverage(),1e-12);
        assertEquals(2,result.findings().getFirst().evidence().size());
    }

    @Test void mapsFloodAsExploratoryAndKeepsBothSourceObservations() {
        Map<String,Object> scenes=Map.of("baseline",Map.of("id","base","datetime","2024-05-22T23:37:55Z"),
                "event",Map.of("id","event","datetime","2024-06-25T23:37:50Z"));
        var result=new FloodProcessorResultMapper().map(execution,"worker",Map.of("analysis",Map.of("sourceScenes",scenes,"validCoveragePercent",99.0,"grid",Map.of())),List.of(artifact),json);
        assertEquals("exploratory",result.findings().getFirst().status());
        assertEquals(0.99,result.findings().getFirst().validCoverage(),1e-12);
        assertEquals(3,result.findings().getFirst().evidence().size());
        assertFalse(result.findings().getFirst().findingType().contains("diagnostic"));
    }

    @Test void mapsHeatThroughTheExistingHeatContract() {
        Map<String,Object> summary=Map.of("status","EXPLORATORY_ONLY","algorithm_id","heat","algorithm_version","1",
                "landsat",Map.of("scene_id","landsat","observation_datetime","2025-03-09T00:00:00Z","quality",Map.of("coverage_percent",95.0),"uncertainty_statistics_k",Map.of()),
                "sentinel2",Map.of("scene_id","sentinel","observation_datetime","2025-03-12T00:00:00Z","date_difference_days",3,"temporally_compatible",true));
        var result=new HeatProcessorResultMapper().map(execution,"worker",Map.of("summary",summary),List.of(artifact),json);
        assertEquals("relative_heat_and_vegetation",result.findings().getFirst().findingType());
        assertEquals(0.95,result.findings().getFirst().validCoverage(),1e-12);
        assertEquals(3,result.findings().getFirst().evidence().size());
    }

    @Test void mapsAtmosphereFindingAndSourceProvenance() {
        Map<String,Object> source=Map.of("kind","source-observation","sourceProvider","S5P-PAL","sourceId","granule",
                "observedAt","2025-10-17T08:11:28Z","licenseId","TERMS_REVIEW_REQUIRED","attribution","Copernicus","details",Map.of());
        Map<String,Object> finding=Map.of("findingType","regional_aerosol_optical_thickness","status","exploratory",
                "properties",Map.of("statistics",Map.of()),"validCoverage",0.22,"uncertainty",Map.of(),
                "algorithmId","aot","algorithmVersion","0.1","evidence",List.of(source));
        var result=new AtmosphereProcessorResultMapper().map(execution,"worker",Map.of("finding",finding),List.of(artifact),json);
        assertEquals("regional_aerosol_optical_thickness",result.findings().getFirst().findingType());
        assertEquals(2,result.findings().getFirst().evidence().size());
        assertEquals("TERMS_REVIEW_REQUIRED",result.findings().getFirst().evidence().getFirst().licenseId());
    }
}
