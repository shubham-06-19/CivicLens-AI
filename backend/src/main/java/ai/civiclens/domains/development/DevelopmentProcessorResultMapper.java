package ai.civiclens.domains.development;

import ai.civiclens.processor.*;
import com.fasterxml.jackson.databind.ObjectMapper;
import org.springframework.stereotype.Component;
import java.util.*;

@Component
public class DevelopmentProcessorResultMapper implements DomainResultMapper {
    public boolean supports(String domain) { return "development".equals(domain); }
    @SuppressWarnings("unchecked")
    public ProcessorResultController.Result map(UUID executionId,String workerId,Map<String,Object> payload,
            List<ProcessorResultController.Artifact> artifacts,ObjectMapper mapper) {
        var summary=(Map<String,Object>)payload.get("summary");
        if(summary==null||!"EXPLORATORY_ONLY".equals(summary.get("status")))
            throw new IllegalArgumentException("Development result must be exploratory");
        var scenes=ResultMappingSupport.maps(summary.get("scenes"));
        if(scenes.size()!=2) throw new IllegalArgumentException("Two dated source observations are required");
        double coverage=((Number)summary.get("common_valid_coverage_percent")).doubleValue()/100;
        if(!Double.isFinite(coverage)||coverage<=0||coverage>1) throw new IllegalArgumentException("Invalid coverage");
        var evidence=new ArrayList<ProcessorResultController.Evidence>();
        for(var scene:scenes) evidence.add(ResultMappingSupport.source(scene,"provider","id","datetime","license",
            "Copernicus Sentinel-2 L2A via Element 84 Earth Search","development-observation",mapper));
        evidence.addAll(ResultMappingSupport.artifactEvidence(artifacts,"development-analysis-artifact:",mapper));
        var finding=new ProcessorResultController.Finding("exploratory_spectral_change","exploratory",null,
            ResultMappingSupport.json(mapper,summary),coverage,"{\"independentValidation\":\"NOT_EXECUTED\"}",
            Objects.toString(summary.get("algorithm_id")),Objects.toString(summary.get("algorithm_version")),evidence);
        return new ProcessorResultController.Result(executionId,workerId,ResultMappingSupport.json(mapper,summary),artifacts,List.of(finding));
    }
}
