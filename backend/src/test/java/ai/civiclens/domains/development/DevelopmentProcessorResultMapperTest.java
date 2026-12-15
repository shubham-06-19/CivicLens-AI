package ai.civiclens.domains.development;

import com.fasterxml.jackson.databind.ObjectMapper;
import org.junit.jupiter.api.Test;
import java.util.*;
import static org.junit.jupiter.api.Assertions.*;

class DevelopmentProcessorResultMapperTest {
    private final DevelopmentProcessorResultMapper mapper=new DevelopmentProcessorResultMapper();
    @Test void mapsTwoSourceObservationsAndPreservesExploratoryStatus(){
        var scenes=List.of(Map.of("id","a","datetime","2025-03-12T00:00:00Z","provider","Earth Search","license","Copernicus"),
                           Map.of("id","b","datetime","2025-03-22T00:00:00Z","provider","Earth Search","license","Copernicus"));
        var summary=Map.of("status","EXPLORATORY_ONLY","scenes",scenes,"common_valid_coverage_percent",25,
            "algorithm_id","sentinel2-ndbi-ndvi-change","algorithm_version","1.0.0");
        var result=mapper.map(UUID.randomUUID(),"worker",Map.of("summary",summary),List.of(),new ObjectMapper());
        assertEquals("exploratory",result.findings().getFirst().status());
        assertEquals(.25,result.findings().getFirst().validCoverage());
        assertEquals(2,result.findings().getFirst().evidence().size());
    }
    @Test void rejectsUnvalidatedOrEmptyResults(){
        assertThrows(IllegalArgumentException.class,()->mapper.map(UUID.randomUUID(),"worker",
            Map.of("summary",Map.of("status","VALIDATED")),List.of(),new ObjectMapper()));
    }
}
