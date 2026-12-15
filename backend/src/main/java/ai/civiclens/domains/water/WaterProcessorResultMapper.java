package ai.civiclens.domains.water;

import ai.civiclens.processor.*;
import com.fasterxml.jackson.databind.ObjectMapper;
import org.springframework.stereotype.Component;
import java.util.*;

@Component
public class WaterProcessorResultMapper implements DomainResultMapper {
    public boolean supports(String domain) { return "water".equals(domain); }
    public ProcessorResultController.Result map(UUID executionId,String workerId,Map<String,Object> payload,
            List<ProcessorResultController.Artifact> artifacts,ObjectMapper mapper) {
        Map<String,Object> summary=(Map<String,Object>)payload.get("summary");
        if(summary==null) throw new IllegalArgumentException("Water result lacks summary");
        double coverage=((Number)summary.getOrDefault("valid_coverage_percent",0)).doubleValue()/100d;
        List<ProcessorResultController.Evidence> evidence=new ArrayList<>();
        for(Map<String,Object> observation:ResultMappingSupport.maps(payload.get("observations")))
            evidence.add(ResultMappingSupport.source(observation,"provider","scene_id","datetime","license",
                    "Copernicus Sentinel-2 L2A via Earth Search","water-observation",mapper));
        evidence.addAll(ResultMappingSupport.artifactEvidence(artifacts,"water-analysis-artifact:",mapper));
        var finding=new ProcessorResultController.Finding("surface_water_extent","exploratory",null,
                ResultMappingSupport.json(mapper,payload),coverage,ResultMappingSupport.json(mapper,Map.of(
                "thresholdIsExploratory",true,"invalidReflectancePixels",summary.getOrDefault("negative_reflectance_pixels",0),
                "limitations",summary.getOrDefault("limitations",List.of()))),"sentinel2-ndwi","1.1.0",evidence);
        return new ProcessorResultController.Result(executionId,workerId,ResultMappingSupport.json(mapper,payload),artifacts,List.of(finding));
    }
}
