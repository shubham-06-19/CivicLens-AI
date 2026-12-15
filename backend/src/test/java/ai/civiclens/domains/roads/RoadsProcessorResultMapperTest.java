package ai.civiclens.domains.roads;

import ai.civiclens.processor.ProcessorResultController;
import com.fasterxml.jackson.databind.ObjectMapper;
import org.junit.jupiter.api.Test;
import java.util.*;
import static org.junit.jupiter.api.Assertions.*;

class RoadsProcessorResultMapperTest {
    @Test void mapsCameraPositionAndPreservesImageEvidence() {
        var artifact=new ProcessorResultController.Artifact("job/roads/execution/123.jpg","a".repeat(64),10,"image/jpeg","123.jpg");
        var observation=new HashMap<String,Object>();
        observation.put("image_id","123"); observation.put("captured_at","2022-05-15T00:00:00Z");
        observation.put("longitude",72.9); observation.put("latitude",19.12); observation.put("attribution","Mapillary contributor");
        observation.put("sha256","a".repeat(64)); observation.put("image_artifact_key",artifact.storageKey());
        var summary=Map.of("domain","roads","observations",List.of(observation));
        var result=new RoadsProcessorResultMapper().map(UUID.randomUUID(),"worker",Map.of("summary",summary),List.of(artifact),new ObjectMapper());
        assertEquals(1,result.findings().size());
        var finding=result.findings().getFirst();
        assertTrue(finding.geometryGeoJson().contains("Point"));
        assertEquals(2,finding.evidence().size());
        assertEquals("CC BY-SA 4.0",finding.evidence().getFirst().licenseId());
    }
}
