package ai.civiclens.flood;

import ai.civiclens.processor.*;
import com.fasterxml.jackson.databind.ObjectMapper;
import org.springframework.stereotype.Component;
import java.util.*;

@Component
public class FloodProcessorResultMapper implements DomainResultMapper {
    public boolean supports(String domain) { return "flood".equals(domain); }
    @SuppressWarnings("unchecked")
    public ProcessorResultController.Result map(UUID executionId,String workerId,Map<String,Object> payload,
            List<ProcessorResultController.Artifact> artifacts,ObjectMapper mapper) {
        Map<String,Object> analysis=(Map<String,Object>)payload.get("analysis");
        Map<String,Object> scenes=(Map<String,Object>)analysis.get("sourceScenes");
        if(analysis==null||scenes==null) throw new IllegalArgumentException("Flood result lacks analysis provenance");
        List<ProcessorResultController.Evidence> evidence=new ArrayList<>();
        for(Object role:List.of("baseline","event")) {
            Map<String,Object> scene=(Map<String,Object>)scenes.get(role);
            evidence.add(new ProcessorResultController.Evidence(null,"ISRO/NRSC Bhoonidhi",scene.get("id").toString(),
                    scene.get("datetime").toString(),"Bhoonidhi-terms-review-required",
                    "Source: ISRO/NRSC Bhoonidhi, EOS-04 MRS Level-2B","sar-observation",null,ResultMappingSupport.json(mapper,scene)));
        }
        evidence.addAll(ResultMappingSupport.artifactEvidence(artifacts,"flood-analysis-artifact:",mapper));
        Map<String,Object> grid=(Map<String,Object>)analysis.get("grid");
        Number pixelCount=(Number)analysis.getOrDefault("validCoveragePercent",0);
        double coverage=Math.max(0,Math.min(1,pixelCount.doubleValue()/100d));
        var finding=new ProcessorResultController.Finding("flood_exploratory_analysis","exploratory",null,
                ResultMappingSupport.json(mapper,Map.of("result",Map.of("analysis",analysis))),coverage,
                ResultMappingSupport.json(mapper,Map.of("independentAccuracyValidation","NOT_EXECUTED","status","EXPLORATORY_ONLY","grid",grid)),
                "eos04-exploratory-flood","0.1.0",evidence);
        return new ProcessorResultController.Result(executionId,workerId,ResultMappingSupport.json(mapper,payload),artifacts,List.of(finding));
    }
}
